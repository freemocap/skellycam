//! Cameras that leave a running group: which to drop, which are holding it up, and which are gone.
//!
//! Shared by the gatherer and by pollers, so neither waits on the group's lock, which a stop or a
//! reconfiguration can hold for seconds.

use std::collections::HashSet;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};

/// Whether a group carries on when it loses a camera. Only on macOS, the only system where this was tested
/// with real cameras; elsewhere losing a camera ends its group. The application follows the same rule
/// (lost_camera_policy.py).
pub const CONTINUES_WITHOUT_LOST_CAMERAS: bool = cfg!(target_os = "macos");

#[derive(Default)]
pub struct CameraLosses {
    drop_requested: AtomicBool,
    state: Mutex<LossState>,
}

#[derive(Default)]
struct LossState {
    drop_requests: HashSet<String>,
    awaited: Vec<String>,
    lost: Vec<String>,
}

impl CameraLosses {
    fn state(&self) -> MutexGuard<'_, LossState> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Ask the gatherer to go on without this camera.
    pub fn request_drop(&self, camera_id: &str) {
        self.state().drop_requests.insert(camera_id.to_string());
        self.drop_requested.store(true, Ordering::Release);
    }

    /// The cameras to drop now; one atomic load when there are none.
    pub(crate) fn take_drop_requests(&self) -> HashSet<String> {
        if !self.drop_requested.swap(false, Ordering::AcqRel) {
            return HashSet::new();
        }
        std::mem::take(&mut self.state().drop_requests)
    }

    pub(crate) fn set_awaited(&self, camera_ids: Vec<String>) {
        self.state().awaited = camera_ids;
    }

    /// Cameras whose frame the group is currently held up by.
    pub fn awaited(&self) -> Vec<String> {
        self.state().awaited.clone()
    }

    pub(crate) fn record_lost(&self, camera_id: &str) {
        let mut state = self.state();
        state.awaited.retain(|id| id != camera_id);
        state.lost.push(camera_id.to_string());
    }

    /// Every camera that left the group while it was running.
    pub fn lost(&self) -> Vec<String> {
        self.state().lost.clone()
    }

    pub(crate) fn forget(&self, camera_id: &str) {
        self.state().lost.retain(|id| id != camera_id);
    }
}

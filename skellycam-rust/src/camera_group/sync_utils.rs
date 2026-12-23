//! Synchronization primitives for the camera pipeline.
//!
//! `BreakableBarrier` is a std::sync::Barrier replacement that supports
//! being "broken" on shutdown — all waiting threads are released immediately
//! instead of blocking forever because the expected thread count can never be met.

use std::collections::HashSet;
use std::sync::{Arc, Condvar, Mutex};

struct Inner {
    count: usize,
    total: usize,
    generation: u64,
    broken: bool,
    /// Cameras currently blocked in `wait_as`.
    waiting: Vec<String>,
    /// Cameras the group goes on without; they never count again.
    expelled: HashSet<String>,
}

impl Inner {
    fn release(&mut self) {
        self.count = 0;
        self.waiting.clear();
        self.generation += 1;
    }
}

pub struct BreakableBarrier {
    inner: Arc<(Mutex<Inner>, Condvar)>,
}

impl std::fmt::Debug for BreakableBarrier {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("BreakableBarrier").finish_non_exhaustive()
    }
}

impl BreakableBarrier {
    pub fn new(total: usize) -> Self {
        assert!(total > 0, "BreakableBarrier requires at least 1 participant");
        Self {
            inner: Arc::new((
                Mutex::new(Inner {
                    count: 0,
                    total,
                    generation: 0,
                    broken: false,
                    waiting: Vec::new(),
                    expelled: HashSet::new(),
                }),
                Condvar::new(),
            )),
        }
    }

    /// Returns `true` if the barrier released normally (all threads arrived).
    /// Returns `false` if the barrier was broken (shutdown in progress).
    pub fn wait(&self) -> bool {
        self.wait_for(None)
    }

    /// [`wait`](Self::wait) as a camera, which also returns `false` once that camera is expelled.
    pub fn wait_as(&self, camera_id: &str) -> bool {
        self.wait_for(Some(camera_id))
    }

    fn wait_for(&self, camera_id: Option<&str>) -> bool {
        let (lock, cvar) = &*self.inner;
        let mut state = lock.lock().unwrap();
        let is_expelled = |state: &Inner| camera_id.is_some_and(|id| state.expelled.contains(id));

        if state.broken || is_expelled(&state) {
            return false;
        }

        state.count += 1;
        if let Some(id) = camera_id {
            state.waiting.push(id.to_string());
        }
        let my_gen = state.generation;

        if state.count == state.total {
            // All threads arrived — release them all
            state.release();
            cvar.notify_all();
            return true;
        }

        // Wait for other threads — but wake up if barrier is broken
        while state.count < state.total && state.generation == my_gen && !state.broken && !is_expelled(&state) {
            state = cvar.wait(state).unwrap();
        }

        !state.broken && !is_expelled(&state)
    }

    /// Go on without a camera, wherever it is: its current or next `wait_as` returns `false`, and the others
    /// stay in step. Safe while participants are waiting.
    pub fn expel(&self, camera_id: &str) {
        let (lock, cvar) = &*self.inner;
        let mut state = lock.lock().unwrap();
        if !state.expelled.insert(camera_id.to_string()) {
            return;
        }
        state.total -= 1;
        if let Some(position) = state.waiting.iter().position(|id| id == camera_id) {
            state.waiting.swap_remove(position);
            state.count -= 1;
        }
        if state.count > 0 && state.count == state.total {
            state.release();
        }
        cvar.notify_all();
    }

    pub fn is_expelled(&self, camera_id: &str) -> bool {
        self.inner.0.lock().unwrap().expelled.contains(camera_id)
    }

    /// Let a camera that was expelled take part again.
    pub fn readmit(&self, camera_id: &str) {
        self.inner.0.lock().unwrap().expelled.remove(camera_id);
    }

    pub fn is_broken(&self) -> bool {
        self.inner.0.lock().unwrap().broken
    }

    /// Break the barrier. All currently waiting threads are released
    /// with `wait()` returning `false`. Subsequent `wait()` calls also
    /// return `false` immediately.
    pub fn break_barrier(&self) {
        let (lock, cvar) = &*self.inner;
        let mut state = lock.lock().unwrap();
        state.broken = true;
        cvar.notify_all();
    }

    /// Change the expected participant count. Intended to be called when
    /// the camera group's camera set changes (add or remove cameras).
    ///
    /// SAFETY: Only call this when no participants are blocked at `wait()` —
    /// otherwise the new total may not match the partial count and the
    /// barrier may release at the wrong moment. The intended call site is
    /// inside `CameraGroup::apply()` while the group is paused (cameras
    /// are in their responsive polling loops, not at the barrier).
    ///
    /// If `count` is non-zero (some participants have already called
    /// `wait()`), this resets `count` to zero to avoid the new total
    /// being satisfied prematurely. Bumps `generation` so any thread
    /// that does happen to be waiting wakes up and re-checks.
    pub fn set_total(&self, new_total: usize) {
        assert!(new_total > 0, "BreakableBarrier requires at least 1 participant");
        let (lock, cvar) = &*self.inner;
        let mut state = lock.lock().unwrap();
        state.total = new_total;
        state.release();
        cvar.notify_all();
    }
}

impl Clone for BreakableBarrier {
    fn clone(&self) -> Self {
        Self {
            inner: self.inner.clone(),
        }
    }
}

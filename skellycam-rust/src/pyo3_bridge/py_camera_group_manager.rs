//! PyO3CameraGroupManager — Python-facing wrapper for the Rust camera group.
//! Handles PyDict → CameraGroupConfig conversion and provides frame polling
//! via `get_latest_frame_payloads()`.
//!
//! All lifecycle logic is delegated to `CameraGroup`. This module is a
//! thin adapter — Python type conversion only.

use std::sync::{Arc, Mutex};
use std::collections::HashMap;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict};

use crate::camera::{detect_cameras, CameraConfig, CameraDetection, CameraIdentity};
use crate::camera_group::{CameraGroup, CameraGroupConfig, CameraStatus};

// ── PyO3 class ─────────────────────────────────────────────────────────────

#[pyclass(name = "CameraGroupManager")]
pub struct PyO3CameraGroupManager {
    groups: HashMap<String, Arc<Mutex<CameraGroup>>>,
    /// Each group's frame slots, so polling never waits on a group's lock (held for seconds by a stop or a
    /// reconfiguration) while holding the GIL.
    slots: HashMap<String, FrameSlots>,
    camera_statuses: Vec<CameraStatus>,
}

#[pymethods]
impl PyO3CameraGroupManager {
    #[new]
    fn new() -> Self {
        Self {
            groups: HashMap::new(),
            slots: HashMap::new(),
            camera_statuses: Vec::new(),
        }
    }

    /// Create a camera group from a Python dict mapping camera_id → config_dict.
    ///
    /// Detects all cameras, matches each config entry to a physical device by
    /// `camera_index`, and starts a new `CameraGroup`. The group runs until
    /// `close_all_groups()` is called or the manager is dropped.
    pub fn create_or_update_group(
        manager: Py<Self>,
        py: Python<'_>,
        configs: &Bound<'_, PyDict>,
    ) -> PyResult<String> {
        let all_cameras = py.detach(detect_cameras)
            .map_err(|e| {
                PyRuntimeError::new_err(format!("Camera detection failed: {e}"))
            })?;

        if all_cameras.is_empty() {
            return Err(PyRuntimeError::new_err("No cameras detected"));
        }

        let mut rust_configs: HashMap<String, CameraGroupConfig> = HashMap::new();

        for (key, value) in configs.iter() {
            let python_camera_id: String = key.extract()?;
            let parsed = parse_config_entry(&value, &python_camera_id)?;

            let mut identity = all_cameras
                .iter()
                .find(|d| d.identity.camera_index == parsed.camera_index as i32)
                .map(|d| d.identity.clone())
                .ok_or_else(|| {
                    PyValueError::new_err(format!(
                        "Camera index {} not found (available: {})",
                        parsed.camera_index,
                        all_cameras
                            .iter()
                            .map(|d| d.identity.camera_index.to_string())
                            .collect::<Vec<_>>()
                            .join(", ")
                    ))
                })?;

            identity.camera_id = python_camera_id;
            rust_configs.insert(parsed.camera_id.clone(), parsed.into_group_config(identity));
        }

        if rust_configs.is_empty() {
            return Err(PyValueError::new_err("No valid camera configs provided"));
        }

        let mut group = CameraGroup::new(rust_configs);
        py.detach(|| group.start())
            .map_err(|e| {
                PyRuntimeError::new_err(format!("Failed to start camera group: {e}"))
            })?;

        // Borrow only to publish the completed group. Detection and startup
        // detach from Python, so state/frame polling must remain available.
        let mut manager = manager.borrow_mut(py);
        manager.camera_statuses = group.camera_statuses();

        let group_id = group.group_id().to_string();

        manager.slots.insert(group_id.clone(), group.frame_slots());
        manager.groups.insert(group_id.clone(), Arc::new(Mutex::new(group)));
        Ok(group_id)
    }

    /// UI previews of each group's newest frameset that is newer than `if_newer_than`.
    ///
    /// Returns a dict mapping group_id -> (frame_number, timestamp_ns, payload): a read-only buffer (wrap it in a
    /// memoryview; no copy). A poll with nothing new reads one atomic per group and returns at once; otherwise
    /// each preview is built without the GIL: rotated, scaled to `display_sizes` (camera_id -> (width, height))
    /// but at most half size, JPEG q60, in the shared wire layout.
    #[pyo3(signature = (if_newer_than = None, display_sizes = None))]
    fn get_latest_frame_payloads(
        manager: Py<Self>,
        py: Python<'_>,
        if_newer_than: Option<i64>,
        display_sizes: Option<&Bound<'_, PyDict>>,
    ) -> PyResult<Py<PyDict>> {
        let threshold = if_newer_than.unwrap_or(-1);
        let result = PyDict::new(py);
        let newer: Vec<(String, FrameSlots)> = manager.borrow(py).slots.iter()
            .filter(|(_, slots)| slots.newest_frame_number() > threshold)
            .map(|(id, slots)| (id.clone(), slots.clone()))
            .collect();
        if newer.is_empty() {
            return Ok(result.into());
        }
        let display_sizes: HashMap<String, (u32, u32)> = match display_sizes {
            Some(sizes) => sizes.extract()?,
            None => HashMap::new(),
        };
        let built = py.detach(|| {
            newer.into_iter()
                .map(|(group_id, slots)| (group_id, slots.frontend_payload(threshold, &display_sizes)))
                .collect::<Vec<_>>()
        });
        for (group_id, payload) in built {
            match payload {
                Ok(Some(payload)) => result.set_item(
                    group_id.as_str(),
                    (payload.frame_number, payload.timestamp_ns, PyPayloadBuffer { bytes: payload.jpeg_bytes }),
                )?,
                Ok(None) => {}
                Err(error) => {
                    return Err(PyRuntimeError::new_err(format!("Preview for camera group {group_id} failed: {error}")));
                }
            }
        }
        Ok(result.into())
    }

    /// The newest frameset of `group_id` if it is newer than `if_newer_than`, held for
    /// `Frameset.decode_into`. `None` when there is none yet or nothing newer.
    #[pyo3(signature = (group_id, if_newer_than = -1))]
    fn newest_frameset(&self, group_id: &str, if_newer_than: i64) -> PyResult<Option<PyFrameset>> {
        let slots = self.group_slots(group_id)?;
        let frames = slots.newest_frames(if_newer_than).map_err(PyRuntimeError::new_err)?;
        Ok(frames.map(|frames| PyFrameset { frames }))
    }

    /// Go on without this camera: the others keep streaming, and a recording continues with black frames.
    fn drop_camera(&self, group_id: &str, camera_id: &str) -> PyResult<()> {
        self.group_slots(group_id)?.losses.request_drop(camera_id);
        Ok(())
    }

    /// Cameras whose frame the group is currently held up by.
    fn awaited_cameras(&self, group_id: &str) -> PyResult<Vec<String>> {
        Ok(self.group_slots(group_id)?.losses.awaited())
    }

    /// Cameras that left the group while it was running.
    fn lost_cameras(&self, group_id: &str) -> PyResult<Vec<String>> {
        Ok(self.group_slots(group_id)?.losses.lost())
    }

    /// Whether the group's frame loop is running; it ends when its last camera is lost.
    fn is_group_alive(&self, group_id: &str) -> bool {
        self.slots.get(group_id).is_some_and(|slots| slots.alive.load(std::sync::atomic::Ordering::SeqCst))
    }

    /// Poll for latest raw per-camera JPEG bytes across all groups.
    ///
    /// Returns a dict mapping group_id → dict of camera_id → frame metadata.
    /// Each camera dict contains: camera_index, width, height, jpeg_bytes.
    /// These are the raw MJPEG bytes from the camera, before any frontend
    /// encoding or wire-format packing — suitable for direct image validation.
    fn get_latest_raw_frames(
        &self,
        py: Python<'_>,
    ) -> Py<PyDict> {
        let result = PyDict::new(py);

        for (group_id, slots) in &self.slots {
            if let Ok(Some(raw_frames)) = slots.newest_frames(-1) {
                let group_dict = PyDict::new(py);
                for frame in &raw_frames {
                    let frame_dict = PyDict::new(py);
                    let _ = frame_dict.set_item("camera_index", frame.camera_index);
                    let _ = frame_dict.set_item("width", frame.width);
                    let _ = frame_dict.set_item("height", frame.height);
                    let _ = frame_dict.set_item("frame_number", frame.frame_number);
                    let timestamps = PyDict::new(py);
                    for (key, value) in [
                        ("loop_start_ns", frame.timestamps.loop_start_ns),
                        ("frame_available_ns", frame.timestamps.frame_available_ns),
                        ("post_jpeg_extract_ns", frame.timestamps.post_jpeg_extract_ns),
                        ("pre_send_ns", frame.timestamps.pre_send_ns),
                        ("gatherer_received_ns", frame.timestamps.gatherer_received_ns),
                    ] { let _ = timestamps.set_item(key, value); }
                    let _ = frame_dict.set_item("timestamps", timestamps);
                    let _ = frame_dict.set_item("jpeg_bytes", PyBytes::new(py, &frame.jpeg_bytes));
                    let _ = group_dict.set_item(frame.camera_id.as_str(), frame_dict);
                }
                let _ = result.set_item(group_id.as_str(), group_dict);
            }
        }

        result.into()
    }

    /// Pause all camera groups (suppress downstream frame sends).
    pub fn pause(manager: Py<Self>, py: Python<'_>) {
        let groups = manager.borrow(py).groups.clone();
        // A group's lock can be held for seconds (stop, reconfigure): wait for it without the GIL.
        py.detach(|| {
            for group_mutex in groups.values() {
                if let Ok(mut group) = group_mutex.lock() {
                    group.pause();
                }
            }
        });
    }

    /// Unpause all camera groups (resume downstream frame sends).
    pub fn unpause(manager: Py<Self>, py: Python<'_>) {
        let groups = manager.borrow(py).groups.clone();
        py.detach(|| {
            for group_mutex in groups.values() {
                if let Ok(mut group) = group_mutex.lock() {
                    group.unpause();
                }
            }
        });
    }

    /// Toggle pause state across all camera groups.
    /// If any group is paused, unpause all; otherwise pause all.
    pub fn pause_unpause_all(manager: Py<Self>, py: Python<'_>) {
        let groups = manager.borrow(py).groups.clone();
        let any_paused = py.detach(|| groups.values().any(|m| {
            m.lock().map(|g| g.is_paused()).unwrap_or(false)
        }));
        if any_paused {
            Self::unpause(manager, py);
        } else {
            Self::pause(manager, py);
        }
    }

    /// Apply updated camera configs to an existing group.
    ///
    /// Takes a Python dict mapping camera_id → config_dict (same format as
    /// `create_or_update_group`). Calls `CameraGroup::apply()` which diffs
    /// the configs and applies changes (reconfigure, add, or remove cameras).
    /// Runs without the GIL, so Python threads keep polling frames during the
    /// change, and detects devices only when the request adds a camera.
    fn apply_configs(
        manager: Py<Self>,
        py: Python<'_>,
        group_id: &str,
        configs: &Bound<'_, PyDict>,
    ) -> PyResult<()> {
        let group = manager.borrow(py).groups.get(group_id).cloned()
            .ok_or_else(|| PyValueError::new_err(format!("Group '{group_id}' not found")))?;
        Self::apply_to_group(py, group, configs, detect_cameras)
    }

    /// Return a JSON string of the latest performance snapshot from the gatherer.
    fn get_performance_snapshot(&self) -> Option<String> {
        for group_mutex in self.groups.values() {
            if let Ok(group) = group_mutex.lock() {
                if let Some(snapshot) = group.latest_performance_snapshot() {
                    return Some(snapshot);
                }
            }
        }
        None
    }

    /// Start recording across all camera groups.
    #[pyo3(signature = (output_dir, label = None))]
    pub fn start_recording(&self, output_dir: &str, label: Option<&str>) -> PyResult<()> {
        use crate::camera_group::RecordingParams;
        let params = RecordingParams {
            output_dir: output_dir.to_string(),
            label: label.map(|s| s.to_string()),
        };
        for group_mutex in self.groups.values() {
            let mut group = group_mutex.lock().unwrap();
            group.start_recording(params.clone())
                .map_err(|e| {
                    PyRuntimeError::new_err(format!("Failed to start recording: {e}"))
                })?;
        }
        Ok(())
    }

    /// Stop recording across all camera groups and return summaries.
    pub fn stop_recording(&self, py: Python<'_>) -> PyResult<Py<PyDict>> {
        let result = PyDict::new(py);
        for (group_id, group_mutex) in &self.groups {
            let mut group = group_mutex.lock().unwrap();
            match group.stop_recording() {
                Ok(summary) => {
                    let summary_dict = recording_summary_to_pydict(py, &summary)?;
                    result.set_item(group_id.as_str(), summary_dict)?;
                }
                Err(e) => {
                    return Err(PyRuntimeError::new_err(format!(
                        "Failed to stop recording for group {group_id}: {e}"
                    )));
                }
            }
        }
        Ok(result.into())
    }

    /// Shut down and remove all camera groups.
    pub fn close_all_groups(manager: Py<Self>, py: Python<'_>) {
        let groups = {
            let mut manager = manager.borrow_mut(py);
            manager.slots.clear();
            manager.camera_statuses.clear();
            std::mem::take(&mut manager.groups)
        };
        py.detach(|| {
            for (_, group) in groups {
                let _ = group.lock().unwrap().shutdown();
            }
        });
    }

    /// Return the group IDs of all active groups.
    pub fn list_groups(&self) -> Vec<String> {
        self.groups.keys().cloned().collect()
    }

    /// Return the number of active groups.
    pub fn group_count(&self) -> usize {
        self.groups.len()
    }

    /// Group-scoped operations used by the application's camera-group adapter.
    pub fn pause_group(manager: Py<Self>, py: Python<'_>, group_id: &str, paused: bool) -> PyResult<()> {
        let group = manager.borrow(py).groups.get(group_id).cloned()
            .ok_or_else(|| PyValueError::new_err("Unknown camera group"))?;
        py.detach(|| {
            let mut group = group.lock().unwrap();
            if paused { group.pause(); } else { group.unpause(); }
        });
        Ok(())
    }

    #[pyo3(signature = (group_id, output_dir, label = None))]
    pub fn start_group_recording(&self, group_id: &str, output_dir: &str, label: Option<&str>) -> PyResult<()> {
        let mut group = self.groups.get(group_id)
            .ok_or_else(|| PyValueError::new_err("Unknown camera group"))?.lock().unwrap();
        group.start_recording(crate::camera_group::RecordingParams {
            output_dir: output_dir.into(), label: label.map(str::to_owned),
        }).map_err(|error| PyRuntimeError::new_err(error.to_string()))
    }

    pub fn stop_group_recording(manager: Py<Self>, py: Python<'_>, group_id: &str) -> PyResult<Py<PyDict>> {
        let group = manager.borrow(py).groups.get(group_id).cloned()
            .ok_or_else(|| PyValueError::new_err("Unknown camera group"))?;
        let summary = py.detach(|| group.lock().unwrap().stop_recording())
            .map_err(|error| PyRuntimeError::new_err(error.to_string()))?;
        recording_summary_to_pydict(py, &summary)
    }

    pub fn close_group(manager: Py<Self>, py: Python<'_>, group_id: &str) -> PyResult<()> {
        // Release the exclusive Python borrow before detaching for shutdown.
        // Other Python threads may poll the remaining groups during this wait.
        let group = {
            let mut manager = manager.borrow_mut(py);
            manager.slots.remove(group_id);
            manager.groups.remove(group_id)
        };
        if let Some(group) = group {
            py.detach(|| group.lock().unwrap().shutdown())
                .map_err(|error| PyRuntimeError::new_err(error.to_string()))?;
        }
        Ok(())
    }

    /// Serialize the manager's state to a Python dict.
    fn to_state_dict(manager: Py<Self>, py: Python<'_>) -> PyResult<Py<PyDict>> {
        let result = PyDict::new(py);
        let groups_dict = PyDict::new(py);

        // Read every group without the GIL (a group's lock can be held for seconds), then build the dicts.
        let groups = manager.borrow(py).groups.clone();
        let states: Vec<(String, String, Vec<CameraStatus>, bool, bool)> = py.detach(|| {
            groups.into_iter()
                .map(|(group_id, group_mutex)| {
                    let group = group_mutex.lock().unwrap();
                    (group_id, group.group_id().to_string(), group.camera_statuses(), group.is_paused(), group.is_recording())
                })
                .collect()
        });
        for (group_id, native_group_id, statuses, is_paused, is_recording) in states {
            let group_state = PyDict::new(py);
            group_state.set_item("group_id", native_group_id)?;
            group_state.set_item("camera_count", statuses.len())?;

            let cameras_list: Vec<Py<PyDict>> = statuses
                .iter()
                .map(|cam| {
                    let d = PyDict::new(py);
                    d.set_item("camera_index", cam.camera_index)?;
                    d.set_item("display_name", &cam.camera_name)?;
                    d.set_item("unique_identifier", &cam.config.camera_id)?;
                    d.set_item("width", cam.config.width as i32)?;
                    d.set_item("height", cam.config.height as i32)?;
                    d.set_item("is_paused", is_paused)?;
                    d.set_item("is_recording", is_recording)?;
                    Ok(d.into())
                })
                .collect::<PyResult<Vec<_>>>()?;

            group_state.set_item("cameras", cameras_list)?;
            groups_dict.set_item(group_id.as_str(), group_state)?;
        }

        result.set_item("camera_groups", groups_dict)?;
        Ok(result.into())
    }

    fn __repr__(&self) -> String {
        format!(
            "CameraGroupManager(groups={})",
            self.groups.len()
        )
    }
}

impl PyO3CameraGroupManager {
    fn group_slots(&self, group_id: &str) -> PyResult<&FrameSlots> {
        self.slots.get(group_id).ok_or_else(|| PyValueError::new_err(format!("No camera group {group_id}")))
    }

    /// `apply_configs` with an injectable device detector, for hardware-free tests.
    #[cfg(test)]
    fn apply_configs_with(
        &self,
        py: Python<'_>,
        group_id: &str,
        configs: &Bound<'_, PyDict>,
        detect: impl FnOnce() -> anyhow::Result<Vec<CameraDetection>> + Send,
    ) -> PyResult<()> {
        let group = self.groups.get(group_id).cloned()
            .ok_or_else(|| PyValueError::new_err(format!("Group '{group_id}' not found")))?;
        Self::apply_to_group(py, group, configs, detect)
    }

    fn apply_to_group(
        py: Python<'_>,
        group_mutex: Arc<Mutex<CameraGroup>>,
        configs: &Bound<'_, PyDict>,
        detect: impl FnOnce() -> anyhow::Result<Vec<CameraDetection>> + Send,
    ) -> PyResult<()> {

        let mut requested: Vec<(String, ParsedConfigEntry)> = Vec::new();
        for (key, value) in configs.iter() {
            let python_camera_id: String = key.extract()?;
            let parsed = parse_config_entry(&value, &python_camera_id)?;
            requested.push((python_camera_id, parsed));
        }

        // Cameras already in the group keep their identity; only a request
        // that adds a camera needs device detection.
        py.detach(move || {
            let known: HashMap<String, CameraIdentity> = group_mutex
                .lock()
                .unwrap()
                .camera_identities()
                .into_iter()
                .map(|identity| (identity.camera_id.clone(), identity.clone()))
                .collect();

            let detected = if requested.iter().any(|(id, _)| !known.contains_key(id)) {
                detect().map_err(|e| {
                    PyRuntimeError::new_err(format!("Camera detection failed: {e}"))
                })?
            } else {
                Vec::new()
            };

            let mut rust_configs: HashMap<String, CameraGroupConfig> = HashMap::new();
            for (python_camera_id, parsed) in requested {
                let mut identity = known
                    .get(&python_camera_id)
                    .cloned()
                    .or_else(|| {
                        detected
                            .iter()
                            .find(|d| d.identity.camera_index == parsed.camera_index as i32)
                            .map(|d| d.identity.clone())
                    })
                    .unwrap_or_else(|| CameraIdentity {
                        camera_name: format!("Camera {}", parsed.camera_index),
                        camera_index: parsed.camera_index as i32,
                        camera_id: parsed.camera_id.clone(),
                        device_path: String::new(),
                        formats: vec![],
                    });

                identity.camera_id = python_camera_id;
                rust_configs.insert(parsed.camera_id.clone(), parsed.into_group_config(identity));
            }

            let mut group = group_mutex.lock().unwrap();
            if group.state() == crate::camera_group::CameraGroupState::Stopped {
                return Err(PyRuntimeError::new_err("Camera group closed during config update"));
            }
            group.apply(rust_configs)
                .map_err(|e| PyRuntimeError::new_err(format!("Config apply failed: {e}")))
        })
    }

    fn close_all_groups_inner(&mut self) {
        self.slots.clear();
        for (id, mutex) in self.groups.drain() {
            let mut group = mutex.lock().unwrap();
            let _ = group.shutdown();
            tracing::info!("Closed camera group {id}");
        }
        self.camera_statuses.clear();
    }
}

impl Default for PyO3CameraGroupManager {
    fn default() -> Self {
        Self::new()
    }
}

impl Drop for PyO3CameraGroupManager {
    fn drop(&mut self) {
        self.close_all_groups_inner();
    }
}

// ── Helpers ─────────────────────────────────────────────────────────────────

/// Parsed fields from one Python config dict entry (before identity resolution).
struct ParsedConfigEntry {
    camera_id: String,
    camera_index: u32,
    width: u32,
    height: u32,
    exposure: i32,
    exposure_mode: String,
    framerate: f64,
    rotation: i32,
}

/// Extract config fields from a single Python dict value.
///
/// Handles both object-attribute access (`obj.camera_index`) and dict-key
/// access (`obj["camera_index"]`), matching the dual getattr/get_item pattern
/// Python developers expect from a Rust-backed API.
fn parse_config_entry(
    value: &Bound<'_, PyAny>,
    python_camera_id: &str,
) -> PyResult<ParsedConfigEntry> {
    let camera_index: i32 = value
        .getattr("get")
        .and_then(|get| get.call1(("camera_index",)))
        .or_else(|_| value.getattr("camera_index"))
        .and_then(|v| v.extract())
        .or_else(|_| value.get_item("camera_index")?.extract())?;

    let camera_id = get_field_string(value, "camera_id", python_camera_id);
    let width = get_field_i32(value, "width", 1280) as u32;
    let height = get_field_i32(value, "height", 720) as u32;
    let exposure = get_field_i32(value, "exposure", -7);
    let exposure_mode = get_field_string(value, "exposure_mode", "MANUAL");
    let framerate = get_field_f64(value, "framerate", -1.0);
    let rotation = get_field_i32(value, "rotation", -1);

    Ok(ParsedConfigEntry {
        camera_id,
        camera_index: camera_index as u32,
        width,
        height,
        exposure,
        exposure_mode,
        framerate,
        rotation,
    })
}

impl ParsedConfigEntry {
    fn into_group_config(self, identity: CameraIdentity) -> CameraGroupConfig {
        CameraGroupConfig {
            capture_config: CameraConfig {
                camera_id: self.camera_id.clone(),
                camera_index: self.camera_index,
                width: self.width,
                height: self.height,
                exposure: self.exposure,
                exposure_mode: self.exposure_mode,
                framerate: self.framerate,
                rotation: self.rotation,
            },
            identity,
        }
    }
}

fn get_field_i32(value: &Bound<'_, PyAny>, name: &str, default: i32) -> i32 {
    value
        .getattr(name)
        .and_then(|v| v.extract())
        .or_else(|_| value.get_item(name)?.extract())
        .unwrap_or(default)
}

fn get_field_f64(value: &Bound<'_, PyAny>, name: &str, default: f64) -> f64 {
    value
        .getattr(name)
        .and_then(|v| v.extract())
        .or_else(|_| value.get_item(name)?.extract())
        .unwrap_or(default)
}

fn get_field_string(
    value: &Bound<'_, PyAny>,
    name: &str,
    default: &str,
) -> String {
    value
        .getattr(name)
        .and_then(|v| v.extract::<String>())
        .or_else(|_| value.get_item(name)?.extract::<String>())
        .unwrap_or_else(|_| default.to_string())
}

fn recording_summary_to_pydict(
    py: Python<'_>,
    summary: &crate::recording::finalizer::RecordingSummary,
) -> PyResult<Py<PyDict>> {
    if summary.recording_dir.as_os_str().is_empty() || summary.total_frames_per_camera == 0 {
        return Err(PyRuntimeError::new_err("Native recording failed to finalize all camera videos and timestamps; see recorder logs"));
    }
    let d = PyDict::new(py);
    d.set_item("total_frames_per_camera", summary.total_frames_per_camera)?;
    d.set_item(
        "video_paths",
        summary
            .video_paths
            .iter()
            .map(|p| p.to_string_lossy().to_string())
            .collect::<Vec<_>>(),
    )?;
    d.set_item(
        "csv_paths",
        summary
            .csv_paths
            .iter()
            .map(|p| p.to_string_lossy().to_string())
            .collect::<Vec<_>>(),
    )?;
    d.set_item("first_blank_frame_by_camera",
               summary.first_blank_frames.iter().cloned().collect::<HashMap<String, i64>>())?;
    if let Some(ref stats) = summary.stats {
        let stats_json = serde_json::to_string(stats)
            .map_err(|e| PyRuntimeError::new_err(format!("stats serialization: {e}")))?;
        d.set_item("stats_json", stats_json)?;
    }
    Ok(d.into())
}

// Non-PyO3 methods — called from Rust (e.g., freemocap's PyO3 bridge)
/// A preview payload owned by Rust and shared with Python as a read-only buffer: `memoryview(payload)` reads
/// these bytes in place, without a copy.
#[pyclass(name = "PayloadBuffer", frozen)]
pub struct PyPayloadBuffer {
    bytes: Vec<u8>,
}

#[pymethods]
impl PyPayloadBuffer {
    unsafe fn __getbuffer__(slf: Bound<'_, Self>, view: *mut pyo3::ffi::Py_buffer, flags: std::os::raw::c_int) -> PyResult<()> {
        let bytes = &slf.get().bytes;
        // Read-only view of `bytes`; the view holds a reference to this object, keeping the bytes alive.
        if unsafe {
            pyo3::ffi::PyBuffer_FillInfo(view, slf.as_ptr(), bytes.as_ptr() as *mut std::ffi::c_void,
                                         bytes.len() as pyo3::ffi::Py_ssize_t, 1, flags)
        } == -1 {
            return Err(PyErr::fetch(slf.py()));
        }
        Ok(())
    }

    unsafe fn __releasebuffer__(&self, _view: *mut pyo3::ffi::Py_buffer) {}

    fn __len__(&self) -> usize {
        self.bytes.len()
    }
}

/// One camera group's frameset (every camera's JPEG, frame number and grab bracket), held so the JPEGs can
/// be decoded into memory the caller owns.
#[pyclass(name = "Frameset")]
pub struct PyFrameset {
    frames: Vec<RawFrame>,
}

/// A caller-owned buffer, kept alive by its `PyBuffer` while threads write into it.
struct Destination(*mut u8, usize);
unsafe impl Send for Destination {}

#[pymethods]
impl PyFrameset {
    #[getter]
    fn frame_number(&self) -> i64 {
        self.frames[0].frame_number
    }

    /// camera_id -> {camera_index, width, height, rotation, loop_start_ns, frame_available_ns}.
    fn cameras<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let cameras = PyDict::new(py);
        for frame in &self.frames {
            let camera = PyDict::new(py);
            camera.set_item("camera_index", frame.camera_index)?;
            camera.set_item("width", frame.width)?;
            camera.set_item("height", frame.height)?;
            camera.set_item("rotation", frame.rotation)?;
            camera.set_item("loop_start_ns", frame.timestamps.loop_start_ns)?;
            camera.set_item("frame_available_ns", frame.timestamps.frame_available_ns)?;
            cameras.set_item(frame.camera_id.as_str(), camera)?;
        }
        Ok(cameras)
    }

    /// Decode every camera's JPEG at full size, BGR, sensor orientation, into `targets[camera_id]`: a
    /// writable C-contiguous buffer of height * width * 3 bytes, such as a SkellyCam shared-memory image.
    /// Cameras decode in parallel without the GIL. Exact by default (as OpenCV's decoder); `fast_dct` and
    /// `fast_upsample` select libjpeg-turbo's faster, inexact decode options.
    #[pyo3(signature = (targets, fast_dct = false, fast_upsample = false))]
    fn decode_into(&self, py: Python<'_>, targets: &Bound<'_, PyDict>, fast_dct: bool, fast_upsample: bool) -> PyResult<()> {
        use crate::camera_group::jpeg::{FAST_DCT, FAST_UPSAMPLE};
        let flags = if fast_dct { FAST_DCT } else { 0 } | if fast_upsample { FAST_UPSAMPLE } else { 0 };
        let mut buffers = Vec::with_capacity(self.frames.len());
        for frame in &self.frames {
            let target = targets.get_item(frame.camera_id.as_str())?
                .ok_or_else(|| PyValueError::new_err(format!("No destination for camera {}", frame.camera_id)))?;
            let buffer = PyBuffer::<u8>::get(&target)?;
            if buffer.readonly() || !buffer.is_c_contiguous() {
                return Err(PyValueError::new_err(format!(
                    "Destination for camera {} must be writable and C-contiguous", frame.camera_id)));
            }
            buffers.push(buffer);
        }
        let destinations: Vec<Destination> = buffers.iter()
            .map(|buffer| Destination(buffer.buf_ptr() as *mut u8, buffer.len_bytes()))
            .collect();
        let frames = &self.frames;
        let decoded = py.detach(move || {
            // Each destination is a distinct buffer held by `buffers` until this returns.
            let slices = destinations.into_iter()
                .map(|destination| unsafe { std::slice::from_raw_parts_mut(destination.0, destination.1) })
                .collect();
            decode_frameset_into(frames, slices, flags)
        });
        drop(buffers);
        decoded.map_err(PyRuntimeError::new_err)
    }
}

// to access FrameSlots without going through Python.
impl PyO3CameraGroupManager {
    /// Extract `FrameSlots` for a given group. Called by the freemocap
    /// PyO3 bridge to wire a pipeline to a camera group without copying
    /// data through Python.
    pub fn get_frame_slots(&self, group_id: &str) -> Option<FrameSlots> {
        self.groups
            .get(group_id)
            .and_then(|m| m.lock().ok())
            .map(|group| group.frame_slots())
    }
}

use crate::camera_group::FrameSlots;
use crate::camera_group::dispatcher::RawFrame;
use crate::camera_group::pixels::decode_frameset_into;
use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyRuntimeError, PyValueError};

// ── Tests ───────────────────────────────────────────────────────────────────

#[cfg(test)]
mod tests {
    use super::*;

    /// Verify that `parse_config_entry` correctly extracts all fields from a
    /// Python dict using the dual getattr/get_item access pattern.
    #[test]
    fn parse_config_entry_extracts_all_fields() {
        pyo3::Python::initialize();
        Python::attach(|py| {
            let dict = PyDict::new(py);
            dict.set_item("camera_index", 2_i32).unwrap();
            dict.set_item("camera_id", "test_cam_01").unwrap();
            dict.set_item("width", 640_i32).unwrap();
            dict.set_item("height", 480_i32).unwrap();
            dict.set_item("exposure", -5_i32).unwrap();
            dict.set_item("exposure_mode", "AUTO").unwrap();
            dict.set_item("framerate", 60.0_f64).unwrap();
            dict.set_item("rotation", 1_i32).unwrap();

            let parsed = parse_config_entry(&dict.as_borrowed(), "fallback_id")
                .expect("parse_config_entry should succeed");

            assert_eq!(parsed.camera_id, "test_cam_01");
            assert_eq!(parsed.camera_index, 2);
            assert_eq!(parsed.width, 640);
            assert_eq!(parsed.height, 480);
            assert_eq!(parsed.exposure, -5);
            assert_eq!(parsed.exposure_mode, "AUTO");
            assert_eq!(parsed.framerate, 60.0);
            assert_eq!(parsed.rotation, 1);
        });
    }

    /// Fields not present in the dict should get sensible defaults.
    #[test]
    fn parse_config_entry_missing_fields_use_defaults() {
        pyo3::Python::initialize();
        Python::attach(|py| {
            let dict = PyDict::new(py);
            dict.set_item("camera_index", 0_i32).unwrap();

            let parsed = parse_config_entry(&dict.as_borrowed(), "fallback")
                .expect("parse_config_entry should succeed");

            assert_eq!(parsed.width, 1280);
            assert_eq!(parsed.height, 720);
            assert_eq!(parsed.exposure, -7);
            assert_eq!(parsed.exposure_mode, "MANUAL");
            assert_eq!(parsed.framerate, -1.0);
            assert_eq!(parsed.rotation, -1);
        });
    }

    /// When `camera_id` is absent, fall back to the Python dict key.
    #[test]
    fn parse_config_entry_falls_back_camera_id() {
        pyo3::Python::initialize();
        Python::attach(|py| {
            let dict = PyDict::new(py);
            dict.set_item("camera_index", 0_i32).unwrap();
            // camera_id absent — should use the fallback

            let parsed = parse_config_entry(&dict.as_borrowed(), "fallback_key")
                .expect("parse_config_entry should succeed");

            assert_eq!(parsed.camera_id, "fallback_key");
        });
    }

    /// `ParsedConfigEntry::into_group_config` produces a valid CameraGroupConfig.
    #[test]
    fn into_group_config_builds_valid_config() {
        let entry = ParsedConfigEntry {
            camera_id: "cam_1".into(),
            camera_index: 0,
            width: 640,
            height: 480,
            exposure: -7,
            exposure_mode: "MANUAL".into(),
            framerate: -1.0,
            rotation: -1,
        };

        let identity = CameraIdentity {
            camera_name: "Test Cam".into(),
            camera_index: 0,
            camera_id: "cam_1".into(),
            device_path: String::new(),
            formats: vec![],
        };

        let cfg = entry.into_group_config(identity);
        assert_eq!(cfg.capture_config.camera_id, "cam_1");
        assert_eq!(cfg.capture_config.width, 640);
        assert_eq!(cfg.capture_config.height, 480);
        assert_eq!(cfg.capture_config.exposure, -7);
    }

    /// A manager holding one started group whose camera "cam0" is a test
    /// double that records each `Configure` it receives.
    fn manager_with_fake_group(
        configures: std::sync::Arc<Mutex<Vec<CameraConfig>>>,
    ) -> PyO3CameraGroupManager {
        use crate::camera::{Camera, CameraCommand, CameraEvent};

        let identity = CameraIdentity {
            camera_name: "Test Cam".into(),
            camera_index: 0,
            camera_id: "cam0".into(),
            device_path: String::new(),
            formats: vec![],
        };
        let capture_config = CameraConfig {
            camera_id: "cam0".into(),
            camera_index: 0,
            width: 640,
            height: 480,
            exposure: -7,
            exposure_mode: "MANUAL".into(),
            framerate: 30.0,
            rotation: -1,
        };
        let mut group = CameraGroup::new(HashMap::from([(
            "cam0".to_string(),
            CameraGroupConfig { identity, capture_config },
        )]));
        group
            .start_with(|identity, config, _barrier, _paused, _first_frame| {
                let configures = configures.clone();
                Ok(Camera::spawn_fake(identity, config, move |commands, events| {
                    let _ = events.send(CameraEvent::Ready);
                    while let Ok(CameraCommand::Configure { config }) = commands.recv() {
                        configures.lock().unwrap().push(config);
                    }
                }))
            })
            .unwrap();
        PyO3CameraGroupManager {
            slots: HashMap::from([("group".to_string(), group.frame_slots())]),
            groups: HashMap::from([("group".to_string(), Arc::new(Mutex::new(group)))]),
            camera_statuses: Vec::new(),
        }
    }

    #[test]
    fn close_during_detached_preview_releases_manager_borrow() {
        use std::sync::{atomic::Ordering, mpsc, Arc};
        use std::time::Duration;

        Python::initialize();
        crate::init_logging("error");
        for close_all in [false, true] {
            let native = manager_with_fake_group(Arc::new(Mutex::new(Vec::new())));
            let slots = native.slots["group"].clone();
            // Enter the real preview path, then hold it at its first native lock.
            // No physical camera or scheduler-dependent encoding delay is needed.
            slots.newest_frame_number.store(1, Ordering::Release);
            let held_frames = slots.raw_frames.lock().unwrap();
            let manager = Python::attach(|py| Py::new(py, native).unwrap());
            let reader = Python::attach(|py| manager.clone_ref(py));
            let (started, entered) = mpsc::channel();
            let worker = std::thread::spawn(move || Python::attach(|py| {
                // Still holding the GIL: the caller can reattach only when the
                // production method detaches to read the held frames.
                started.send(()).unwrap();
                reader.bind(py).call_method0("get_latest_frame_payloads").map(|_| ())
                    .map_err(|error| error.to_string())
            }));
            entered.recv_timeout(Duration::from_secs(5)).unwrap();
            let closed = Python::attach(|py| {
                if close_all {
                    manager.bind(py).call_method0("close_all_groups")
                } else {
                    manager.bind(py).call_method1("close_group", ("group",))
                }.map(|_| ()).map_err(|error| error.to_string())
            });
            drop(held_frames);
            let preview = worker.join().unwrap();
            assert_eq!(closed, Ok(()), "close_all={close_all}");
            assert_eq!(preview, Ok(()));
            Python::attach(|py| {
                assert_eq!(manager.bind(py).call_method0("list_groups").unwrap().extract::<Vec<String>>().unwrap(), Vec::<String>::new());
                // Subsequent close and poll calls remain usable.
                manager.bind(py).call_method1("close_group", ("group",)).unwrap();
                manager.bind(py).call_method0("get_latest_frame_payloads").unwrap();
            });
        }
    }

    /// A Python request dict: camera_id → {camera_index, 640x480 @30, exposure}.
    fn camera_request<'py>(py: Python<'py>, cameras: &[(&str, i32, i32)]) -> Bound<'py, PyDict> {
        let request = PyDict::new(py);
        for &(camera_id, camera_index, exposure) in cameras {
            let camera = PyDict::new(py);
            camera.set_item("camera_index", camera_index).unwrap();
            camera.set_item("width", 640_i32).unwrap();
            camera.set_item("height", 480_i32).unwrap();
            camera.set_item("framerate", 30.0_f64).unwrap();
            camera.set_item("exposure", exposure).unwrap();
            request.set_item(camera_id, camera).unwrap();
        }
        request
    }

    /// Reconfiguring cameras already in the group needs no device detection
    /// (about 0.1-0.2 s on every step of a Recommend exposure sweep).
    #[test]
    fn apply_configs_reconfigures_known_cameras_without_detection() {
        use std::sync::atomic::{AtomicBool, Ordering};

        pyo3::Python::initialize();
        let configures = std::sync::Arc::new(Mutex::new(Vec::new()));
        let manager = manager_with_fake_group(configures.clone());
        // Report detection through a flag, not a panic: a panic while the
        // group lock is held would poison it and abort the test binary.
        let detected = std::sync::Arc::new(AtomicBool::new(false));
        let flag = detected.clone();
        let result = Python::attach(|py| {
            let request = camera_request(py, &[("cam0", 0, -5)]);
            manager
                .apply_configs_with(py, "group", &request, move || {
                    flag.store(true, Ordering::SeqCst);
                    anyhow::bail!("known cameras must not trigger device detection")
                })
                .map_err(|error| error.to_string())
        });
        assert!(!detected.load(Ordering::SeqCst), "known cameras must not trigger device detection");
        assert_eq!(result, Ok(()));
        let deadline = std::time::Instant::now() + std::time::Duration::from_secs(5);
        while configures.lock().unwrap().is_empty() && std::time::Instant::now() < deadline {
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        let exposures: Vec<i32> = configures.lock().unwrap().iter().map(|c| c.exposure).collect();
        assert_eq!(exposures, [-5]);
    }

    /// Adding a camera detects devices, without holding the GIL.
    #[test]
    fn apply_configs_detects_new_cameras_without_holding_the_gil() {
        use std::sync::atomic::{AtomicBool, Ordering};

        pyo3::Python::initialize();
        let manager = manager_with_fake_group(std::sync::Arc::new(Mutex::new(Vec::new())));
        let detected_without_gil = std::sync::Arc::new(AtomicBool::new(false));
        let flag = detected_without_gil.clone();
        let error = Python::attach(|py| {
            let request = camera_request(py, &[("cam0", 0, -7), ("cam1", 1, -7)]);
            manager
                .apply_configs_with(py, "group", &request, move || {
                    flag.store(unsafe { pyo3::ffi::PyGILState_Check() } == 0, Ordering::SeqCst);
                    anyhow::bail!("simulated detection failure")
                })
                .unwrap_err()
                .to_string()
        });
        assert!(detected_without_gil.load(Ordering::SeqCst), "detection ran with the GIL held");
        assert!(error.contains("Camera detection failed: simulated detection failure"), "{error}");
    }
}

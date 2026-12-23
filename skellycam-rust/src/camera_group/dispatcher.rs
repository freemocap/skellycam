//! Dispatcher thread — the single downstream consumer of `MultiFramePayload`.
//!
//! Spawned by `CameraGroup::start()`. Receives multiframes from the gatherer
//! via an unbounded channel and stores each camera's JPEG, unrotated, in the
//! latest-frames slot. Previews are built from that slot only when a consumer
//! asks for a newer frameset (`FrameSlots::frontend_payload`); recorders rotate
//! inside their own ffmpeg encode.
//!
//! When recording is active, per-camera JPEG frames are extracted and sent
//! via an unbounded channel to a dedicated recording thread — so the dispatcher
//! never blocks on ffmpeg pipe writes or CSV fsyncs.
//!
//! Spin-waits on the multiframe channel, the control channel, AND the recording
//! channel — never blocks, so config changes and recording commands stay responsive.

use std::collections::VecDeque;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicI64, AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use image::RgbImage;

use crate::camera::{CameraIdentity, FrameBytes, FrameLifecycleTimestamps, FramePacket, MultiFramePayload};
use crate::camera_group::recording_stats::RecordingStats;
use crate::recording::finalizer::RecordingSummary;
use crate::recording::{
    RecorderSpawnConfig, RecordingFrameData, RecordingHandle,
    VideoRecorderConfig, spawn_recording_thread,
};

use super::jpeg::encode_jpeg;
use super::losses::CONTINUES_WITHOUT_LOST_CAMERAS;
use super::types::{DispatcherCommand, SharedConfigMap};

// ── Frontend payload type ─────────────────────────────────────────────────

/// Encoded frontend payload for one frameset, built on request by
/// `FrameSlots::frontend_payload`.
#[derive(Clone)]
pub struct FrontendPayload {
    pub frame_number: i64,
    pub timestamp_ns: f64,
    /// True camera capture rate computed from consecutive `frame_available_ns`
    /// timestamps with frame-skip correction. Independent of dispatcher load.
    pub camera_fps: f64,
    pub jpeg_bytes: Vec<u8>,
}

/// Per-camera raw frame data — JPEG bytes with metadata, stored for on-demand
/// decoding by downstream consumers (tests, PyO3 bridge, image analysis).
///
/// The dispatcher clones these into a shared slot each multiframe. Decoding
/// happens only when a consumer calls `mjpeg_to_rgb()` — never on the hot path.
#[derive(Clone)]
pub struct RawFrame {
    pub camera_id: String,
    pub camera_index: i32,
    pub width: u32,
    pub height: u32,
    /// Rotation to apply for display and recording (SkellyCam / OpenCV rotation code,
    /// -1 = none); `jpeg_bytes` stays in sensor orientation.
    pub rotation: i32,
    pub jpeg_bytes: FrameBytes,
    /// Monotonic frame number — all cameras in the same multiframe share this.
    pub frame_number: i64,
    /// Per-frame lifecycle timestamps (loop_start, frame_available,
    /// post_jpeg_extract, pre_send, gatherer_received). All in nanoseconds
    /// since T=0 (process start).
    pub timestamps: FrameLifecycleTimestamps,
}

// ── Dispatcher spawn ────────────────────────────────────────────────────────

/// Spawn the dispatcher thread.
pub fn spawn_dispatcher(
    multi_frame_receiver: Receiver<MultiFramePayload>,
    control_receiver: Receiver<DispatcherCommand>,
    camera_fps: Arc<AtomicU64>,
    newest_frame_number: Arc<AtomicI64>,
    latest_raw_frames: Arc<Mutex<Option<Vec<RawFrame>>>>,
    recording_active: Arc<AtomicBool>,
    mut shared_configs: SharedConfigMap,
) -> JoinHandle<()> {
    thread::Builder::new()
        .name("dispatcher".into())
        .spawn(move || {
        // Recording state (only Some while recording)
        let mut recording_handle: Option<RecordingHandle> = None;
        let mut recording_stats: Option<RecordingStats> = None;
        let mut recorded_cameras: Vec<RecordedCamera> = Vec::new();
        let mut gatherer_running = true;
        let mut pending_recording: Option<super::types::RecordingParams> = None;

        // Camera FPS tracking — computed from consecutive frame_available_ns timestamps
        let mut prev_camera_ts: Option<f64> = None;
        let mut prev_camera_fn: Option<i64> = None;
        let mut frame_intervals = FrameIntervals::default();

        loop {
            // ── Drain all pending commands ──
            loop {
                let cmd = match control_receiver.try_recv() {
                    Ok(cmd) => cmd,
                    Err(mpsc::TryRecvError::Disconnected) if !gatherer_running => return,
                    Err(_) => break,
                };
                match cmd {
                    DispatcherCommand::StartRecording { params } => {
                        tracing::info!(
                            "[dispatcher] recording queued → {}",
                            params.output_dir
                        );
                        pending_recording = Some(params);
                    }
                    DispatcherCommand::StopRecording { response_tx } => {
                        recording_active.store(false, Ordering::SeqCst);
                        let stats_summary = recording_stats.take().map(|s| s.finalize());
                        let result = match recording_handle.take() {
                            Some(handle) => handle.stop(stats_summary)
                                .map(|summary| RecordingSummary {
                                    first_blank_frames: recorded_cameras.drain(..)
                                        .filter_map(|camera| Some((camera.camera_id, camera.blank?.first_frame_number)))
                                        .collect(),
                                    ..summary
                                })
                                .map_err(|error| {
                                    tracing::error!("[dispatcher] {error}");
                                    error.to_string()
                                }),
                            None => {
                                tracing::warn!("[dispatcher] StopRecording but no recording handle");
                                Ok(RecordingSummary {
                                    total_frames_per_camera: 0,
                                    video_paths: Vec::new(),
                                    csv_paths: Vec::new(),
                                    recording_dir: PathBuf::new(),
                                    stats: stats_summary,
                                    first_blank_frames: Vec::new(),
                                })
                            }
                        };
                        let _ = response_tx.send(result);
                        tracing::info!("[dispatcher] recording stopped");
                    }
                    DispatcherCommand::UpdateConfigs { configs } => {
                        shared_configs = configs;
                        // A new frame rate makes the measured intervals stale.
                        frame_intervals = FrameIntervals::default();
                        tracing::debug!(
                            "[dispatcher] updated configs: {} cameras",
                            shared_configs.len()
                        );
                    }
                    DispatcherCommand::Shutdown => {
                        // Clean up any in-progress recording
                        if recording_active.load(Ordering::SeqCst) {
                            recording_active.store(false, Ordering::SeqCst);
                            if let Some(handle) = recording_handle.take() {
                                handle.shutdown();
                            }
                        }
                        tracing::info!("[dispatcher] shutting down");
                        return;
                    }
                }
            }

            if !gatherer_running {
                // Every camera is gone, but a recording can still be stopped and saved.
                thread::sleep(Duration::from_millis(1));
                continue;
            }

            // ── Wait for the next multiframe (wakes on arrival; commands are checked every 1 ms) ──
            match multi_frame_receiver.recv_timeout(Duration::from_millis(1)) {
                Ok(payload) => {
                    frame_intervals.push(&payload);

                    // ── Deferred recorder setup (first multiframe after StartRecording) ──
                    // Builds spawn configs (fast, no ffmpeg spawn) then enqueues
                    // a Setup command so the recording thread spawns ffmpeg on its
                    // own thread. Returns immediately — the dispatcher never blocks.
                    if pending_recording.is_some() {
                        let params = pending_recording.take().unwrap();
                        match build_recorder_configs(
                            &params,
                            &payload,
                            &shared_configs,
                            &frame_intervals,
                        ) {
                            Ok((recorder_configs, csv_paths, session_dir, infos)) => {
                                let camera_count = payload.frames.len();
                                let dir_display = session_dir.display().to_string();
                                recording_stats = Some(RecordingStats::new(camera_count));
                                recorded_cameras = payload.frames.iter().map(RecordedCamera::new).collect();
                                recording_handle = Some(spawn_recording_thread(
                                    recorder_configs,
                                    csv_paths,
                                    session_dir,
                                    infos,
                                ));
                                recording_active.store(true, Ordering::SeqCst);
                                tracing::info!(
                                    "[dispatcher] recording started → {dir_display} ({camera_count} cameras)",
                                );
                            }
                            Err(e) => {
                                tracing::error!(
                                    "[dispatcher] failed to build recorder configs: {e}"
                                );
                                recording_active.store(false, Ordering::SeqCst);
                            }
                        }
                    }

                    // ── Each camera's bytes, shared (no copy) by raw_frames and recording ──
                    let jpeg_arcs: Vec<FrameBytes> = payload
                        .frames
                        .iter()
                        .map(|f| f.data.shared())
                        .collect();

                    // True camera capture rate from consecutive camera-side timestamps.
                    if !payload.frames.is_empty() {
                        let timestamp_ns = payload.frames.iter()
                            .map(|f| f.timestamps.frame_available_ns as f64)
                            .sum::<f64>() / payload.frames.len() as f64;
                        let frame_number = payload.frames[0].frame_number;
                        if let (Some(prev_ts), Some(prev_fn)) = (prev_camera_ts, prev_camera_fn) {
                            let delta_frames = frame_number - prev_fn;
                            if delta_frames > 0 && timestamp_ns > prev_ts {
                                let fps = 1_000_000_000.0 * delta_frames as f64 / (timestamp_ns - prev_ts);
                                camera_fps.store(fps.to_bits(), Ordering::Relaxed);
                            }
                        }
                        prev_camera_ts = Some(timestamp_ns);
                        prev_camera_fn = Some(frame_number);
                    }

                    // ── Store raw per-camera JPEGs for on-demand decode (Arc clone — no copy) ──
                    if let Ok(mut guard) = latest_raw_frames.lock() {
                        *guard = Some(
                            payload
                                .frames
                                .iter()
                                .zip(jpeg_arcs.iter())
                                .map(|(f, arc)| RawFrame {
                                    camera_id: f.identity.camera_id.clone(),
                                    camera_index: f.identity.camera_index,
                                    width: f.width,
                                    height: f.height,
                                    rotation: f.rotation,
                                    jpeg_bytes: Arc::clone(arc),
                                    frame_number: f.frame_number,
                                    timestamps: f.timestamps.clone(),
                                })
                                .collect(),
                        );
                        if let Some(first) = payload.frames.first() {
                            newest_frame_number.store(first.frame_number, Ordering::Release);
                        }
                    }

                    // ── Recording: send per-camera frames to recording thread (Arc clone — no copy) ──
                    if recording_active.load(Ordering::SeqCst) {
                        let post_encode_ns =
                            crate::timestamps::performance::performance_counter_nanoseconds();

                        if let (Some(handle), Some(stats)) =
                            (recording_handle.as_ref(), recording_stats.as_mut())
                        {
                            handle.send_frames(frames_to_record(&mut recorded_cameras, &payload), post_encode_ns);
                            stats.push_multiframe(&payload, post_encode_ns);
                            if let Some(reason) = handle.failure() {
                                // A writer failed: end the recording now; stopping it reports why.
                                tracing::error!("[dispatcher] recording ended: {reason}");
                                recording_active.store(false, Ordering::SeqCst);
                            }
                        }
                    }
                }
                Err(mpsc::RecvTimeoutError::Timeout) => {}
                Err(mpsc::RecvTimeoutError::Disconnected) => {
                    tracing::info!("[dispatcher] no more frames");
                    if !CONTINUES_WITHOUT_LOST_CAMERAS {
                        break;
                    }
                    gatherer_running = false;
                }
            }
        }
    })
    .expect("Failed to spawn dispatcher thread")
}

// ── Recording through a camera loss ─────────────────────────────────────────

/// A camera whose video is being recorded, by its writer's position. Once lost it stays lost: black frames
/// keep its video as long as the others, which every reader of a recording requires.
struct RecordedCamera {
    camera_id: String,
    width: u32,
    height: u32,
    blank: Option<BlankVideo>,
}

struct BlankVideo {
    first_frame_number: i64,
    jpeg: FrameBytes,
}

impl RecordedCamera {
    fn new(frame: &FramePacket) -> Self {
        Self { camera_id: frame.identity.camera_id.clone(), width: frame.width, height: frame.height, blank: None }
    }
}

/// One frame for every recorded camera. A black frame carries the timestamps of a camera that did capture it.
fn frames_to_record(cameras: &mut [RecordedCamera], payload: &MultiFramePayload) -> Vec<RecordingFrameData> {
    let Some(reference) = payload.frames.first() else { return Vec::new() };
    let mut frames = Vec::with_capacity(cameras.len());
    for (position, camera) in cameras.iter_mut().enumerate() {
        let captured = payload.frames.iter()
            .find(|frame| camera.blank.is_none() && frame.identity.camera_id == camera.camera_id);
        let (source, jpeg_bytes) = match captured {
            Some(frame) => (frame, frame.data.shared()),
            None => {
                let blank = match &mut camera.blank {
                    Some(blank) => blank,
                    None => match encode_jpeg(&RgbImage::new(camera.width, camera.height), BLANK_JPEG_QUALITY) {
                        Ok(jpeg) => {
                            tracing::warn!("[dispatcher] camera '{}' was lost at frame {}; recording black frames in its place",
                                           camera.camera_id, reference.frame_number);
                            camera.blank.insert(BlankVideo { first_frame_number: reference.frame_number, jpeg: Arc::new(jpeg) })
                        }
                        Err(error) => {
                            tracing::error!("[dispatcher] no black frame for camera '{}': {error}", camera.camera_id);
                            continue;
                        }
                    },
                };
                (reference, Arc::clone(&blank.jpeg))
            }
        };
        frames.push(RecordingFrameData {
            camera_index: position,
            jpeg_bytes,
            frame_number: source.frame_number,
            grab_timestamp_ns: source.timestamps.frame_available_ns,
            timestamps: source.timestamps.clone(),
        });
    }
    frames
}

const BLANK_JPEG_QUALITY: i32 = 90;

// ── Measured frame rate ─────────────────────────────────────────────────────

/// Each camera's most recent frame intervals, read to read (consecutive `frame_available_ns`), by position in
/// the frameset. A recording's videos carry their median rate, as the OpenCV backend's recorder does with its
/// last 1000 read-to-read intervals.
#[derive(Default)]
struct FrameIntervals {
    previous: Vec<Option<(i64, i64)>>,
    intervals: Vec<VecDeque<i64>>,
}

impl FrameIntervals {
    const WINDOW: usize = 1000;

    fn push(&mut self, payload: &MultiFramePayload) {
        if self.previous.len() != payload.frames.len() {
            *self = Self { previous: vec![None; payload.frames.len()], intervals: vec![VecDeque::new(); payload.frames.len()] };
        }
        for (position, frame) in payload.frames.iter().enumerate() {
            let now = (frame.frame_number, frame.timestamps.frame_available_ns);
            if let Some((number, time)) = self.previous[position].replace(now) {
                if now.0 == number + 1 && now.1 > time {
                    let intervals = &mut self.intervals[position];
                    if intervals.len() == Self::WINDOW {
                        intervals.pop_front();
                    }
                    intervals.push_back(now.1 - time);
                }
            }
        }
    }

    /// The median measured rate of the camera at `position`, if any interval was measured.
    fn median_fps(&self, position: usize) -> Option<f32> {
        let mut intervals: Vec<i64> = self.intervals.get(position)?.iter().copied().collect();
        if intervals.is_empty() {
            return None;
        }
        intervals.sort_unstable();
        Some((1e9 / intervals[intervals.len() / 2] as f64) as f32)
    }
}

// ── Recording lifecycle helpers ────────────────────────────────────────────

/// Build per-camera recorder spawn configs from the first multiframe.
///
/// Purely computational — computes paths and parameters, no I/O.
/// Directory creation happens in the recording thread's Setup handler so it
/// never blocks the dispatcher hot loop.
fn build_recorder_configs(
    params: &super::types::RecordingParams,
    payload: &MultiFramePayload,
    shared_configs: &SharedConfigMap,
    frame_intervals: &FrameIntervals,
) -> anyhow::Result<(
    Vec<RecorderSpawnConfig>,
    Vec<PathBuf>,
    PathBuf,
    Vec<(CameraIdentity, u32, u32)>,
)> {
    let session_name = params.label.clone().unwrap_or_else(|| {
        let now = chrono::Local::now();
        let gmt_offset = now.offset().local_minus_utc() / 3600;
        let base = now.format("%Y-%m-%dT%H_%M_%S").to_string();
        let tag = params.label.as_deref().unwrap_or("recording");
        format!("{base}_gmt{gmt_offset:+}_{tag}")
    });
    let output_dir = PathBuf::from(&params.output_dir);
    let session_dir = output_dir.join(&session_name);
    let videos_dir = session_dir.join("synchronized_videos");
    let timestamps_dir = videos_dir.join("timestamps").join("camera_timestamps");

    let mut recorder_configs = Vec::with_capacity(payload.frames.len());
    let mut csv_paths = Vec::with_capacity(payload.frames.len());
    let mut infos: Vec<(CameraIdentity, u32, u32)> =
        Vec::with_capacity(payload.frames.len());

    for (position, frame) in payload.frames.iter().enumerate() {
        let identity = &frame.identity;
        let video_path = videos_dir.join(format!("{session_name}.id-{}.idx-{}.mp4", identity.camera_id, identity.camera_index));
        let csv_path = timestamps_dir.join(format!("{session_name}.camera{}.timestamps.csv", identity.camera_id));

        // The video carries the frame rate measured from this camera's frames (median interval), as the
        // OpenCV backend's videos do; the negotiated rate only when no interval has been measured yet.
        let target_fps = match frame_intervals.median_fps(position) {
            Some(measured) => measured,
            None => shared_configs
                .get(&identity.camera_id)
                .and_then(|cfg| cfg.lock().ok().map(|guard| guard.framerate as f32))
                .filter(|negotiated| *negotiated > 0.0)
                .ok_or_else(|| anyhow::anyhow!("Camera {}: no measured or negotiated frame rate", identity.camera_id))?,
        };

        // ffmpeg receives the camera's JPEGs in sensor orientation and rotates while encoding,
        // so the video file has the rotated size.
        recorder_configs.push(RecorderSpawnConfig {
            output_path: video_path,
            identity: (**identity).clone(),
            width: frame.width,
            height: frame.height,
            rotation: frame.rotation,
            target_fps,
            config: VideoRecorderConfig::default(),
        });

        csv_paths.push(csv_path);
        let (video_width, video_height) =
            crate::camera_group::preview::rotated_size(frame.width, frame.height, frame.rotation);
        infos.push(((**identity).clone(), video_width, video_height));
    }

    Ok((recorder_configs, csv_paths, session_dir, infos))
}


#[cfg(test)]
mod tests {
    use std::sync::Arc;

    use super::*;
    use crate::camera::{FrameData, GathererTimestamps};

    fn frameset(frame_number: i64, available_ns: &[i64]) -> MultiFramePayload {
        MultiFramePayload {
            frames: available_ns.iter().enumerate().map(|(index, &frame_available_ns)| FramePacket {
                data: FrameData::Mjpg(Arc::new(Vec::new())),
                width: 64,
                height: 48,
                rotation: -1,
                timestamps: FrameLifecycleTimestamps { frame_available_ns, ..FrameLifecycleTimestamps::new() },
                identity: Arc::new(CameraIdentity {
                    camera_name: "Test Cam".into(),
                    camera_index: index as i32,
                    camera_id: format!("cam{index}"),
                    device_path: String::new(),
                    formats: Vec::new(),
                }),
                frame_number,
            }).collect(),
            frame_number,
            gatherer_timestamps: GathererTimestamps::new(),
        }
    }

    #[test]
    fn a_lost_camera_is_recorded_as_black_frames_until_the_end() {
        let mut cameras: Vec<_> = frameset(7, &[70, 71, 72]).frames.iter().map(RecordedCamera::new).collect();
        let numbers = |frames: &[RecordingFrameData]| -> Vec<_> {
            frames.iter().map(|frame| (frame.camera_index, frame.frame_number, frame.grab_timestamp_ns)).collect()
        };
        let all = frames_to_record(&mut cameras, &frameset(7, &[70, 71, 72]));
        assert_eq!(numbers(&all), [(0, 7, 70), (1, 7, 71), (2, 7, 72)]);
        let mut without_first = frameset(8, &[80, 81, 82]);
        without_first.frames.remove(0);
        let filled = frames_to_record(&mut cameras, &without_first);
        assert_eq!(numbers(&filled), [(0, 8, 81), (1, 8, 81), (2, 8, 82)]);
        assert!(filled[0].jpeg_bytes.starts_with(&[0xFF, 0xD8]));
        // Even if it returns, its video stays black: one change per recording, listed in its info file.
        let returned = frames_to_record(&mut cameras, &frameset(9, &[90, 91, 92]));
        assert_eq!(returned[0].jpeg_bytes, filled[0].jpeg_bytes);
        let first_blank: Vec<_> = cameras.iter().map(|camera| camera.blank.as_ref().map(|b| b.first_frame_number)).collect();
        assert_eq!(first_blank, [Some(8), None, None]);
    }

    /// Run with `cargo test --release --no-default-features --lib -- --ignored through_camera_losses`.
    #[test]
    #[ignore = "needs ffmpeg on PATH"]
    fn a_recording_goes_on_through_camera_losses_until_it_is_stopped() {
        use std::process::Command;
        let folder = std::env::temp_dir().join(format!("skellycam-loss-test-{}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        let picture = folder.join("camera.jpg");
        // 4:2:2 like many webcams' JPEGs, while the black frames are 4:2:0.
        assert!(Command::new("ffmpeg").args(["-v", "error", "-f", "lavfi", "-i", "color=white:size=64x48",
            "-frames:v", "1", "-pix_fmt", "yuvj422p"]).arg(&picture).status().unwrap().success());
        let jpeg: FrameBytes = Arc::new(std::fs::read(&picture).unwrap());
        let captured = |number: i64, present: &[usize]| {
            let time = number * 33_000_000;
            let mut payload = frameset(number, &[time, time, time]);
            for frame in &mut payload.frames {
                frame.data = FrameData::Mjpg(Arc::clone(&jpeg));
            }
            let mut index = 0..;
            payload.frames.retain(|_| present.contains(&index.next().unwrap()));
            payload
        };
        let configs = (0..3).map(|index| {
            let camera_id = format!("cam{index}");
            let config = crate::camera::CameraConfig {
                camera_id: camera_id.clone(), camera_index: index, width: 64, height: 48, exposure: -7,
                exposure_mode: "MANUAL".into(), framerate: 30.0, rotation: -1,
            };
            (camera_id, Arc::new(Mutex::new(config)))
        }).collect();
        let (frames, frame_receiver) = mpsc::channel();
        let (commands, command_receiver) = mpsc::channel();
        let newest = Arc::new(AtomicI64::new(-1));
        let dispatcher = spawn_dispatcher(frame_receiver, command_receiver, Arc::default(), Arc::clone(&newest),
                                          Arc::default(), Arc::default(), configs);
        let params = crate::camera_group::RecordingParams {
            output_dir: folder.join("recording").display().to_string(), label: None,
        };
        commands.send(DispatcherCommand::StartRecording { params }).unwrap();
        thread::sleep(Duration::from_millis(50));
        for number in 0..90 {
            let present: &[usize] = if number < 30 { &[0, 1, 2] } else if number < 60 { &[0, 2] } else { &[2] };
            frames.send(captured(number, present)).unwrap();
        }
        while newest.load(Ordering::SeqCst) < 89 {
            thread::sleep(Duration::from_millis(1));
        }
        drop(frames); // the last camera is lost too
        thread::sleep(Duration::from_millis(50));
        let (response, summary) = mpsc::channel();
        commands.send(DispatcherCommand::StopRecording { response_tx: response }).unwrap();
        let summary = summary.recv_timeout(Duration::from_secs(30)).unwrap().unwrap();
        let mut blank = summary.first_blank_frames.clone();
        blank.sort();
        assert_eq!(blank, [("cam0".to_string(), 60), ("cam1".to_string(), 30)]);
        for (video, first_blank) in summary.video_paths.iter().zip([60, 30, 90]) {
            let decoded = Command::new("ffmpeg").args(["-v", "error", "-i"]).arg(video)
                .args(["-f", "rawvideo", "-pix_fmt", "gray", "-"]).output().unwrap().stdout;
            let is_black: Vec<bool> = decoded.chunks(64 * 48)
                .map(|image| image.iter().map(|&pixel| pixel as u64).sum::<u64>() / (image.len() as u64) < 60)
                .collect();
            let expected: Vec<bool> = (0..90).map(|number| number >= first_blank).collect();
            assert_eq!(is_black, expected, "{}", video.display());
        }
        drop(commands);
        dispatcher.join().unwrap();
        std::fs::remove_dir_all(&folder).unwrap();
    }

    #[test]
    fn the_video_rate_is_the_median_measured_interval() {
        // These cameras at "60 fps": 16 ms apart, with a 33 ms gap every 24th frame (2026-11-10 recording).
        let mut intervals = FrameIntervals::default();
        let mut time = 0;
        for number in 0..200 {
            time += if number % 24 == 23 { 33_000_000 } else { 16_000_000 };
            intervals.push(&frameset(number, &[time, time + 1_000]));
        }
        assert_eq!(intervals.median_fps(0), Some(62.5));
        assert_eq!(intervals.median_fps(1), Some(62.5));
    }

    #[test]
    fn skipped_frame_numbers_and_a_new_camera_count_restart_the_measurement() {
        let mut intervals = FrameIntervals::default();
        intervals.push(&frameset(0, &[0]));
        intervals.push(&frameset(5, &[100_000_000])); // not consecutive: no interval
        assert_eq!(intervals.median_fps(0), None);
        intervals.push(&frameset(6, &[120_000_000]));
        assert_eq!(intervals.median_fps(0), Some(50.0));
        intervals.push(&frameset(7, &[140_000_000, 140_000_000])); // two cameras now
        assert_eq!(intervals.median_fps(0), None);
    }
}

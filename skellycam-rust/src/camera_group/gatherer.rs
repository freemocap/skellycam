//! Gatherer thread — collects one frame from each camera per cycle, hits the
//! barrier to release all cameras simultaneously, then assembles and sends a
//! `MultiFramePayload` downstream while cameras spin for their next frame.
//!
//! Also computes and prints per-cycle and aggregate timing statistics on exit.
//! The statistics block honors the two-loop structure of the pipeline:
//! per-camera lifecycle metrics (one row per camera plus an across-camera
//! summary) and a separate gatherer-loop section for the gatherer's own
//! per-iteration timings.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::thread::{self, JoinHandle};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use crate::camera::{FramePacket, GathererTimestamps, MultiFramePayload};
use crate::camera_group::losses::{CameraLosses, CONTINUES_WITHOUT_LOST_CAMERAS};
use crate::camera_group::sync_utils::BreakableBarrier;
use crate::timestamps::performance::{anchor_wall_clock_time, performance_counter_nanoseconds};

use super::camera_group::{GathererState, GathererStateMachine};

/// Number of leading multiframes excluded from statistics. Cameras open their
/// capture streams at staggered wall-clock times — the first few multiframes
/// are dominated by initialization order and are not representative of
/// steady-state behavior. Three is the minimum that gets us past the
/// off-by-one in `pre_barrier`/`post_barrier` attribution (see note in
/// per-camera per-frame stats below).
const STATS_WARMUP_MULTIFRAMES: i64 = 3;

/// Number of trailing multiframes excluded from statistics. Cameras may be in
/// the middle of being torn down during the final multiframe(s) and their
/// timings can be distorted by shutdown.
const STATS_COOLDOWN_MULTIFRAMES: usize = 1;

/// Maximum number of multiframes retained in the gatherer's lifecycle-stats
/// ring buffer. 300 multiframes ≈ 10 seconds at 30 fps — enough for a
/// representative sample without unbounded memory growth.
const STATS_RING_BUFFER_LIMIT: usize = 300;

/// Per-multiframe TRACE logs fire only every N steps to keep output readable.
/// 30 multiframes ≈ 1 second at 30 fps.
const PER_FRAME_LOG_MODULO: i64 = 30;

/// Truncate a single stats Vec if it exceeds the ring-buffer limit.
/// Drops from the front so the most recent samples are retained.
fn truncate_ring<T>(v: &mut Vec<T>) {
    if v.len() > STATS_RING_BUFFER_LIMIT {
        let excess = v.len() - STATS_RING_BUFFER_LIMIT;
        v.drain(0..excess);
    }
}

/// Truncate a slice of per-camera stats Vecs.
fn truncate_ring_buffer<T>(vecs: &mut [Vec<T>]) {
    for v in vecs.iter_mut() {
        truncate_ring(v);
    }
}

// ── Statistics primitives ────────────────────────────────────────────────────

struct Stats {
    median: f64,
    mean: f64,
    std: f64,
    cv_pct: f64,
    min: f64,
    max: f64,
    n: usize,
}

fn compute_stats(values: &[f64]) -> Option<Stats> {
    if values.is_empty() {
        return None;
    }
    let n = values.len();
    let mut sorted: Vec<f64> = values.to_vec();
    sorted.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));

    let mean = values.iter().sum::<f64>() / n as f64;
    let median = sorted[n / 2];
    let min = sorted[0];
    let max = sorted[n - 1];
    let variance = values.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / n as f64;
    let std = variance.sqrt();
    let cv_pct = if mean.abs() > f64::EPSILON {
        (std / mean) * 100.0
    } else {
        0.0
    };

    Some(Stats {
        median,
        mean,
        std,
        cv_pct,
        min,
        max,
        n,
    })
}

/// Multiframe throughput in frames per second: frames over elapsed time.
///
/// Computed as `n / Σ interval` (the reciprocal of the mean interval), never
/// as a mean or median of per-interval rates `1 / interval`. Frames can reach
/// the host in bursts — at 200 fps, intervals were ~0.1 ms within a burst and
/// ~16 ms between bursts — and per-interval rates then report thousands of
/// fps for a ~190 fps stream. Non-positive intervals are ignored; returns
/// `None` when no positive interval remains.
pub(crate) fn multiframe_throughput_fps(intervals_ns: &[f64]) -> Option<f64> {
    let (count, elapsed_ns) = intervals_ns
        .iter()
        .filter(|interval| **interval > 0.0)
        .fold((0_usize, 0.0_f64), |(count, sum), interval| (count + 1, sum + interval));
    (count > 0).then(|| count as f64 * 1_000_000_000.0 / elapsed_ns)
}

/// Choose a divisor and unit for an entire column of values (ns / µs / ms).
///
/// Uses the **maximum** value in the column, not the median. This ensures
/// that any value over 1000 µs in a column forces the whole column into ms,
/// preventing cases like `31446 µs` alongside `278 µs` in the same table.
fn auto_scale(values_ns: &[f64]) -> (f64, &'static str) {
    let max = values_ns.iter().cloned().fold(0.0_f64, f64::max);
    if max >= 1_000_000.0 {
        (1_000_000.0, "ms")
    } else if max >= 1_000.0 {
        (1_000.0, "µs")
    } else {
        (1.0, "ns")
    }
}

/// Format a single numeric value with its unit.
///
/// Always shows at least 2 decimal places for non-zero values so that
/// all cells in a column have consistent precision:
///   >= 10 000  → 1 decimal  (very large numbers; rare after max-based scaling)
///   >=     1   → 2 decimals
///   <      1   → 3 decimals (sub-unit precision, e.g. 0.048 ms)
///   exactly 0  → "0 {unit}"
fn fmt_val(value: f64, unit: &str) -> String {
    if value == 0.0 {
        format!("0 {unit}")
    } else if value.abs() >= 10_000.0 {
        format!("{value:.1} {unit}")
    } else if value.abs() >= 1.0 {
        format!("{value:.2} {unit}")
    } else {
        format!("{value:.3} {unit}")
    }
}

fn fmt_pct(value: f64) -> String {
    if value.abs() >= 100.0 {
        format!("{value:.0}%")
    } else if value.abs() >= 10.0 {
        format!("{value:.1}%")
    } else {
        format!("{value:.2}%")
    }
}

/// Drop the last `cooldown` samples from a Vec, in place. Returns the number
/// dropped (clamped so we never drop more than the Vec contains).
fn trim_cooldown(values: &mut Vec<f64>, cooldown: usize) -> usize {
    let dropped = cooldown.min(values.len());
    values.truncate(values.len() - dropped);
    dropped
}

fn format_wall_clock(t: SystemTime) -> String {
    // Format as RFC3339-ish with millisecond precision. `chrono` is not a
    // dependency here, so we hand-format from UNIX-epoch components.
    let duration = match t.duration_since(UNIX_EPOCH) {
        Ok(d) => d,
        Err(_) => return "<before epoch>".to_string(),
    };
    let secs = duration.as_secs() as i64;
    let millis = duration.subsec_millis();

    // Convert to UTC calendar components (no leap-second support; fine for stats headers).
    let days = secs.div_euclid(86_400);
    let time_of_day = secs.rem_euclid(86_400);
    let hour = (time_of_day / 3600) as u32;
    let minute = ((time_of_day % 3600) / 60) as u32;
    let second = (time_of_day % 60) as u32;

    // Civil-from-days algorithm by Howard Hinnant (public domain).
    let z = days + 719_468;
    let era = if z >= 0 { z } else { z - 146_096 } / 146_097;
    let doe = (z - era * 146_097) as i64;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146_096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let year = if m <= 2 { y + 1 } else { y };
    format!(
        "{year:04}-{m:02}-{d:02}T{hour:02}:{minute:02}:{second:02}.{millis:03}Z"
    )
}

// ── Gatherer spawn ───────────────────────────────────────────────────────────

/// How often a wait for a camera's frame checks whether that camera is still part of the group.
const LOSS_CHECK_INTERVAL: Duration = Duration::from_millis(50);

/// Clears the flag however the thread ends, including by a panic.
struct ClearOnExit(Arc<AtomicBool>);

impl Drop for ClearOnExit {
    fn drop(&mut self) {
        self.0.store(false, Ordering::SeqCst);
    }
}

fn received(mut packet: FramePacket) -> FramePacket {
    packet.timestamps.gatherer_received_ns = performance_counter_nanoseconds();
    packet
}

/// Spawn the gatherer thread.
pub fn spawn_gatherer(
    frame_receivers: Vec<(String, Receiver<FramePacket>)>,
    multi_frame_sender: Sender<MultiFramePayload>,
    update_receiver: Receiver<super::types::GathererUpdate>,
    barrier: Arc<BreakableBarrier>,
    paused: Arc<AtomicBool>,
    alive: Arc<AtomicBool>,
    performance_snapshot: Arc<std::sync::Mutex<Option<String>>>,
    losses: Arc<CameraLosses>,
) -> JoinHandle<()> {
    alive.store(true, Ordering::SeqCst);
    thread::Builder::new()
        .name("gatherer".into())
        .spawn(move || {
        let _alive = ClearOnExit(alive);
        let mut step: i64 = 0;
        let mut frame_receivers = frame_receivers;
        let mut skip_sync_remaining: u32 = 0;
        let mut camera_count = frame_receivers.len();

        // ── Per-camera stats buckets (outer index = camera position 0..N) ──
        // Note: there is NO per-camera barrier-wait metric. The camera stamps
        // its barrier timestamps after sending its packet downstream, so any
        // per-camera barrier-wait carried in the packet would belong to the
        // PREVIOUS iteration — an off-by-one bug that mixed iterations in
        // single-packet computations. See `camera/types.rs` for the full note.
        // The gatherer's OWN barrier wait is still measured (single-iteration
        // scope) below.
        let mut per_camera_wait_for_frame: Vec<Vec<f64>> = vec![Vec::new(); camera_count];
        let mut per_camera_jpeg_extract: Vec<Vec<f64>> = vec![Vec::new(); camera_count];
        let mut per_camera_channel_send_wait: Vec<Vec<f64>> = vec![Vec::new(); camera_count];
        let mut per_camera_cycle_total: Vec<Vec<f64>> = vec![Vec::new(); camera_count];
        let mut camera_labels: Vec<String> = vec!["?".to_string(); camera_count];
        // Real camera_index per gatherer-position, used to sort rows in the
        // printed tables. -1 means we haven't seen a frame from this position
        // yet (first frame's identity will populate it).
        let mut camera_indices: Vec<i32> = vec![-1; camera_count];

        // ── Multiframe-level stats (one sample per multiframe) ──
        let mut frame_arrival_spread_values: Vec<f64> = Vec::new();
        let mut thread_wakeup_spread_values: Vec<f64> = Vec::new();
        let mut multiframe_interval_ns: Vec<f64> = Vec::new();

        // ── Gatherer-loop stats (one sample per multiframe) ──
        let mut gatherer_frames_collection: Vec<f64> = Vec::new();
        let mut gatherer_barrier_wait_values: Vec<f64> = Vec::new();
        let mut gatherer_payload_assembly: Vec<f64> = Vec::new();
        let mut gatherer_downstream_send: Vec<f64> = Vec::new();

        // ── Cross-iteration carryover for cycle_total and FPS ──
        let mut prev_loop_starts: Vec<Option<i64>> = vec![None; camera_count];
        let mut prev_first_frame_avail_ns: Option<i64> = None;

        let mut gatherer_sm = GathererStateMachine::new();

        macro_rules! forget_camera {
            ($pos:expr) => {{
                let pos = $pos;
                frame_receivers.remove(pos);
                per_camera_wait_for_frame.remove(pos);
                per_camera_jpeg_extract.remove(pos);
                per_camera_channel_send_wait.remove(pos);
                per_camera_cycle_total.remove(pos);
                camera_labels.remove(pos);
                camera_indices.remove(pos);
                prev_loop_starts.remove(pos);
                camera_count = frame_receivers.len();
            }};
        }

        loop {
            // ── Drain any pending gatherer updates (add/remove cameras) ──
            while let Ok(update) = update_receiver.try_recv() {
                match update {
                    super::types::GathererUpdate::AddCamera {
                        camera_id,
                        frame_receiver,
                    } => {
                        tracing::info!(
                            "[gatherer] added camera '{}' at step {}",
                            camera_id, step
                        );
                        frame_receivers.push((camera_id, frame_receiver));
                        camera_count = frame_receivers.len();
                        skip_sync_remaining = 3; // skip a few cycles for lockstep catch-up
                        per_camera_wait_for_frame.push(Vec::new());
                        per_camera_jpeg_extract.push(Vec::new());
                        per_camera_channel_send_wait.push(Vec::new());
                        per_camera_cycle_total.push(Vec::new());
                        camera_labels.push("?".to_string());
                        camera_indices.push(-1);
                        prev_loop_starts.push(None);
                    }
                    super::types::GathererUpdate::RemoveCamera { camera_id } => {
                        tracing::debug!(
                            "[gatherer] removing camera '{}' at step {}",
                            camera_id, step
                        );
                        if let Some(pos) = frame_receivers.iter().position(|(id, _)| *id == camera_id) {
                            forget_camera!(pos);
                        }
                    }
                }
            }

            if camera_count == 0 {
                tracing::info!("[gatherer] no cameras left, exiting");
                break;
            }

            // ── CollectingFrames: one frame from each camera; a camera that is lost meanwhile leaves the group ──
            let mut collected: Vec<Option<FramePacket>> = vec![None; camera_count];
            let mut held_up = false;
            let mut shutting_down = false;
            loop {
                let requested = losses.take_drop_requests();
                let mut gone: Vec<usize> = frame_receivers.iter()
                    .enumerate()
                    .filter(|(_, (camera_id, _))| requested.contains(camera_id))
                    .map(|(pos, _)| pos)
                    .collect();
                if gone.is_empty() {
                    let Some(next) = collected.iter().position(Option::is_none) else { break };
                    match frame_receivers[next].1.recv_timeout(LOSS_CHECK_INTERVAL) {
                        Ok(packet) => {
                            collected[next] = Some(received(packet));
                            continue;
                        }
                        Err(RecvTimeoutError::Disconnected) => gone.push(next),
                        Err(RecvTimeoutError::Timeout) => {
                            for (slot, (_, receiver)) in collected.iter_mut().zip(&frame_receivers) {
                                if slot.is_none() {
                                    *slot = receiver.try_recv().ok().map(received);
                                }
                            }
                            held_up = true;
                            losses.set_awaited(collected.iter()
                                .zip(&frame_receivers)
                                .filter(|(slot, _)| slot.is_none())
                                .map(|(_, (camera_id, _))| camera_id.clone())
                                .collect());
                        }
                    }
                }
                if barrier.is_broken() {
                    shutting_down = true;
                    break;
                }
                let lost = |pos: &usize| !barrier.is_expelled(&frame_receivers[*pos].0);
                if !CONTINUES_WITHOUT_LOST_CAMERAS && gone.iter().any(lost) {
                    tracing::info!("[gatherer] a camera disconnected at step {step}, shutting down");
                    barrier.break_barrier();
                    shutting_down = true;
                    break;
                }
                for pos in gone.into_iter().rev() {
                    let camera_id = frame_receivers[pos].0.clone();
                    tracing::warn!(
                        "[gatherer] camera '{camera_id}' was lost at step {step}; {} remain", camera_count - 1
                    );
                    barrier.expel(&camera_id);
                    losses.record_lost(&camera_id);
                    collected.remove(pos);
                    forget_camera!(pos);
                }
            }
            if held_up {
                losses.set_awaited(Vec::new());
            }
            if shutting_down {
                tracing::info!("[gatherer] shutting down at step {step}");
                break;
            }
            if camera_count == 0 {
                tracing::warn!("[gatherer] every camera was lost, exiting");
                break;
            }
            let frames: Vec<FramePacket> = collected.into_iter().flatten().collect();

            // ── Validate: ALL cameras must be on the same frame number ──
            if camera_count > 1 && skip_sync_remaining == 0 {
                let first_fn = frames[0].frame_number;
                for (i, frame) in frames.iter().enumerate().skip(1) {
                    if frame.frame_number != first_fn {
                        panic!(
                            "CAMERA SYNC LOST at step {step}: camera[0] frame#={first_fn}, \
                             camera[{i}] frame#={} — cameras are out of sync!",
                            frame.frame_number
                        );
                    }
                }
            }
            if skip_sync_remaining > 0 {
                skip_sync_remaining -= 1;
            }

            // ── Snapshot camera labels + indices (cheap; only runs while "?") ──
            for (i, frame) in frames.iter().enumerate() {
                if camera_labels[i] == "?" {
                    camera_labels[i] = frame.identity.label();
                    camera_indices[i] = frame.identity.camera_index;
                }
            }

            // ── AllFramesReceived ──
            if let Err(e) = gatherer_sm.transition_to(GathererState::AllFramesReceived) {
                tracing::error!("[gatherer] invalid state transition: {e}");
            }

            // ── WaitingAtBarrier → hit the barrier — release all cameras ──
            if let Err(e) = gatherer_sm.transition_to(GathererState::WaitingAtBarrier) {
                tracing::error!("[gatherer] invalid state transition: {e}");
            }
            if !barrier.wait() {
                tracing::warn!("[gatherer] barrier broken, shutting down");
                break;
            }

            // ── AssemblingPayload ──
            if let Err(e) = gatherer_sm.transition_to(GathererState::AssemblingPayload) {
                tracing::error!("[gatherer] invalid state transition: {e}");
            }

            // ── Assemble payload ──
            let mut payload = MultiFramePayload {
                frames,
                frame_number: step,
                gatherer_timestamps: GathererTimestamps {
                    all_frames_received_ns: gatherer_sm.timestamps.all_frames_received_ns,
                    ..gatherer_sm.timestamps
                },
            };

            // ── AssemblingPayload → SendingDownstream ──
            if let Err(e) = gatherer_sm.transition_to(GathererState::SendingDownstream) {
                tracing::error!("[gatherer] invalid state transition: {e}");
            }
            payload.gatherer_timestamps.payload_assembled_ns = gatherer_sm.timestamps.payload_assembled_ns;
            payload.gatherer_timestamps.pre_send_downstream_ns = gatherer_sm.timestamps.pre_send_downstream_ns;

            // ── Push statistics for this multiframe (warmup-gated) ──
            let push_stats = step >= STATS_WARMUP_MULTIFRAMES;

            if push_stats {
                // Per-camera per-frame
                for (i, frame) in payload.frames.iter().enumerate() {
                    let ts = &frame.timestamps;
                    if ts.loop_start_ns > 0
                        && ts.frame_available_ns >= ts.loop_start_ns
                    {
                        per_camera_wait_for_frame[i]
                            .push((ts.frame_available_ns - ts.loop_start_ns) as f64);
                    }
                    if ts.frame_available_ns > 0
                        && ts.post_jpeg_extract_ns >= ts.frame_available_ns
                    {
                        per_camera_jpeg_extract[i].push(
                            (ts.post_jpeg_extract_ns - ts.frame_available_ns) as f64,
                        );
                    }
                    if ts.pre_send_ns > 0
                        && ts.gatherer_received_ns >= ts.pre_send_ns
                    {
                        per_camera_channel_send_wait[i].push(
                            (ts.gatherer_received_ns - ts.pre_send_ns) as f64,
                        );
                    }
                    if let Some(prev) = prev_loop_starts[i] {
                        if ts.loop_start_ns > prev {
                            per_camera_cycle_total[i]
                                .push((ts.loop_start_ns - prev) as f64);
                        }
                    }
                }

                // Multiframe-level
                frame_arrival_spread_values.push(payload.frame_arrival_spread_ns() as f64);
                thread_wakeup_spread_values.push(payload.thread_wakeup_spread_ns() as f64);
                if let Some(prev_ts) = prev_first_frame_avail_ns {
                    let first = payload
                        .frames
                        .first()
                        .map(|f| f.timestamps.frame_available_ns)
                        .unwrap_or(0);
                    if first > prev_ts {
                        multiframe_interval_ns.push((first - prev_ts) as f64);
                    }
                }

                // Gatherer-loop
                let collecting_start = gatherer_sm.timestamps.collecting_start_ns;
                let all_recv = gatherer_sm.timestamps.all_frames_received_ns;
                let gather_post_bar = gatherer_sm.timestamps.post_barrier_ns;
                let payload_assembled = gatherer_sm.timestamps.payload_assembled_ns;
                if collecting_start > 0 && all_recv >= collecting_start {
                    gatherer_frames_collection.push((all_recv - collecting_start) as f64);
                }
                if all_recv > 0 && gather_post_bar >= all_recv {
                    gatherer_barrier_wait_values.push((gather_post_bar - all_recv) as f64);
                }
                if gather_post_bar > 0 && payload_assembled >= gather_post_bar {
                    gatherer_payload_assembly
                        .push((payload_assembled - gather_post_bar) as f64);
                }
            }

            // ── Ring-buffer cap: prevent unbounded memory growth ──
            if push_stats {
                truncate_ring_buffer(&mut per_camera_wait_for_frame);
                truncate_ring_buffer(&mut per_camera_jpeg_extract);
                truncate_ring_buffer(&mut per_camera_channel_send_wait);
                truncate_ring_buffer(&mut per_camera_cycle_total);
                truncate_ring(&mut frame_arrival_spread_values);
                truncate_ring(&mut thread_wakeup_spread_values);
                truncate_ring(&mut multiframe_interval_ns);
                truncate_ring(&mut gatherer_frames_collection);
                truncate_ring(&mut gatherer_barrier_wait_values);
                truncate_ring(&mut gatherer_payload_assembly);
                truncate_ring(&mut gatherer_downstream_send);

                // Update performance snapshot every ~3s (every 100 multiframes)
                if step % 100 == 0 {
                    if let Ok(mut slot) = performance_snapshot.lock() {
                        *slot = Some(build_snapshot_json(
                            &per_camera_wait_for_frame,
                            &per_camera_jpeg_extract,
                            &per_camera_channel_send_wait,
                            &per_camera_cycle_total,
                            &frame_arrival_spread_values,
                            &multiframe_interval_ns,
                            &camera_labels,
                        ));
                    }
                }
            }

            // ── Update cross-iteration carryover (always, regardless of warmup) ──
            for (i, frame) in payload.frames.iter().enumerate() {
                prev_loop_starts[i] = Some(frame.timestamps.loop_start_ns);
            }
            prev_first_frame_avail_ns = payload
                .frames
                .first()
                .map(|f| f.timestamps.frame_available_ns);

            step += 1;

            // ── Compact per-multiframe TRACE (every N steps only) ──
            if step % PER_FRAME_LOG_MODULO == 0 {
                let frame_info: Vec<String> = payload.frames.iter().map(|f| {
                    format!("#{}:{}KB", f.frame_number, f.data.len() as f64 / 1024.0)
                }).collect();
                tracing::trace!(
                    "[GATHER mf#{step}] {} cams | {}",
                    payload.frames.len(),
                    frame_info.join(" "),
                );
            }

            // ── Send downstream — capture post-send time for downstream_send stat ──
            let pre_send_downstream = gatherer_sm.timestamps.pre_send_downstream_ns;
            if multi_frame_sender.send(payload).is_err() {
                tracing::warn!("[gatherer] downstream disconnected, shutting down");
                barrier.break_barrier();
                break;
            }
            if push_stats {
                let post_send_downstream_ns = performance_counter_nanoseconds();
                if pre_send_downstream > 0
                    && post_send_downstream_ns >= pre_send_downstream
                {
                    gatherer_downstream_send
                        .push((post_send_downstream_ns - pre_send_downstream) as f64);
                }
            }

            // ── SendingDownstream → CollectingFrames ──
            if let Err(e) = gatherer_sm.transition_to(GathererState::CollectingFrames) {
                tracing::error!("[gatherer] invalid state transition: {e}");
            }

            // ── Paused spin ────────────────────────────────────────────
            // Placed AFTER the full cycle (recv → barrier → assemble → send
            // downstream) so the gatherer has completed its work for this
            // iteration before spinning. Drains AddCamera/RemoveCamera updates
            // while paused so camera set changes are applied promptly.
            while paused.load(Ordering::SeqCst) {
                while let Ok(update) = update_receiver.try_recv() {
                    match update {
                        super::types::GathererUpdate::AddCamera {
                            camera_id,
                            frame_receiver,
                        } => {
                            tracing::info!(
                                "[gatherer] added camera '{}' at step {} (while paused)",
                                camera_id, step
                            );
                            frame_receivers.push((camera_id, frame_receiver));
                            camera_count = frame_receivers.len();
                            skip_sync_remaining = 3;
                            per_camera_wait_for_frame.push(Vec::new());
                            per_camera_jpeg_extract.push(Vec::new());
                            per_camera_channel_send_wait.push(Vec::new());
                            per_camera_cycle_total.push(Vec::new());
                            camera_labels.push("?".to_string());
                            camera_indices.push(-1);
                            prev_loop_starts.push(None);
                        }
                        super::types::GathererUpdate::RemoveCamera { camera_id } => {
                            tracing::debug!(
                                "[gatherer] removing camera '{}' (while paused)",
                                camera_id
                            );
                            if let Some(pos) = frame_receivers.iter().position(|(id, _)| *id == camera_id) {
                                forget_camera!(pos);
                            }
                        }
                    }
                }
                if camera_count == 0 {
                    tracing::info!("[gatherer] no cameras left (while paused), exiting");
                    break;
                }
                std::thread::sleep(std::time::Duration::from_millis(1));
            }
            if camera_count == 0 {
                break;
            }
            // ── End paused spin ────────────────────────────────────────
        }

        // ── Apply cooldown trim (drop last N samples from every Vec) ──
        for vec in per_camera_wait_for_frame.iter_mut() {
            trim_cooldown(vec, STATS_COOLDOWN_MULTIFRAMES);
        }
        for vec in per_camera_jpeg_extract.iter_mut() {
            trim_cooldown(vec, STATS_COOLDOWN_MULTIFRAMES);
        }
        for vec in per_camera_channel_send_wait.iter_mut() {
            trim_cooldown(vec, STATS_COOLDOWN_MULTIFRAMES);
        }
        for vec in per_camera_cycle_total.iter_mut() {
            trim_cooldown(vec, STATS_COOLDOWN_MULTIFRAMES);
        }
        trim_cooldown(&mut frame_arrival_spread_values, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut thread_wakeup_spread_values, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut multiframe_interval_ns, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut gatherer_frames_collection, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut gatherer_barrier_wait_values, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut gatherer_payload_assembly, STATS_COOLDOWN_MULTIFRAMES);
        trim_cooldown(&mut gatherer_downstream_send, STATS_COOLDOWN_MULTIFRAMES);

        // ── Print statistics on exit ──
        print_statistics(
            step,
            camera_count,
            &camera_labels,
            &camera_indices,
            &per_camera_wait_for_frame,
            &per_camera_jpeg_extract,
            &per_camera_channel_send_wait,
            &per_camera_cycle_total,
            &frame_arrival_spread_values,
            &thread_wakeup_spread_values,
            &multiframe_interval_ns,
            &gatherer_frames_collection,
            &gatherer_barrier_wait_values,
            &gatherer_payload_assembly,
            &gatherer_downstream_send,
        );

        tracing::info!("[gatherer] exited after {step} steps");
    })
    .expect("Failed to spawn gatherer thread")
}

// ── Statistics printing ──────────────────────────────────────────────────────

// ── Table-printing primitives ────────────────────────────────────────────────

/// A simple table schema: one left-aligned name column plus one or more
/// right-aligned data cells. Used to print compact tables of statistics where
/// every row shares the same column layout.
struct TableSchema {
    name_w: usize,
    cell_widths: Vec<usize>,
}

impl TableSchema {
    fn print_header(&self, out: &mut String, name_label: &str, headers: &[&str]) {
        out.push_str("  ");
        out.push_str(&format!("{name_label:<w$}", w = self.name_w));
        for (h, w) in headers.iter().zip(&self.cell_widths) {
            out.push_str(" │ ");
            out.push_str(&format!("{h:>cw$}", cw = *w));
        }
        out.push('\n');
    }

    fn print_separator(&self, out: &mut String) {
        out.push_str("  ");
        out.push_str(&"─".repeat(self.name_w));
        for w in &self.cell_widths {
            out.push_str("─┼─");
            out.push_str(&"─".repeat(*w));
        }
        out.push('\n');
    }

    fn print_row(&self, out: &mut String, name: &str, cells: &[String]) {
        out.push_str("  ");
        out.push_str(&format!("{name:<w$}", w = self.name_w));
        for (cell, w) in cells.iter().zip(&self.cell_widths) {
            out.push_str(" │ ");
            out.push_str(&format!("{cell:>cw$}", cw = *w));
        }
        out.push('\n');
    }
}

/// Format a row of stats cells for the "summary table" schema (median, mean,
/// std, CV%, min, max, n). Returns the Vec of formatted strings ready to be
/// passed to `TableSchema::print_row`.
fn summary_cells(stats: &Stats, div: f64, unit: &str) -> Vec<String> {
    vec![
        fmt_val(stats.median / div, unit),
        fmt_val(stats.mean / div, unit),
        fmt_val(stats.std / div, unit),
        fmt_pct(stats.cv_pct),
        fmt_val(stats.min / div, unit),
        fmt_val(stats.max / div, unit),
        stats.n.to_string(),
    ]
}

/// Format a row of stats cells for the "per-camera table" schema (median,
/// mean, std, CV%, % of cycle, n).
fn per_camera_cells(
    stats: &Stats,
    div: f64,
    unit: &str,
    pct_of_cycle: Option<f64>,
) -> Vec<String> {
    vec![
        fmt_val(stats.median / div, unit),
        fmt_val(stats.mean / div, unit),
        fmt_val(stats.std / div, unit),
        fmt_pct(stats.cv_pct),
        pct_of_cycle.map(fmt_pct).unwrap_or_else(|| "—".to_string()),
        stats.n.to_string(),
    ]
}

/// Print one per-metric per-camera table block (header → data rows →
/// Mean/Median camera summary rows → across-cameras spread line). Rows are
/// printed in the order given by `sort_order` (sorted by `camera_index`).
///
/// Summary rows:
///   "Mean camera"   — for each column, the MEAN of the N per-camera values.
///   "Median camera" — for each column, the MEDIAN of the N per-camera values.
///
/// Does NOT print the metric's prose description — see
/// `FRAMERATE_METRIC_DEFINITIONS.md` at the crate root for that.
fn print_per_camera_table(
    out: &mut String,
    metric_name: &str,
    formula: &str,
    schema: &TableSchema,
    per_camera_values: &[Vec<f64>],
    per_camera_cycle_total: &[Vec<f64>],
    camera_labels: &[String],
    sort_order: &[usize],
) {
    out.push_str(&format!("  {metric_name}  {formula}\n"));
    let all_values: Vec<f64> = per_camera_values
        .iter()
        .flat_map(|v| v.iter().copied())
        .collect();
    if all_values.is_empty() {
        out.push_str("    (insufficient samples)\n\n");
        return;
    }
    let (div, unit) = auto_scale(&all_values);

    schema.print_header(
        out,
        "Camera",
        &["Median", "Mean", "Std", "CV%", "% cycle", "n"],
    );
    schema.print_separator(out);

    // Accumulators for cross-camera summary rows.
    let mut acc_medians: Vec<f64> = Vec::new();
    let mut acc_means: Vec<f64> = Vec::new();
    let mut acc_stds: Vec<f64> = Vec::new();
    let mut acc_cv_pcts: Vec<f64> = Vec::new();
    let mut acc_pct_of_cycles: Vec<f64> = Vec::new();

    for &i in sort_order {
        let values = match per_camera_values.get(i) {
            Some(v) => v,
            None => continue,
        };
        let label = camera_labels.get(i).cloned().unwrap_or_default();
        let stats = match compute_stats(values) {
            Some(s) => s,
            None => {
                schema.print_row(out, &label, &["(no samples)".to_string()]);
                continue;
            }
        };
        let pct_of_cycle = per_camera_cycle_total
            .get(i)
            .and_then(|c| compute_stats(c))
            .map(|cs| {
                if cs.median > 0.0 {
                    (stats.median / cs.median) * 100.0
                } else {
                    0.0
                }
            });

        acc_medians.push(stats.median);
        acc_means.push(stats.mean);
        acc_stds.push(stats.std);
        acc_cv_pcts.push(stats.cv_pct);
        if let Some(pct) = pct_of_cycle {
            acc_pct_of_cycles.push(pct);
        }

        schema.print_row(out, &label, &per_camera_cells(&stats, div, unit, pct_of_cycle));
    }

    if acc_medians.len() >= 2 {
        // Compute cross-camera stats for each column.
        let s_med = compute_stats(&acc_medians);
        let s_mean = compute_stats(&acc_means);
        let s_std = compute_stats(&acc_stds);
        let s_cv = compute_stats(&acc_cv_pcts);
        let s_pct = if acc_pct_of_cycles.is_empty() {
            None
        } else {
            compute_stats(&acc_pct_of_cycles)
        };

        let pct_cell = |opt: &Option<Stats>, f: fn(&Stats) -> f64| -> String {
            opt.as_ref().map_or("—".to_string(), |s| fmt_pct(f(s)))
        };
        let val_cell = |opt: &Option<Stats>, f: fn(&Stats) -> f64| -> String {
            opt.as_ref()
                .map_or("—".to_string(), |s| fmt_val(f(s) / div, unit))
        };

        schema.print_separator(out);

        // Mean camera — each column is the mean of the N per-camera values.
        schema.print_row(
            out,
            "Mean camera",
            &[
                val_cell(&s_med, |s| s.mean),
                val_cell(&s_mean, |s| s.mean),
                val_cell(&s_std, |s| s.mean),
                pct_cell(&s_cv, |s| s.mean),
                pct_cell(&s_pct, |s| s.mean),
                "—".to_string(),
            ],
        );

        // Median camera — each column is the median of the N per-camera values.
        schema.print_row(
            out,
            "Median camera",
            &[
                val_cell(&s_med, |s| s.median),
                val_cell(&s_mean, |s| s.median),
                val_cell(&s_std, |s| s.median),
                pct_cell(&s_cv, |s| s.median),
                pct_cell(&s_pct, |s| s.median),
                "—".to_string(),
            ],
        );

        // Across-cameras spread line (max−min of per-camera medians).
        let spread = acc_medians.iter().cloned().fold(f64::MIN, f64::max)
            - acc_medians.iter().cloned().fold(f64::MAX, f64::min);
        let across_cv = s_med.as_ref().map_or(0.0, |s| s.cv_pct);
        schema.print_separator(out);
        out.push_str(&format!(
            "  Across cameras (of {n} per-camera medians):  spread {sp}  │  CV% {cv}\n",
            n = acc_medians.len(),
            sp = fmt_val(spread / div, unit),
            cv = fmt_pct(across_cv),
        ));
    }
    out.push('\n');
}


#[allow(clippy::too_many_arguments)]
fn print_statistics(
    step: i64,
    camera_count: usize,
    camera_labels: &[String],
    camera_indices: &[i32],
    per_camera_wait_for_frame: &[Vec<f64>],
    per_camera_jpeg_extract: &[Vec<f64>],
    per_camera_channel_send_wait: &[Vec<f64>],
    per_camera_cycle_total: &[Vec<f64>],
    frame_arrival_spread_values: &[f64],
    thread_wakeup_spread_values: &[f64],
    multiframe_interval_ns: &[f64],
    gatherer_frames_collection: &[f64],
    gatherer_barrier_wait_values: &[f64],
    gatherer_payload_assembly: &[f64],
    gatherer_downstream_send: &[f64],
) {
    let retained = multiframe_interval_ns.len();
    let total_observed = step as usize;
    let excluded_warmup = STATS_WARMUP_MULTIFRAMES.min(step) as usize;
    let excluded_cooldown = STATS_COOLDOWN_MULTIFRAMES.min(total_observed);
    let total_per_camera_samples: usize =
        per_camera_wait_for_frame.iter().map(|v| v.len()).sum();

    // Sort cameras by their real camera_index (not by the gatherer-internal
    // receive order, which is determined by HashMap iteration order). Cameras
    // we never saw a frame from (index == -1) sort to the end.
    let mut sort_order: Vec<usize> = (0..camera_count).collect();
    sort_order.sort_by_key(|&i| {
        let idx = camera_indices.get(i).copied().unwrap_or(i32::MAX);
        if idx < 0 { i32::MAX } else { idx }
    });

    // Shared schemas used by all tables in the block. Two flavors:
    //   - summary: one row per metric, columns = median/mean/std/CV%/min/max/n
    //   - per_camera: one row per camera, columns = median/mean/std/CV%/% cycle/n
    let summary_schema = TableSchema {
        name_w: 24,
        cell_widths: vec![10, 10, 10, 6, 10, 10, 4],
    };
    let summary_headers = ["Median", "Mean", "Std", "CV%", "Min", "Max", "n"];
    let max_label_len = camera_labels
        .iter()
        .map(|l| l.len())
        .max()
        .unwrap_or(0)
        .max(26);
    let per_camera_schema = TableSchema {
        name_w: max_label_len,
        cell_widths: vec![10, 10, 10, 6, 8, 4],
    };

    let mut out = String::new();

    // ── HEADER ──
    out.push('\n');
    out.push_str("═══════════════════════════════════════════════════════════════════════════════\n");
    out.push_str("  GATHERER STATISTICS\n");
    out.push_str(&format!(
        "  {camera_count} camera{cs}, {step} multiframe{ms} observed\n",
        cs = if camera_count == 1 { "" } else { "s" },
        ms = if step == 1 { "" } else { "s" },
    ));
    match anchor_wall_clock_time() {
        Some(t) => out.push_str(&format!(
            "  T=0 anchored at {} (system wall-clock)\n",
            format_wall_clock(t)
        )),
        None => out.push_str("  T=0 anchored at <unknown — init_logging() was never called>\n"),
    };
    out.push_str("  All timestamps below are nanoseconds since that anchor.\n");
    out.push_str(&format!(
        "  Samples retained: {} multiframes  (warmup excluded: {}; cooldown excluded: {})\n",
        retained, excluded_warmup, excluded_cooldown
    ));
    out.push_str("───────────────────────────────────────────────────────────────────────────────\n");
    out.push('\n');

    // ── 1. THROUGHPUT ──
    // Two rows: the rate (frames over elapsed time — a single value, see
    // `multiframe_throughput_fps`) and the period distribution, so jitter and
    // bursty delivery stay visible next to the duration-valued metrics.
    out.push_str("▸ THROUGHPUT ────────────────────────────────────────────────────────────────\n");
    out.push('\n');
    summary_schema.print_header(&mut out, "Metric", &summary_headers);
    summary_schema.print_separator(&mut out);
    let throughput = match multiframe_throughput_fps(multiframe_interval_ns) {
        Some(fps) => format!("{} (frames ÷ elapsed time)", fmt_val(fps, "fps")),
        None => "(insufficient samples)".to_string(),
    };
    summary_schema.print_row(&mut out, "Multiframe FPS", &[throughput]);
    if let Some(stats) = compute_stats(multiframe_interval_ns) {
        let (div, unit) = auto_scale(multiframe_interval_ns);
        summary_schema.print_row(&mut out, "Multiframe duration", &summary_cells(&stats, div, unit));
    } else {
        summary_schema.print_row(
            &mut out,
            "Multiframe duration",
            &["(insufficient samples)".to_string()],
        );
    }
    out.push('\n');

    // ── 2. INTRA-MULTIFRAME ALIGNMENT ──
    out.push_str("▸ INTRA-MULTIFRAME ALIGNMENT  (one sample per multiframe) ───────────────────\n");
    out.push('\n');
    summary_schema.print_header(&mut out, "Metric", &summary_headers);
    summary_schema.print_separator(&mut out);
    if let Some(stats) = compute_stats(frame_arrival_spread_values) {
        let (div, unit) = auto_scale(frame_arrival_spread_values);
        summary_schema.print_row(&mut out, "Frame arrival spread", &summary_cells(&stats, div, unit));
    }
    if let Some(stats) = compute_stats(thread_wakeup_spread_values) {
        let (div, unit) = auto_scale(thread_wakeup_spread_values);
        summary_schema.print_row(&mut out, "Thread wakeup spread", &summary_cells(&stats, div, unit));
    }
    out.push('\n');

    // ── 3. PER-CAMERA LIFECYCLE ──
    out.push_str(&format!(
        "▸ PER-CAMERA LIFECYCLE  (one sample per camera per multiframe; {} total) ────\n",
        total_per_camera_samples
    ));
    out.push_str("  One table per metric. Each table: per-camera rows (ordered by\n");
    out.push_str("  camera_index) + an across-cameras summary row computed over the\n");
    out.push_str("  per-camera medians.\n");
    out.push('\n');
    print_per_camera_table(
        &mut out,
        "WAIT FOR FRAME",
        "(frame_available_ns − loop_start_ns)",
        &per_camera_schema,
        per_camera_wait_for_frame,
        per_camera_cycle_total,
        camera_labels,
        &sort_order,
    );
    print_per_camera_table(
        &mut out,
        "JPEG EXTRACT",
        "(post_jpeg_extract_ns − frame_available_ns)",
        &per_camera_schema,
        per_camera_jpeg_extract,
        per_camera_cycle_total,
        camera_labels,
        &sort_order,
    );
    print_per_camera_table(
        &mut out,
        "CHANNEL SEND WAIT",
        "(gatherer_received_ns − pre_send_ns)",
        &per_camera_schema,
        per_camera_channel_send_wait,
        per_camera_cycle_total,
        camera_labels,
        &sort_order,
    );
    print_per_camera_table(
        &mut out,
        "CYCLE TOTAL",
        "(loop_start_{N+1} − loop_start_N, per camera)",
        &per_camera_schema,
        per_camera_cycle_total,
        per_camera_cycle_total,
        camera_labels,
        &sort_order,
    );

    // ── 4. GATHERER LOOP ──
    out.push_str(&format!(
        "▸ GATHERER LOOP  (one sample per multiframe; {} samples) ────────────────────\n",
        gatherer_frames_collection.len()
    ));
    out.push('\n');
    summary_schema.print_header(&mut out, "Metric", &summary_headers);
    summary_schema.print_separator(&mut out);
    let gatherer_rows: [(&str, &[f64]); 4] = [
        ("Frames collection time", gatherer_frames_collection),
        ("Gatherer barrier wait", gatherer_barrier_wait_values),
        ("Payload assembly", gatherer_payload_assembly),
        ("Downstream send", gatherer_downstream_send),
    ];
    for (name, values) in &gatherer_rows {
        if let Some(stats) = compute_stats(values) {
            let (div, unit) = auto_scale(values);
            summary_schema.print_row(&mut out, name, &summary_cells(&stats, div, unit));
        } else {
            summary_schema.print_row(&mut out, name, &["(insufficient samples)".to_string()]);
        }
    }
    out.push('\n');

    // ── 5. DEFINITIONS POINTER ──
    out.push_str("▸ DEFINITIONS & METHODOLOGY ─────────────────────────────────────────────────\n");
    out.push('\n');
    let definitions_path =
        concat!(env!("CARGO_MANIFEST_DIR"), "/FRAMERATE_METRIC_DEFINITIONS.md");
    out.push_str(&format!(
        "  See {definitions_path} for definitions of every metric\n"
    ));
    out.push_str("  above, the timestamp formulas behind them, and the methodology notes\n");
    out.push_str("  (warmup/cooldown rationale, CV%, % of cycle semantics, etc.).\n");
    out.push('\n');
    out.push_str("═══════════════════════════════════════════════════════════════════════════════\n");
    out.push('\n');

    tracing::info!("\n{}", out);
}

// ── Performance snapshot (lightweight JSON for PyO3 bridge polling) ─────

fn build_snapshot_json(
    per_camera_wait_for_frame: &[Vec<f64>],
    per_camera_jpeg_extract: &[Vec<f64>],
    per_camera_channel_send_wait: &[Vec<f64>],
    per_camera_cycle_total: &[Vec<f64>],
    frame_arrival_spread: &[f64],
    multiframe_interval_ns: &[f64],
    camera_labels: &[String],
) -> String {
    let spread_stats = compute_stats(frame_arrival_spread);

    let per_camera: Vec<serde_json::Value> = camera_labels
        .iter()
        .enumerate()
        .map(|(i, label)| {
            let wf = per_camera_wait_for_frame.get(i).map(|v| stat_to_json(compute_stats(v)));
            let je = per_camera_jpeg_extract.get(i).map(|v| stat_to_json(compute_stats(v)));
            let cs = per_camera_channel_send_wait.get(i).map(|v| stat_to_json(compute_stats(v)));
            let ct = per_camera_cycle_total.get(i).map(|v| stat_to_json(compute_stats(v)));
            serde_json::json!({
                "camera_label": label,
                "wait_for_frame_us": wf,
                "jpeg_extract_us": je,
                "channel_send_wait_us": cs,
                "cycle_total_ms": ct,
            })
        })
        .collect();

    let snapshot = serde_json::json!({
        // Frames per second over the retained window; null without samples.
        "multiframe_fps": multiframe_throughput_fps(multiframe_interval_ns),
        "multiframe_interval_us": stat_to_json(compute_stats(multiframe_interval_ns)),
        "frame_arrival_spread_us": stat_to_json(
            spread_stats.map(|mut s| {
                s.mean /= 1_000.0; s.median /= 1_000.0;
                s.std /= 1_000.0; s.min /= 1_000.0; s.max /= 1_000.0;
                s
            })
        ),
        "sample_count": multiframe_interval_ns.len(),
        "per_camera": per_camera,
    });

    snapshot.to_string()
}

fn stat_to_json(stats: Option<Stats>) -> serde_json::Value {
    match stats {
        Some(s) => serde_json::json!({
            "median_us": s.median / 1_000.0,
            "mean_us": s.mean / 1_000.0,
            "std_us": s.std / 1_000.0,
            "cv_pct": s.cv_pct,
            "min_us": s.min / 1_000.0,
            "max_us": s.max / 1_000.0,
            "n": s.n,
        }),
        None => serde_json::Value::Null,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::camera::{CameraIdentity, FrameData, FrameLifecycleTimestamps};
    use std::sync::mpsc;

    /// A camera thread without hardware: `frame_limit` frames, then it stops answering (keeping its channel
    /// open, as an unplugged camera does) or exits.
    fn fake_camera(
        camera_id: &str, barrier: &Arc<BreakableBarrier>, frame_limit: i64, exits: bool,
    ) -> (String, Receiver<FramePacket>) {
        let (sender, receiver) = mpsc::sync_channel(1);
        let (id, barrier) = (camera_id.to_string(), Arc::clone(barrier));
        let identity = Arc::new(CameraIdentity {
            camera_name: id.clone(), camera_index: 0, camera_id: id.clone(), device_path: String::new(), formats: Vec::new(),
        });
        thread::spawn(move || {
            for frame_number in 0..frame_limit {
                let packet = FramePacket {
                    data: FrameData::Mjpg(Arc::new(Vec::new())), width: 64, height: 48, rotation: -1,
                    timestamps: FrameLifecycleTimestamps::new(), identity: Arc::clone(&identity), frame_number,
                };
                if sender.send(packet).is_err() || !barrier.wait_as(&id) {
                    return;
                }
                thread::sleep(Duration::from_millis(1));
            }
            while !exits && !barrier.is_expelled(&id) && !barrier.is_broken() {
                thread::sleep(Duration::from_millis(1));
            }
        });
        (camera_id.to_string(), receiver)
    }

    struct Rig {
        barrier: Arc<BreakableBarrier>,
        losses: Arc<CameraLosses>,
        alive: Arc<AtomicBool>,
        payloads: Receiver<MultiFramePayload>,
        _updates: Sender<crate::camera_group::types::GathererUpdate>,
        gatherer: JoinHandle<()>,
    }

    fn gather(cameras: &[(&str, i64, bool)]) -> Rig {
        let barrier = Arc::new(BreakableBarrier::new(cameras.len() + 1));
        let receivers = cameras.iter().map(|(id, limit, exits)| fake_camera(id, &barrier, *limit, *exits)).collect();
        let (payload_sender, payloads) = mpsc::channel();
        let (updates, update_receiver) = mpsc::channel();
        let (losses, alive) = (Arc::new(CameraLosses::default()), Arc::new(AtomicBool::new(false)));
        let gatherer = spawn_gatherer(receivers, payload_sender, update_receiver, Arc::clone(&barrier),
                                      Arc::new(AtomicBool::new(false)), Arc::clone(&alive),
                                      Arc::new(std::sync::Mutex::new(None)), Arc::clone(&losses));
        Rig { barrier, losses, alive, payloads, _updates: updates, gatherer }
    }

    fn next_frames(rig: &Rig) -> (i64, Vec<String>) {
        let payload = rig.payloads.recv_timeout(Duration::from_secs(5)).expect("the group stopped");
        assert!(payload.frames.iter().all(|frame| frame.frame_number == payload.frame_number));
        (payload.frame_number, payload.frames.iter().map(|frame| frame.identity.camera_id.clone()).collect())
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_silent_camera_is_named_and_the_others_continue_without_a_gap_once_it_is_dropped() {
        let rig = gather(&[("a", 1000, false), ("b", 5, false), ("c", 1000, false)]);
        for expected in 0..5 {
            assert_eq!(next_frames(&rig), (expected, vec!["a".into(), "b".into(), "c".into()]));
        }
        let deadline = std::time::Instant::now() + Duration::from_secs(5);
        while rig.losses.awaited() != ["b"] {
            assert!(std::time::Instant::now() < deadline, "awaited: {:?}", rig.losses.awaited());
            thread::sleep(Duration::from_millis(1));
        }
        assert!(rig.losses.lost().is_empty(), "a camera is not dropped just for being slow");
        rig.losses.request_drop("b");
        for expected in 5..50 {
            assert_eq!(next_frames(&rig), (expected, vec!["a".into(), "c".into()]));
        }
        assert_eq!(rig.losses.lost(), ["b"]);
        assert!(rig.losses.awaited().is_empty() && rig.alive.load(Ordering::SeqCst));
        rig.barrier.break_barrier();
        rig.gatherer.join().unwrap();
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_camera_that_still_delivers_can_be_dropped_at_any_moment() {
        for delay_us in (0..3000).step_by(100) {
            let rig = gather(&[("a", 100_000, false), ("b", 100_000, false)]);
            next_frames(&rig);
            thread::sleep(Duration::from_micros(delay_us));
            rig.losses.request_drop("a");
            let mut expected = 1;
            let mut alone = 0;
            while alone < 5 {
                let (number, cameras) = next_frames(&rig);
                assert_eq!(number, expected);
                expected += 1;
                alone += i32::from(cameras == ["b"]);
            }
            rig.barrier.break_barrier();
            rig.gatherer.join().unwrap();
        }
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_camera_thread_that_ends_leaves_and_losing_all_ends_the_group() {
        let rig = gather(&[("a", 20, true), ("b", 5, true)]);
        for expected in 0..20 {
            assert_eq!(next_frames(&rig).0, expected);
        }
        rig.gatherer.join().unwrap();
        assert_eq!(rig.losses.lost(), ["b", "a"]);
        assert!(!rig.alive.load(Ordering::SeqCst));
    }

    #[cfg(not(target_os = "macos"))]
    #[test]
    fn losing_a_camera_ends_the_group() {
        let rig = gather(&[("a", 1000, false), ("b", 5, true)]);
        for expected in 0..5 {
            assert_eq!(next_frames(&rig).0, expected);
        }
        rig.gatherer.join().unwrap();
        assert!(rig.payloads.recv().is_err() && rig.barrier.is_broken() && !rig.alive.load(Ordering::SeqCst));
    }

    /// Inter-frame intervals of a bursty ~190 fps stream, modelled on the
    /// 2026-11-09 single-camera 200 fps run (interval median 0.106 ms, mean
    /// 5.24 ms): three frames reach the host 0.1 ms apart, and the next burst
    /// follows 15.6 ms later.
    fn clustered_intervals_ns(bursts: usize) -> Vec<f64> {
        [100_000.0, 100_000.0, 15_600_000.0].repeat(bursts)
    }

    /// Three frames per 15.8 ms burst cycle ≈ 189.87 fps.
    const CLUSTERED_STREAM_FPS: f64 = 3.0 * 1_000_000_000.0 / 15_800_000.0;

    #[test]
    fn throughput_is_frames_over_elapsed_time() {
        let fps = multiframe_throughput_fps(&clustered_intervals_ns(100)).unwrap();
        assert!((fps - CLUSTERED_STREAM_FPS).abs() < 1e-6, "{fps}");
        // Steady 30 fps and a dropped frame (one doubled interval).
        let steady = vec![33_333_333.3; 30];
        assert!((multiframe_throughput_fps(&steady).unwrap() - 30.0).abs() < 1e-6);
        let mut dropped = vec![33_333_333.3; 29];
        dropped.push(66_666_666.7);
        assert!((multiframe_throughput_fps(&dropped).unwrap() - 30.0 / 1.033_333_333).abs() < 1e-3);
        assert_eq!(multiframe_throughput_fps(&[]), None);
        assert_eq!(multiframe_throughput_fps(&[0.0, -5.0]), None);
    }

    #[test]
    fn snapshot_multiframe_fps_is_frames_over_elapsed_time() {
        let intervals = clustered_intervals_ns(100);
        let snapshot: serde_json::Value =
            serde_json::from_str(&build_snapshot_json(&[], &[], &[], &[], &[], &intervals, &[]))
                .unwrap();

        let fps = &snapshot["multiframe_fps"];
        let fps = fps
            .as_f64()
            .unwrap_or_else(|| panic!("multiframe_fps must be frames per second, got {fps}"));
        assert!((fps - CLUSTERED_STREAM_FPS).abs() < 1e-6, "multiframe_fps = {fps}");

        // The interval distribution keeps the burstiness visible, in µs.
        assert_eq!(snapshot["multiframe_interval_us"]["median_us"], 100.0);
        assert_eq!(snapshot["multiframe_interval_us"]["n"], 300);
    }
}

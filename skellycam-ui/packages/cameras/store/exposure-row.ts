// No imports but types: the node unit test loads this file directly.
import type { ControlStatus } from './control-row.ts';

/** A saved config with the old mode RECOMMEND loads as AUTO (camera-requests.md 1.8, G6 of ADR-JK79). */
export function normalizeExposureMode<T extends { exposure_mode?: string }>(config: T): T {
    return config.exposure_mode === 'RECOMMEND' ? { ...config, exposure_mode: 'AUTO' } : config;
}

interface HeldConfig {
    exposure_mode?: string;
    exposure: number;
    exposure_found_at_fps?: number | null;
    gain?: number | null;  // the held gain of the search (camera-requests.md 1.3d)
}

interface WarningItem {
    kind: string;
    text?: string;
    control?: string | null;
}

/** The status of one camera in the live state (CameraStatus.serialize() of the server, windows-capture.md 8.4). */
export interface ServerCameraStatus {
    state?: string | null;
    mode?: { fps_num: number; fps_den: number } | null;
    warnings?: WarningItem[];
    measured_fps?: number | null;
    exposure_search?: { state?: string; count?: number } | null;
    controls?: Record<string, ControlStatus> | null;  // windows-capture.md 8.4, 11.5.4
}

interface GroupState {
    configs: Record<string, HeldConfig & { framerate?: number }>;
    cameras?: Record<string, { status?: ServerCameraStatus }>;
}

/**
 * The exposure texts of a camera row (camera-requests.md 1.8): the chip (`E:-8`, `E:-8 auto`) and the i18n keys of
 * the row texts. The row never shows the measured numbers (H5, kept by ADR-6QFG).
 */
export function exposureRowText(
    config: HeldConfig,
    modeRate: number,
    state: string | undefined | null,
    warnings: WarningItem[],
    measuredFps: number | undefined | null,
    search?: { state?: string; count?: number } | null,  // `exposure_search` of the live status; undefined: in no group
): { chip: string | null; keys: string[] } {
    const kinds = warnings.map(item => item.kind);
    // Candidates by priority; the row shows only the first, so it never shows two similar messages (ADR-8Y9N).
    const candidates: string[] = [];
    let chip: string | null = null;
    const searchFailed = kinds.includes('exposure_search_failed') || search?.state === 'failed';
    if (kinds.includes('no_manual_exposure')) {
        candidates.push('noManualExposure');
    } else if (config.exposure_mode === 'AUTO' && config.exposure_found_at_fps == null) {
        // Q1056: the warning only after a search of the group started on the camera or failed; before, "E: auto"
        if (searchFailed || (search?.count ?? 0) >= 1) candidates.push('exposureAutoNoValue');
        else chip = 'E: auto';
    } else {
        chip = `E:${config.exposure}${config.exposure_mode === 'AUTO' ? ' auto' : ''}`;
    }
    const slow = state === 'too_slow';
    const noWorking = searchFailed && (!slow || !(measuredFps != null && measuredFps > modeRate));
    const order = [
        candidates.includes('noManualExposure') && 'noManualExposure',
        noWorking && 'noWorkingExposure',
        slow && (measuredFps != null && measuredFps > modeRate ? 'cameraDeliversMoreFrames' : 'cameraIsSlow'),
        state === 'adjusting' && 'settingExposure',
        candidates.includes('exposureAutoNoValue') && 'exposureAutoNoValue',
        kinds.includes('add_light') && 'addLight',
        kinds.includes('exposure_clamped') && config.exposure_mode === 'MANUAL' && 'exposureClamped',  // a plain line (1.8)
    ].filter((key): key is string => typeof key === 'string');
    return { chip, keys: order.slice(0, 1) };
}

/**
 * Copy `exposure`, `exposure_found_at_fps` and `gain` (when the server config has it, 1.3d) of each camera whose search is `done` into its desired config
 * (camera-requests.md 1.3b, 1.8) [B14]. Only a camera in AUTO on both sides: a desired MANUAL is an edit of the user.
 * Returns the same object when nothing changes.
 */
export function copyHeldValues<T extends HeldConfig>(
    desired: Record<string, T>,
    state: { camera_groups: Record<string, GroupState> },
): Record<string, T> {
    let result = desired;
    for (const group of Object.values(state.camera_groups)) {
        for (const [id, server] of Object.entries(group.configs)) {
            const wanted = result[id];
            const done = group.cameras?.[id]?.status?.exposure_search?.state === 'done';
            if (!wanted || !done || wanted.exposure_mode !== 'AUTO' || server.exposure_mode !== 'AUTO') continue;
            const foundAt = server.exposure_found_at_fps ?? null;
            const gain = 'gain' in server ? { gain: server.gain ?? null } : {};
            if (wanted.exposure === server.exposure && (wanted.exposure_found_at_fps ?? null) === foundAt
                && (!('gain' in gain) || (wanted.gain ?? null) === gain.gain)) continue;
            result = { ...result, [id]: { ...wanted, exposure: server.exposure, exposure_found_at_fps: foundAt, ...gain } };
        }
    }
    return result;
}

/** The live status of one camera, or undefined when no group has it. */
export function serverStatusOf(groups: GroupState[], id: string): ServerCameraStatus | undefined {
    return groups.find(group => id in group.configs)?.cameras?.[id]?.status;
}

/** True while a camera of a group is in one of `states`. */
export function anyCameraIn(groups: GroupState[], states: string[]): boolean {
    return groups.some(group => Object.values(group.cameras ?? {}).some(camera => states.includes(camera.status?.state ?? '')));
}

/** True while a camera of a group runs its exposure search: no recording can start (camera-requests.md 1.3b) [G2]. */
export function anyAdjusting(groups: GroupState[]): boolean {
    return anyCameraIn(groups, ['adjusting']);
}

/** No search can start while a camera starts, waits or searches: the server answers 409 (camera-requests.md 1.5). */
export function searchBlocked(groups: GroupState[]): boolean {
    return anyCameraIn(groups, ['starting', 'waiting', 'adjusting']);
}

/** The mode rate of a camera on the server: the opened mode, else its server config, else `fallback`. */
export function serverModeRate(groups: GroupState[], id: string, fallback: number): number {
    const group = groups.find(item => id in item.configs);
    const mode = group?.cameras?.[id]?.status?.mode;
    if (mode && mode.fps_num > 0 && mode.fps_den > 0) return mode.fps_num / mode.fps_den;
    const rate = group?.configs[id]?.framerate;
    return rate !== undefined && rate > 0 ? rate : fallback;
}

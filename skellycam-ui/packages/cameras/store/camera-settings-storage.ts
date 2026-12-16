import { type CameraConfig, extractConfigSettings } from './cameras-types.ts';
import { dropOldControlFields } from './control-row.ts';
import { normalizeExposureMode } from './exposure-row.ts';
import { normalizeFramerate } from './rate-choice.ts';

// What we persist per camera: the user-tunable settings + selection state
export interface PersistedCameraSettings {
    selected: boolean;
    desiredConfig: Partial<CameraConfig>;
    focusRule?: number;  // 2: the focus is a value that the user set (ADR-GXE9); an older build stored the camera read
}

const FOCUS_RULE = 2;

export type PersistedCameraSettingsMap = Record<string, PersistedCameraSettings>;

const isObject = (value: unknown): value is Record<string, unknown> =>
    typeof value === 'object' && value !== null && !Array.isArray(value);

/** `key`: the localStorage key of the host (`storageKeys.settings`, specs/shared-packages.md 7). */
export function loadPersistedCameraSettings(key: string): PersistedCameraSettingsMap {
    const raw = localStorage.getItem(key);
    if (raw === null) {
        return {};
    }
    try {
        const parsed: unknown = JSON.parse(raw);
        if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
            throw new Error(`Expected object in localStorage key "${key}", got ${typeof parsed}`);
        }
        // an entry with no desiredConfig object (an older or a hand-made store) is skipped, so the good ones still load
        return Object.fromEntries(Object.entries(parsed).filter(([, entry]) => isObject(entry) && isObject(entry.desiredConfig)));
    } catch (e) {
        // Corrupted data — nuke it and start fresh
        localStorage.removeItem(key);
        throw new Error(`Failed to parse persisted camera settings, cleared storage: ${e}`);
    }
}

export function savePersistedCameraSettings(key: string, settings: PersistedCameraSettingsMap): void {
    localStorage.setItem(key, JSON.stringify(settings));
}

/** The virtual-camera filter under `key` (`storageKeys.filterVirtual`): a JSON boolean, the stored form of FreeMoCap, so
 * a saved choice carries over (specs/shared-packages.md 7). An absent or bad value, or no storage, is true. */
export function loadFilterVirtual(key: string): boolean {
    try {
        const value: unknown = JSON.parse(localStorage.getItem(key) ?? 'true');
        return typeof value === 'boolean' ? value : true;
    } catch {
        return true;
    }
}

export function saveFilterVirtual(key: string, on: boolean): void {
    localStorage.setItem(key, JSON.stringify(on));
}

/** The desired config of a detected camera from its stored settings: the defaults, then the stored fields, normalized.
 * An entry with no `focusRule: 2` loads with `focus: null`, one time (camera-requests.md 1.8 [T34V 6]). */
export function storedDesiredConfig(defaultConfig: CameraConfig, saved: Partial<CameraConfig>, focusRule?: number): CameraConfig {
    const config = { ...defaultConfig, ...normalizeFramerate(normalizeExposureMode(dropOldControlFields(saved))) };
    return focusRule === FOCUS_RULE ? config : { ...config, focus: null };
}

// Build a settings entry from a desired config + selection state
export function buildPersistedEntry(
    desiredConfig: CameraConfig,
    selected: boolean,
): PersistedCameraSettings {
    return {
        selected,
        // the focus and the gain of each camera go to its next open (camera-requests.md 1.8) [AP5N 7]
        // a desired 'auto' is stored as null: the camera keeps its own auto focus (ADR-GXE9)
        desiredConfig: { ...extractConfigSettings(desiredConfig), focus: typeof desiredConfig.focus === 'number' ? desiredConfig.focus : null,
                         gain: desiredConfig.gain ?? null },
        focusRule: FOCUS_RULE,
    };
}

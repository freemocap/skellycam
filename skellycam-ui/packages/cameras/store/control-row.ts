// No imports: the node unit test loads this file directly.

/** One control of the live status (`controls.<name>`, windows-capture.md 8.4, 11.5.4). */
export interface ControlStatus {
    present?: boolean;
    auto?: boolean | null;  // null for a control that the camera does not have (8.4)
    value?: number | null;
    min?: number | null;
    max?: number | null;
    step?: number | null;
    default?: number | null;
    settable?: boolean;  // false for a source that takes no focus or gain write (the OpenCV source, 11.5.1)
    auto_supported?: boolean | null;  // focus: the camera has an auto focus mode (8.4, since 2026-12-09)
}

export type ControlName = 'focus' | 'gain';

export type ControlRowView =
    | { kind: 'hidden' }
    | { kind: 'text'; key: string; value?: number | null }
    | { kind: 'slider'; min: number; max: number; step: number; value: number; disabledReason: string | null;
        note?: 'focusAuto'; backToAuto?: true };  // focus only (camera-requests.md 1.8, ADR-GXE9)

interface ControlConfig {
    exposure_mode?: string;
    focus?: number | 'auto' | null;  // 'auto': a request value only (windows-capture.md 11.5.4)
    gain?: number | null;
}

/** The nearest value of the grid of `control` inside its range; `value` when the range is not known. */
function clampToRange(value: number, control: ControlStatus): number {
    const { min, max } = control;
    if (min == null || max == null) return value;
    const step = control.step && control.step > 0 ? control.step : 1;
    const snapped = min + Math.round((Math.min(max, Math.max(min, value)) - min) / step) * step;
    return snapped > max ? snapped - step : snapped;
}

/**
 * The focus or gain row of the settings box (camera-requests.md 1.8): hidden, a text key (with the value of the status
 * for some), or a slider with its range, its value and its disabled reason. `status`: `controls.<name>` of the live
 * status, undefined when no live status gives it. Gain follows `exposure_mode` [AP5N 8]; focus has no mode.
 */
export function controlRow(
    name: ControlName,
    status: ControlStatus | undefined,
    desired: ControlConfig,
    streaming: boolean,
    recording: boolean,
    applied: ControlConfig = {},  // the config of the live group: "Auto" needs its focus null too (1.8)
): ControlRowView {
    if (status?.present === false) return { kind: 'text', key: name === 'focus' ? 'noFocusControl' : 'noGainControl' };
    if (status?.settable === false) return { kind: 'text', key: 'controlNotSettable', value: status.value ?? null };
    if (name === 'gain' && desired.exposure_mode === 'AUTO') {
        return desired.gain == null ? { kind: 'text', key: 'gainAutoNoValue' } : { kind: 'text', key: 'gainAutoValue', value: desired.gain };
    }
    if (!status) return { kind: 'hidden' };  // nothing is known of the control before the camera opens
    if (name === 'focus' && status.min != null && status.min === status.max) return { kind: 'text', key: 'fixedFocus' };
    if (status.min == null || status.max == null) return { kind: 'text', key: 'noControlRange', value: status.value ?? null };
    const asked = desired[name];
    const wanted = typeof asked === 'number' ? asked : status.value ?? status.min;
    const row: ControlRowView = {
        kind: 'slider', min: status.min, max: status.max, step: status.step && status.step > 0 ? status.step : 1,
        value: clampToRange(wanted, status),
        disabledReason: recording ? 'stopRecordingToChangeSettings' : !streaming ? 'controlNeedsOpenCamera' : null,
    };
    if (name !== 'focus') return row;
    // ADR-GXE9: "Auto" while the camera keeps its own auto focus (or a request asks for it); the button "Auto" while it
    // reads auto off and has an auto mode
    if (asked === 'auto' || (asked == null && applied.focus == null && status.auto === true)) return { ...row, note: 'focusAuto' };
    return status.auto === false && status.auto_supported === true ? { ...row, backToAuto: true } : row;
}

/**
 * `config` with focus and gain clamped to the grid of the ranges of `controls` (null and an unknown range stay). The
 * same object when nothing changes. The store fits the desired config with it at each live state, so that a stored
 * value outside the range does not differ from the value that the camera holds (camera-requests.md 1.8).
 */
export function clampControls<C extends ControlConfig>(config: C, controls: Record<string, ControlStatus> | null | undefined): C {
    let result = config;
    for (const name of ['focus', 'gain'] as const) {
        const control = controls?.[name];
        const value = config[name];
        if (!control || control.present === false || typeof value !== 'number') continue;  // null and 'auto' stay
        const clamped = clampToRange(value, control);
        if (clamped !== value) result = { ...result, [name]: clamped };
    }
    return result;
}

/**
 * The desired config that an apply answer gives: the config of the answer, with the remembered focus and gain of
 * `desired` for a key that the answer does not have (an older server) [AP5N 7].
 */
export function keepControls<C extends ControlConfig>(answer: C, desired: ControlConfig): C {
    const result: ControlConfig = { ...answer };
    if (!('focus' in answer)) result.focus = desired.focus ?? null;
    if (!('gain' in answer)) result.gain = desired.gain ?? null;
    return result as C;
}

interface GroupWithControls {
    configs: Record<string, unknown>;
    cameras?: Record<string, { status?: { controls?: Record<string, ControlStatus> | null } | null }>;
}

/**
 * The configs of an apply request with focus and gain fitted to the live status of each camera (camera-requests.md 1.8,
 * [AP5N 15]): a value is clamped to the grid of its range, and it is null for a control that is absent or not settable.
 * A camera with no live status goes as it is: the server clamps. The configs given do not change.
 */
export function withControlRanges<C extends ControlConfig>(configs: Record<string, C>, groups: GroupWithControls[]): Record<string, C> {
    return Object.fromEntries(Object.entries(configs).map(([id, config]) => {
        const controls = groups.find(group => id in group.configs)?.cameras?.[id]?.status?.controls;
        if (!controls) return [id, config];
        const fitted = { ...config };
        for (const name of ['focus', 'gain'] as const) {
            const control = controls[name];
            const value = config[name];
            if (!control || typeof value !== 'number') continue;  // 'auto' goes as it is: the server decides (11.5.4)
            fitted[name] = control.present === false || control.settable === false ? null : clampToRange(value, control);
        }
        return [id, fitted];
    }));
}

/** A stored config of an older build can hold `focus_auto` or `gain_auto`: they load, and the field goes (cap 11.5.4). */
export function dropOldControlFields<T extends object>(config: T): Omit<T, 'focus_auto' | 'gain_auto'> {
    const { focus_auto: _focus, gain_auto: _gain, ...rest } = config as T & { focus_auto?: unknown; gain_auto?: unknown };
    return rest;
}

const CHIPS: Record<string, string> = {
    'control_change_failed:focus': 'focusNotSet',
    'control_change_failed:gain': 'gainNotSet',
    'control_value_clamped:focus': 'focusClamped',
    'control_value_clamped:gain': 'gainClamped',
    gain_search_failed: 'gainSearchFailed',
};

/** The chips of the camera row for the warnings of focus and gain (camera-requests.md 1.8), each with its text. */
export function controlChips(warnings: { kind: string; control?: string | null; text?: string }[]): { key: string; text: string }[] {
    return warnings.flatMap(item => {
        const key = CHIPS[`${item.kind}:${item.control ?? ''}`] ?? CHIPS[item.kind];
        return key ? [{ key, text: item.text ?? '' }] : [];
    });
}

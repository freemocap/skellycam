// Run: node --experimental-strip-types --test packages/cameras/tests/unit/control-row.test.ts
// The focus and gain rows of step 3c (specs/camera-requests.md 1.8): T-REQ-170 to T-REQ-173, T-REQ-177, T-REQ-181 and
// T-REQ-188.
// The reducer and the thunk parts of T-REQ-172, T-REQ-177 and T-REQ-181 are in camera-list-controls.spec.ts.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { clampControls, controlChips, controlRow, dropOldControlFields, keepControls, withControlRanges } from '../../store/control-row.ts';
import { areConfigsEqual, createDefaultCameraConfig, extractConfigSettings } from '../../store/cameras-types.ts';
import { copyHeldValues } from '../../store/exposure-row.ts';
import { buildPersistedEntry, storedDesiredConfig } from '../../store/camera-settings-storage.ts';
import { applyRequestBody } from '../../store/camera-number.ts';

const source = (path: string) => readFileSync(new URL(`../../../../${path}`, import.meta.url), 'utf8');
const en: Record<string, string> = JSON.parse(source('packages/cameras/locales/en-english.json'));

const range = { present: true, auto: false, value: 30, min: 0, max: 250, step: 5, default: 0 };
const manual = { exposure_mode: 'MANUAL', focus: null, gain: null };

test('T-REQ-170: controlRow gives a text for a control that cannot be set, each with the value of the status', () => {
    assert.deepEqual(controlRow('focus', { present: false }, manual, true, false), { kind: 'text', key: 'noFocusControl' });
    assert.deepEqual(controlRow('gain', { present: false }, manual, true, false), { kind: 'text', key: 'noGainControl' });
    assert.deepEqual(controlRow('focus', { ...range, min: 40, max: 40, value: 40 }, manual, true, false), { kind: 'text', key: 'fixedFocus' });
    assert.deepEqual(controlRow('focus', { ...range, min: null, max: null, step: null }, manual, true, false),
        { kind: 'text', key: 'noControlRange', value: 30 });
    assert.deepEqual(controlRow('focus', { ...range, settable: false }, manual, true, false),
        { kind: 'text', key: 'controlNotSettable', value: 30 });
    assert.deepEqual(controlRow('gain', { ...range, settable: false }, manual, true, false),
        { kind: 'text', key: 'controlNotSettable', value: 30 });
});

test('T-REQ-170: controlRow gives a slider with the range of the camera, its value, and its disabled reason', () => {
    const slider = { kind: 'slider', min: 0, max: 250, step: 5, value: 30 };
    assert.deepEqual(controlRow('focus', range, manual, true, false), { ...slider, disabledReason: null });
    assert.deepEqual(controlRow('focus', range, manual, false, false), { ...slider, disabledReason: 'controlNeedsOpenCamera' });
    assert.deepEqual(controlRow('focus', range, manual, true, true), { ...slider, disabledReason: 'stopRecordingToChangeSettings' });
    assert.deepEqual(controlRow('gain', range, manual, true, false), { ...slider, disabledReason: null });
    assert.deepEqual(controlRow('focus', range, { ...manual, focus: 120 }, true, false), { ...slider, value: 120, disabledReason: null },
        'the desired value, else the value of the status');
    assert.deepEqual(controlRow('focus', range, { ...manual, exposure_mode: 'AUTO' }, true, false), { ...slider, disabledReason: null },
        'the exposure mode does not govern focus');
});

test('T-REQ-170: focus with auto on and no value shows "Auto"; auto off gives the button "Auto" with auto_supported (ADR-GXE9)', () => {
    const slider = { kind: 'slider', min: 0, max: 250, step: 5, value: 30, disabledReason: null };
    assert.deepEqual(controlRow('focus', { ...range, auto: true, auto_supported: true }, manual, true, false), { ...slider, note: 'focusAuto' },
        'the camera keeps its own auto focus: the text "Auto" and no button');
    assert.deepEqual(controlRow('focus', { ...range, value: 60, auto_supported: true }, manual, true, false),
        { ...slider, value: 60, backToAuto: true }, 'auto off: the button "Auto" and no text "Auto"');
    assert.deepEqual(controlRow('focus', { ...range, value: 60, auto_supported: false }, manual, true, false), { ...slider, value: 60 },
        'no auto focus on this camera: no button');
    assert.deepEqual(controlRow('focus', { ...range, value: 60 }, manual, true, false), { ...slider, value: 60 },
        'auto_supported missing: no button');
    assert.deepEqual(controlRow('focus', { ...range, value: 60, auto_supported: true }, { ...manual, focus: 'auto' }, true, false),
        { ...slider, value: 60, note: 'focusAuto' }, 'a desired "auto": the slider shows the value of the status and the text "Auto"');
    assert.deepEqual(controlRow('gain', { ...range, auto: true, auto_supported: true }, manual, true, false), slider, 'gain has no "Auto"');
    // round 3: "Auto" only when the applied focus is null too: a server that keeps 60 writes it at the next open
    assert.deepEqual(controlRow('focus', { ...range, auto: true, auto_supported: true }, manual, true, false, { focus: 60 }), slider,
        'the applied focus is 60: no text "Auto"');
    assert.deepEqual(controlRow('focus', { ...range, auto: true, auto_supported: true }, manual, true, false, { focus: null }),
        { ...slider, note: 'focusAuto' }, 'the applied focus is null');
    assert.equal(en.focusAuto, 'Auto');
    assert.equal(en.focusBackToAuto, 'Auto');
    assert.equal(en.focusBackToAutoTooltip, "Use the camera's own auto focus");
});

test('T-REQ-170: gain in AUTO is the held gain as text, with no slider', () => {
    const auto = { exposure_mode: 'AUTO', focus: null, gain: 32 };
    assert.deepEqual(controlRow('gain', range, auto, true, false), { kind: 'text', key: 'gainAutoValue', value: 32 });
    assert.deepEqual(controlRow('gain', range, { ...auto, gain: null }, true, false), { kind: 'text', key: 'gainAutoNoValue' });
    assert.deepEqual(controlRow('gain', undefined, { ...auto, gain: null }, false, false), { kind: 'text', key: 'gainAutoNoValue' },
        'before the first open');
});

test('controlRow: a control that no live status gives is hidden', () => {
    assert.deepEqual(controlRow('focus', undefined, manual, false, false), { kind: 'hidden' });
    assert.deepEqual(controlRow('gain', undefined, manual, false, false), { kind: 'hidden' });
});

test('T-REQ-170: the English texts of the rows, to the character (camera-requests.md 1.8)', () => {
    assert.equal(en.focus, 'Focus');
    assert.equal(en.gain, 'Gain');
    assert.equal(en.gainAutoValue.replace('{{value}}', '32'), 'Auto: gain 32');
    assert.equal(en.gainAutoNoValue, 'Auto: set by the exposure search');
    assert.equal(en.noFocusControl, 'No focus control on this camera');
    assert.equal(en.noGainControl, 'No gain control on this camera');
    assert.equal(en.fixedFocus, 'Fixed focus');
    assert.equal(en.noControlRange, 'This camera gives no range for this control');
    assert.equal(en.controlNotSettable, 'This capture backend does not set this control');
    assert.equal(en.controlNeedsOpenCamera, 'Open the camera to set this control');
    assert.equal(en.stopRecordingFirst, 'Stop the recording first');
});

test('T-REQ-171: areConfigsEqual takes a desired focus or gain of null as each actual value; AUTO does not compare the gain', () => {
    const actual = { ...createDefaultCameraConfig('a', 0, 'A'), exposure_mode: 'MANUAL' as const, focus: 30, gain: 30 };
    assert.equal(areConfigsEqual(actual, { ...actual, focus: null }), true);
    assert.equal(areConfigsEqual(actual, { ...actual, gain: null }), true);
    assert.equal(areConfigsEqual(actual, { ...actual, focus: 40 }), false);
    assert.equal(areConfigsEqual(actual, { ...actual, gain: 40 }), false);
    const auto = { ...actual, exposure_mode: 'AUTO' as const, gain: 32 };
    assert.equal(areConfigsEqual(auto, { ...auto, gain: 10 }), true);
    const { focus: _f, gain: _g, ...older } = actual;  // the answer of an older server has no focus and no gain
    assert.equal(areConfigsEqual(older, { ...actual, focus: 120, gain: 8 }), true, 'an actual value that is not known');
    // ADR-GXE9: a desired focus 'auto' never equals an actual value
    assert.equal(areConfigsEqual({ ...actual, focus: null }, { ...actual, focus: 'auto' }), false);
    assert.equal(areConfigsEqual(actual, { ...actual, focus: 'auto' }), false);
});

test('T-REQ-172: copyHeldValues copies the held gain; configCopiedToAll leaves out focus and gain', () => {
    const desired = { a: { exposure_mode: 'AUTO', exposure: -7, exposure_found_at_fps: null, gain: null } };
    const group = {
        configs: { a: { exposure_mode: 'AUTO', exposure: -8, exposure_found_at_fps: 30, gain: 32 } },
        cameras: { a: { status: { exposure_search: { state: 'done' } } } },
    };
    assert.deepEqual(copyHeldValues(desired, { camera_groups: { g: group } }).a,
        { exposure_mode: 'AUTO', exposure: -8, exposure_found_at_fps: 30, gain: 32 });
    const from = { ...createDefaultCameraConfig('a', 0, 'A'), focus: 120, gain: 8 };
    const copied = extractConfigSettings(from);
    assert.equal('focus' in copied, false, 'the copy has no focus');
    assert.equal('gain' in copied, false, 'the copy has no gain');
});

test('T-REQ-173: stored settings with focus_auto and gain_auto, or with no focus or gain, load', () => {
    const base = createDefaultCameraConfig('a', 0, 'A');
    // the load path of a detection (detectCameras): storedDesiredConfig of the defaults and the stored entry
    const old = JSON.parse('{"exposure": -8, "focus_auto": true, "gain_auto": false}');
    const loaded = storedDesiredConfig(base, old);
    assert.equal('focus_auto' in loaded, false);
    assert.equal('gain_auto' in loaded, false);
    assert.equal(loaded.exposure, -8);
    const missing = storedDesiredConfig(base, JSON.parse('{"exposure": -8, "exposure_mode": "RECOMMEND"}'));
    assert.equal(missing.focus, null);
    assert.equal(missing.gain, null);
    assert.equal(missing.exposure_mode, 'AUTO', 'the other normalizations still run');
    assert.equal(dropOldControlFields({ focus: 4 }).focus, 4);
    assert.match(source('packages/cameras/store/cameras-thunks.ts'), /storedDesiredConfig\(defaultConfig, saved\.desiredConfig, saved\.focusRule\)/,
        'a detection loads the stored settings with storedDesiredConfig and the marker of the entry');
    // T34V 6: an older build stored the focus that the camera read; the entry with no marker drops it one time
    const older = JSON.parse('{"selected": true, "desiredConfig": {"exposure": -8, "focus": 120}}');
    assert.equal(storedDesiredConfig(base, older.desiredConfig, older.focusRule).focus, null);
    const marked = JSON.parse('{"selected": true, "desiredConfig": {"exposure": -8, "focus": 120}, "focusRule": 2}');
    assert.equal(storedDesiredConfig(base, marked.desiredConfig, marked.focusRule).focus, 120);
    const persisted = JSON.parse(JSON.stringify(buildPersistedEntry({ ...base, focus: 'auto' }, true)));
    assert.equal(persisted.desiredConfig.focus, null, 'a desired "auto" is stored as null');
    assert.equal(persisted.focusRule, 2);
});

test('T-REQ-177: the stored settings keep the focus and the gain of a camera, and the connect request sends them', () => {
    const config = { ...createDefaultCameraConfig('a', 0, 'A'), exposure_mode: 'MANUAL' as const, focus: 120, gain: 8 };
    const stored = JSON.parse(JSON.stringify({ a: buildPersistedEntry(config, true) }));
    const loaded = storedDesiredConfig(createDefaultCameraConfig('a', 0, 'A'), stored.a.desiredConfig, stored.a.focusRule);
    assert.equal(loaded.focus, 120);
    assert.equal(loaded.gain, 8);
    const body = applyRequestBody(withControlRanges({ a: loaded }, []), [{ id: 'a', index: 0, name: 'A' }]);
    assert.equal(body.camera_configs.a.focus, 120);
    assert.equal(body.camera_configs.a.gain, 8);
});

test('T-REQ-181: before it sends, the UI clamps a value to the range of the status and drops a value of an absent control', () => {
    const configs = { a: { exposure_mode: 'MANUAL', focus: 300, gain: 8 }, b: { exposure_mode: 'MANUAL', focus: 300, gain: 8 } };
    const status = { controls: { focus: range, gain: { present: false } } };
    const groups = [{ configs: { a: {} }, cameras: { a: { status } } }];
    const sent = withControlRanges(configs, groups);
    assert.equal(sent.a.focus, 250);
    assert.equal(sent.a.gain, null);
    assert.deepEqual(sent.b, configs.b, 'a camera with no live status goes as it is (the server clamps)');
    assert.equal(configs.a.focus, 300, 'the desired config does not change');
    // the nearest value of the grid in the range; a control that cannot be set gives null
    const grid = withControlRanges({ a: { focus: 122, gain: -4 } },
        [{ configs: { a: {} }, cameras: { a: { status: { controls: { focus: range, gain: { ...range, settable: false } } } } } }]);
    assert.equal(grid.a.focus, 120);
    assert.equal(grid.a.gain, null);
    const offGrid = withControlRanges({ a: { focus: 254 } },
        [{ configs: { a: {} }, cameras: { a: { status: { controls: { focus: { ...range, max: 254 } } } } } }]);
    assert.equal(offGrid.a.focus, 250, 'a max off the grid: the nearest value of the grid inside the range');
    // the reopen of all cameras (a group with no spare place) has no browser test: its wiring stays a text check
    assert.match(source('packages/cameras/store/cameras-thunks.ts'),
        /reopenConfigs\(withControlRanges\(selectSelectedCameraConfigs\(getState\(\)\), live\(\)\.cameraGroups\)/);
});

test('item 2 of the review: clampControls fits a desired value to the range; an apply answer keeps the remembered values', () => {
    const config = { exposure_mode: 'MANUAL', focus: 300, gain: 8 };
    assert.deepEqual(clampControls(config, { focus: range, gain: { present: false } }), { exposure_mode: 'MANUAL', focus: 250, gain: 8 },
        'a value outside the range is clamped; an absent control keeps its remembered value');
    const inside = { ...config, focus: 120 };
    assert.equal(clampControls(inside, { focus: range }), inside, 'no change: the same object');
    assert.equal(clampControls(config, undefined), config);
    assert.equal(clampControls(config, { focus: { ...range, min: null, max: null } }), config, 'no range: no clamp');
    const desired = { exposure_mode: 'MANUAL', focus: 120, gain: 8 };
    assert.deepEqual(keepControls({ exposure_mode: 'MANUAL', exposure: -6 }, desired), { exposure_mode: 'MANUAL', exposure: -6, focus: 120, gain: 8 },
        'an answer with no focus and no gain key (an older server)');
    assert.deepEqual(keepControls({ exposure_mode: 'MANUAL', focus: 125, gain: null }, desired), { exposure_mode: 'MANUAL', focus: 125, gain: null },
        'an answer with the keys (the server of step 3c) gives its values');
});

test('T-REQ-176: the chips of the warnings of focus and gain, each with its text', () => {
    const items = [
        { kind: 'control_change_failed', control: 'focus', text: 'Camera a: the focus could not be fixed: x. Auto focus can still be on.' },
        { kind: 'control_change_failed', control: 'gain', text: 'Camera a: the gain could not be set: x.' },
        { kind: 'gain_search_failed', control: 'gain', text: 'Camera a: the gain search failed: it took more than 5 s. The gain is 0.' },
        { kind: 'control_value_clamped', control: 'focus', text: 'Camera a: focus 300 is outside the range 0 to 250. SkellyCam set 250.' },
        { kind: 'control_value_clamped', control: 'gain', text: 'Camera a: gain 999 is outside the range 0 to 255. SkellyCam set 255.' },
        { kind: 'add_light', control: 'exposure', text: 'Camera a: add light.' },
    ];
    assert.deepEqual(controlChips(items), [
        { key: 'focusNotSet', text: items[0].text },
        { key: 'gainNotSet', text: items[1].text },
        { key: 'gainSearchFailed', text: items[2].text },
        { key: 'focusClamped', text: items[3].text },
        { key: 'gainClamped', text: items[4].text },
    ]);
    assert.deepEqual(controlChips([]), []);
    assert.equal(en.focusNotSet, 'Focus not set');
    assert.equal(en.gainNotSet, 'Gain not set');
    assert.equal(en.gainSearchFailed, 'Gain search failed');
    assert.equal(en.focusClamped, 'Focus changed');
    assert.equal(en.gainClamped, 'Gain changed');
});

test('T-REQ-188: a desired focus "auto" goes through each function of control-row.ts as it is (ADR-GXE9)', () => {
    const auto = { exposure_mode: 'MANUAL', focus: 'auto' as const, gain: 8 };
    assert.equal(clampControls(auto, { focus: range }).focus, 'auto', 'the fit at a live state');
    const groupOf = (focus: object) => [{ configs: { a: {} }, cameras: { a: { status: { controls: { focus } } } } }];
    assert.equal(withControlRanges({ a: auto }, groupOf(range)).a.focus, 'auto');
    assert.equal(withControlRanges({ a: auto }, groupOf({ present: false })).a.focus, 'auto', 'the server ignores it with a log line');
    assert.equal(withControlRanges({ a: auto }, groupOf({ ...range, settable: false })).a.focus, 'auto');
    assert.equal(keepControls({ exposure_mode: 'MANUAL', focus: null, gain: 8 }, auto).focus, null, 'the answer after "auto"');
    assert.equal(keepControls<{ exposure_mode: string; gain: number; focus?: number | 'auto' | null }>({ exposure_mode: 'MANUAL', gain: 8 }, auto).focus, 'auto', 'an answer with no focus key');
    assert.deepEqual(controlRow('focus', { ...range, value: 60, auto_supported: true }, auto, true, false),
        { kind: 'slider', min: 0, max: 250, step: 5, value: 60, disabledReason: null, note: 'focusAuto' });
    // the sequence: set "auto", fit the desired config to a new live state, build the apply request
    const desired = { ...createDefaultCameraConfig('a', 0, 'A'), exposure_mode: 'MANUAL' as const, focus: 60 };
    const clicked = { ...desired, focus: 'auto' as const };
    const fitted = clampControls(clicked, { focus: { ...range, value: 60, auto_supported: true } });
    const body = applyRequestBody(withControlRanges({ a: fitted }, groupOf(range)), [{ id: 'a', index: 0, name: 'A' }]);
    assert.equal(body.camera_configs.a.focus, 'auto');
    assert.equal(JSON.parse(JSON.stringify(body)).camera_configs.a.focus, 'auto', 'never NaN, never a number');
});

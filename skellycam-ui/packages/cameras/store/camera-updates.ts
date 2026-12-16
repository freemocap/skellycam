// Type imports only: the node unit test loads this file directly.
import type { CameraStateName } from '../server-contract.ts';

interface CameraForUpdate {
    id: string;
    selected: boolean;
    inGroup?: boolean;
    connectionStatus: string;  // 'error' only for a failed or dead camera: too_slow is connected (ruling 2 of ADR-F2KY)
    deviceInfo: { virtual?: boolean };
    index?: number;  // the current detection
    name?: string;
    actualConfig?: { camera_index: number; camera_name: string };  // what the server applied
    desiredConfig?: { framerate: number };
}

export interface CameraChanges { retry: string[]; close: string[]; add: string[]; renumber: string[] }

/**
 * The differences between the camera list and the server's camera group that "Update Cameras" sends.
 * `groupIds`: each camera of the server's groups; one with no row (unplugged, then detected again) is closed.
 * `groupConfigs`: the configs of the live state; a camera whose desired rate is not the rate of the group is sent again,
 * so that a request never holds two rates (camera-requests.md 2.8).
 */
export function pendingCameraChanges(cameras: CameraForUpdate[], groupIds: string[] = [],
                                     groupConfigs: Record<string, { framerate: number }> = {}): CameraChanges {
    const rowIds = new Set(cameras.map(cam => cam.id));
    return {
        retry: cameras.filter(cam => cam.selected && cam.connectionStatus === 'error').map(cam => cam.id),
        close: [
            ...cameras.filter(cam => cam.inGroup && !cam.selected).map(cam => cam.id),
            ...groupIds.filter(id => !rowIds.has(id)),
        ],
        add: cameras.filter(cam => cam.selected && !cam.deviceInfo.virtual && !cam.inGroup).map(cam => cam.id),
        // A re-detection gave an open camera a new number or name: send it again, live with no reopen (camera-requests.md 8.1)
        renumber: cameras.filter(cam => cam.selected && cam.inGroup && cam.connectionStatus !== 'error' && (cam.actualConfig
            && (cam.actualConfig.camera_index !== cam.index || cam.actualConfig.camera_name !== cam.name)
            || cam.desiredConfig && cam.id in groupConfigs && Math.abs(cam.desiredConfig.framerate - groupConfigs[cam.id].framerate) > 0.5))
            .map(cam => cam.id),
    };
}

/** The camera_configs of the "Update Cameras" request: only the changed cameras; the server keeps the others as they are. */
export function updateRequestConfigs<C extends { use_this_camera: boolean }>(
    cameras: { id: string; desiredConfig: C }[],
    changes: CameraChanges,
    groupConfigs: Record<string, C>,
): Record<string, C> {
    const config = (id: string, use: boolean): [string, C] =>
        [id, { ...(cameras.find(cam => cam.id === id)?.desiredConfig ?? groupConfigs[id]), use_this_camera: use }];
    return Object.fromEntries([
        ...changes.close.map(id => config(id, false)),
        ...[...changes.retry, ...changes.add, ...changes.renumber].map(id => config(id, true)),
    ]);
}

/**
 * The cameras sent to open that the response leaves out: a running group with no spare place left (camera_group.py
 * apply); then the only way is the full sequence: close all, connect the selected.
 */
export function missingFromGroup(sent: Record<string, { use_this_camera: boolean }>, responseConfigs: Record<string, unknown>): string[] {
    return Object.entries(sent).filter(([id, config]) => config.use_this_camera && !(id in responseConfigs)).map(([id]) => id);
}

/**
 * The kind of an apply call: "Update Cameras", Connect with no group, a tick while cameras are open, or any other apply
 * (settings, menu, grid, welcome), which must stay a live change.
 */
export type ApplyKind = 'update-cameras' | 'connect' | 'settings' | 'rate' | 'select';  // 'rate': a pick of the rate selector; 'select': a tick (1.8)

/** Whether the thunk closes all cameras and connects the selected ones: only for a call meant to add cameras, when the
 * server left one out (a group with no spare place, windows-capture.md 11.3, Q1055). */
export function closeAllAndConnect(kind: ApplyKind, sent: Record<string, { use_this_camera: boolean }>, responseConfigs: Record<string, unknown>): boolean {
    return (kind === 'update-cameras' || kind === 'connect' || kind === 'select') && missingFromGroup(sent, responseConfigs).length > 0;
}

// ---------- Selection while cameras are open (camera-requests.md 1.8; must 1, Q1052 to Q1055, Q1061 of ADR-H6MG) ----------

interface CameraForSelection<C> {
    id: string;
    selected: boolean;
    inGroup?: boolean;
    connectionStatus: string;
    deviceInfo: { virtual?: boolean };
    index?: number;
    name?: string;
    actualConfig?: { camera_index: number; camera_name: string };
    desiredConfig: C;
}

const renamed = (cam: { index?: number; name?: string; actualConfig?: { camera_index: number; camera_name: string } }) =>
    Boolean(cam.actualConfig && (cam.actualConfig.camera_index !== cam.index || cam.actualConfig.camera_name !== cam.name));

/**
 * The configs of the apply request for the pending ticks, or null. A tick is an event [ADR-6YX0]: only the cameras of
 * `pending` go, so a stale live state sends nothing. An open sends the desired config, a close the group config; a
 * pending camera of the group with a new number, name or rate goes with its applied config (a live change, 8.1). An
 * open at another rate than the group's also sends each camera of the group at that rate (Q1053). A tick never retries
 * a failed camera: "Update Cameras" does (Q1052). `blocked`: an apply or a detection runs, a recording runs, or a 409
 * waits for the next live state. `answered`: whether the last answer of an apply request holds each camera, until a
 * live state agrees; it decides the membership before the live state, so the last tick wins [ADR-6YX0].
 */
export function selectionRequest<C extends { use_this_camera: boolean; framerate: number }>(
    cameras: CameraForSelection<C>[],
    groupConfigs: Record<string, C>,
    pending: string[],
    blocked: boolean,
    answered: Record<string, boolean> = {},
): Record<string, C> | null {
    if (blocked || pending.length === 0 || Object.keys(groupConfigs).length === 0) return null;
    const rows = new Map(cameras.map(cam => [cam.id, cam]));
    const out: Record<string, C> = {};
    const differs = (a: number, b: number) => Math.abs(a - b) > 0.5;
    const member = (id: string) => answered[id] ?? id in groupConfigs;
    for (const id of pending) {
        const cam = rows.get(id), group = groupConfigs[id];
        if (!cam) {
            if (group && member(id)) out[id] = { ...group, use_this_camera: false };  // the detection no longer lists it
        } else if (cam.deviceInfo.virtual) {
            continue;
        } else if (cam.selected && !member(id) && cam.connectionStatus !== 'error') {  // Q1078: never a failed camera
            out[id] = { ...cam.desiredConfig, use_this_camera: true };
        } else if (!cam.selected && member(id)) {
            out[id] = { ...(group ?? cam.desiredConfig), use_this_camera: false };
        } else if (cam.selected && group && cam.connectionStatus !== 'error'
                   && (renamed(cam) || differs(cam.desiredConfig.framerate, group.framerate))) {
            out[id] = { ...group, framerate: cam.desiredConfig.framerate, use_this_camera: true };
        }
    }
    const opened = Object.entries(out).find(([id, config]) => config.use_this_camera && !member(id));
    if (opened) {  // Q1053: one rate for the group, so each camera of the group goes at the rate of the new camera
        for (const [id, group] of Object.entries(groupConfigs)) {
            // also a failed camera: the server counts it at its stored rate and leaves it closed (cap 8.3) [ADR-6YX0]
            if (id in out || !rows.get(id)?.selected || !differs(group.framerate, opened[1].framerate)) continue;
            out[id] = { ...group, framerate: opened[1].framerate, use_this_camera: true };
        }
    }
    return Object.keys(out).length > 0 ? out : null;
}

/** The cameras of the warning `ring_not_closed` of an apply answer (host-api.md 6), each one time, or null: the warning
 * line names them (camera-requests.md 1.8) [ADR-VV21]. */
export function ringNotClosedIds(warnings?: { kind: string; camera_ids: string[] }[]): string[] | null {
    const ids = [...new Set((warnings ?? []).filter(item => item.kind === 'ring_not_closed').flatMap(item => item.camera_ids))];
    return ids.length > 0 ? ids : null;
}

/** The cameras of a detection with the ticks of the current list: a tick made while the detection ran stays. */
export function keepTicks<T extends { id: string; selected: boolean; desiredConfig: { use_this_camera: boolean } }>(
    detected: T[], current: { id: string; selected: boolean }[],
): T[] {
    const now = new Map(current.map(cam => [cam.id, cam.selected]));
    return detected.map(cam => !now.has(cam.id) ? cam : {
        ...cam, selected: now.get(cam.id)!, desiredConfig: { ...cam.desiredConfig, use_this_camera: now.get(cam.id)! },
    });
}

/** The reopen of all cameras when the server left a camera out (no spare place, Q1055): each selected camera, sent
 * with `carry_failures`, so that the server keeps each `failed` or `dead` one failed (Q1078, windows-capture.md 11.3);
 * `failedIds` name them in the warning line [ADR-6YX0]. */
export function reopenConfigs<C>(selected: Record<string, C>, cameras: { id: string; connectionStatus: string }[]):
    { configs: Record<string, C>; failedIds: string[] } {
    const failed = new Set(cameras.filter(cam => cam.connectionStatus === 'error').map(cam => cam.id));
    return { configs: selected, failedIds: Object.keys(selected).filter(id => failed.has(id)) };
}

/** The tick of a camera after a detection: the tick of the list, else, while cameras are open, ticked only when it is in
 * the group (Q1061: a new camera does not open by itself), else the stored tick, else ticked. A virtual camera and a hung
 * camera never; a camera whose modes were not read only by the tick of the list (camera-requests.md 1.8) [K9S3 8]. */
export function selectedAfterDetect(
    camera: { virtual: boolean; existingSelected?: boolean; savedSelected?: boolean; inGroup: boolean;
              needsDetect?: boolean; hung?: boolean },
    groupOpen: boolean,
): boolean {
    if (camera.virtual || camera.hung) return false;
    if (camera.existingSelected !== undefined) return camera.existingSelected;
    if (camera.needsDetect) return false;
    return groupOpen ? camera.inGroup : camera.savedSelected ?? true;
}

/** The request of each detection that no click started (the effect that runs Detect when the list is empty): it
 * sends no flag, so the server holds each held camera (windows-capture.md 7.6 item 17) [31CX 1]. */
export const AUTO_DETECT = {};
/** The request of a Detect that a click started (the buttons, the menu): only it reads a held camera [U Q1161]. */
export const USER_DETECT = { userAct: true };

/** The query of `POST /camera/detect` (camera-requests.md 1.8). The server filters virtual cameras by default, so only
 * a filter that is off is sent; it holds for a rescan (`new_only`) and a Detect of a click (`user_act`) alike. */
export function detectQuery(request: { filterVirtual?: boolean; newOnly?: boolean; userAct?: boolean }): string {
    const flags = [request.newOnly ? 'new_only=true' : request.userAct ? 'user_act=true' : null,
                   request.filterVirtual === false ? 'filter_virtual=false' : null].filter(flag => flag !== null);
    return flags.length > 0 ? `?${flags.join('&')}` : '';
}

/** The note of a row: a hung camera needs a replug or a restart (Q1159), else a camera whose modes were not read needs
 * Detect (camera-requests.md 1.8) [K9S3 1]. */
export function deviceRowNote(deviceInfo: { hung?: boolean; needsDetect?: boolean }): 'cameraHung' | 'modesNotRead' | null {
    return deviceInfo.hung ? 'cameraHung' : deviceInfo.needsDetect ? 'modesNotRead' : null;
}

/** The changes that a detection while cameras are open sends at once: a camera of the group with a new number or name
 * (item 18 of ADR-B4CD, proposed), and an ID of the group that the detection no longer lists. */
export function pendingAfterDetect(
    cameras: { id: string; selected: boolean; inGroup?: boolean; index?: number; name?: string; actualConfig?: { camera_index: number; camera_name: string } }[],
    groupIds: string[],
): string[] {
    if (groupIds.length === 0) return [];  // no camera open: Connect sends the numbers
    const rowIds = new Set(cameras.map(cam => cam.id));
    return [
        ...cameras.filter(cam => cam.inGroup && cam.selected && renamed(cam)).map(cam => cam.id),
        ...groupIds.filter(id => !rowIds.has(id)),
    ];
}

/** Whether the automatic rescan runs now (camera-requests.md 1.8; windows-capture.md 7.6): the live state shows a
 * device change since the last detection of the server (`detected`), this UI did not start a detection at this count
 * (`seen`), and no detection, apply or recording blocks it (Q1062) [ADR-13D4]. */
export function autoRescanDue(changes: number | null, detected: number | null, seen: number | null, blocked: boolean): boolean {
    return changes !== null && changes !== detected && changes !== seen && !blocked;
}

/** After a failed selection request: a 409 puts the sent cameras back, to go at the next live state; a refusal of the
 * gate (`camera-unchecked`, certify.md 22.6) puts back each sent camera but the refused ones, which wait for the
 * pop-up; any other failure is not sent again (no loop) [ADR-6YX0]. */
export function pendingAfterReject(pending: string[], sentIds: string[], code: string | undefined,
                                   refused: readonly {camera_ids?: string[]}[] = []): string[] {
    const held = new Set(code === 'camera-unchecked' ? refused.flatMap(model => model.camera_ids ?? []) : []);
    const again = code === '409' || code === 'camera-unchecked';
    return again ? [...pending, ...sentIds.filter(id => !pending.includes(id) && !held.has(id))] : pending;
}

/** "Opening…" or "Closing…" of a camera row (1.8) [ADR-6YX0]; `inTransit`: its change waits or its request runs. */
export function selectionRowKey(
    camera: { selected: boolean; inGroup?: boolean; connectionStatus: string; state?: string },
    hasGroup: boolean,
    inTransit: boolean,
): 'cameraOpening' | 'cameraClosing' | null {
    if (!hasGroup || camera.connectionStatus === 'error') return null;
    if (camera.selected && (['starting', 'waiting'].includes(camera.state ?? '') || (!camera.inGroup && inTransit))) return 'cameraOpening';
    if (!camera.selected && camera.inGroup && inTransit) return 'cameraClosing';
    return null;
}

// ---------- Each setting applies at once (camera-requests.md 1.8a, 1.8b) [ADR-1P9T] ----------

/** The states of a camera that take no changed config: the server answers 409 (agent 45, 1.8b item 2). */
const NO_CHANGE_STATES: readonly string[] = ['starting', 'waiting', 'adjusting'] satisfies CameraStateName[];
/** The states in which a camera streams and takes a setting at once (1.8a). */
const SETTING_STATES: readonly string[] = ['ready', 'checking', 'too_slow', 'recording'] satisfies CameraStateName[];

/** The requests of the UI that run, by thunk request id. A request that ends after a lost server (which cleared the list)
 * is not in the list and changes nothing: a counter would go below zero or end the lock of the next request early. */
export const loadingStarted = (ids: string[], id: string): string[] => [...ids, id];
export const loadingEnded = (ids: string[], id: string): string[] => ids.filter(known => known !== id);

export type SettingsLock = 'stopRecordingToChangeSettings' | 'applyingSettings' | 'otherCameraChangeRuns' | 'cameraOpening'
    | 'settingExposure' | null;

/** The lock of the controls of a camera, as the key of its text; the first row of the table of 1.8a that applies.
 * `loading`: an apply request or a detection of the UI runs (the server takes one change at a time, 1.8b item 1). */
export function settingsLock(camera: { id: string; state?: string }, recording: boolean, loading: boolean,
                             applyingIds: string[]): SettingsLock {
    if (recording) return 'stopRecordingToChangeSettings';
    if (loading) return applyingIds.includes(camera.id) ? 'applyingSettings' : 'otherCameraChangeRuns';
    if (camera.state === 'starting' || camera.state === 'waiting') return 'cameraOpening';
    if (camera.state === 'adjusting') return 'settingExposure';
    return null;
}

/** The configs of a settings apply (1.8a): each camera of `ids` (no `ids`: each camera) that streams, is in the
 * applied configs of the live group, takes a change now, and whose desired config `differs` from its applied config.
 * Null when there is none. A failed, dead, unselected or closed camera keeps its change for its next open. */
export function settingsRequest<C>(
    cameras: { id: string; connectionStatus: string; state?: string; desiredConfig: C }[],
    applied: Record<string, C>,
    ids: string[] | undefined,
    differs: (applied: C, desired: C) => boolean,
): Record<string, C> | null {
    const out = Object.fromEntries(cameras
        .filter(cam => (!ids || ids.includes(cam.id)) && cam.connectionStatus === 'connected' && cam.id in applied
                       && SETTING_STATES.includes(cam.state ?? '') && !NO_CHANGE_STATES.includes(cam.state ?? '')
                       && differs(applied[cam.id], cam.desiredConfig))
        .map(cam => [cam.id, cam.desiredConfig]));
    return Object.keys(out).length > 0 ? out : null;
}

/** The desired config of a reset (1.8a): the defaults, with the frame rate (one value for all cameras, 2.2) and the
 * tick of the camera. A null focus writes nothing, so `'auto'` undoes a manual focus of a camera with auto focus. */
export function resetConfig<C extends { framerate: number; use_this_camera: boolean; focus?: number | 'auto' | null }>(
    defaults: C, current: C, focusStatus?: { auto?: boolean | null; auto_supported?: boolean | null },
): C {
    const auto = focusStatus?.auto === false && focusStatus.auto_supported === true;
    return { ...defaults, framerate: current.framerate, use_this_camera: current.use_this_camera, focus: auto ? 'auto' : null };
}

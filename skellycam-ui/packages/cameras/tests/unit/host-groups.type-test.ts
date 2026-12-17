// A type test: `npx tsc -p tsconfig.tests.json --noEmit` checks it; it has no run time. The camera groups that a host
// gives have a type of only the fields that the package reads (specs/shared-packages.md 7, "A blocked detect"), so that
// a host passes its own group state with no cast: more fields are allowed, fewer are not.
import type { CamerasAppState, CamerasLive } from '../../index.ts';
import type { CameraGroupState } from '../../server-contract.ts';

type Group = CamerasLive['cameraGroups'][number];

const status = {
    state: 'ready' as const, failure: null, mode: null, measured_fps: null, warnings: [], exposure_search: null, controls: null,
};
const onlyRead = { configs: {}, recording_in_progress: false, cameras: { cam0: { status } } };

export const live: CamerasLive = { cameraGroups: [onlyRead], isRecording: false, serverPid: null };
export const appState: CamerasAppState = { camera_groups: { g: onlyRead } };
// the full state of the SkellyCam server, and a host state with more fields
export const full = (group: CameraGroupState): Group => group;
export const more = (group: CameraGroupState & { host_field: number }): CamerasAppState => ({ camera_groups: { g: group } });
// @ts-expect-error a group with no configs: the package reads them
export const noConfigs: Group = { recording_in_progress: false, cameras: {} };
// @ts-expect-error a camera status with no state: the package reads it
export const noState: Group = { configs: {}, recording_in_progress: false, cameras: { cam0: { status: { ...status, state: undefined } } } };

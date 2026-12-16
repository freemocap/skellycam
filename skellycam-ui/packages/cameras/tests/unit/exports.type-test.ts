// A type test: `npx tsc -p tsconfig.tests.json --noEmit` checks it; it has no run time. A host dispatches each kind of
// detect by the exported name of its request: AUTO_DETECT for its first detect, USER_DETECT for a click.
import { AUTO_DETECT, detectCameras, USER_DETECT } from '../../index.ts';

export const automatic = detectCameras(AUTO_DETECT);
export const user = detectCameras(USER_DETECT);

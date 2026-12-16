// Run: node --experimental-strip-types --test packages/cameras/tests/unit/detect-error.test.ts
// A refused detect stores the reason of the server, as the apply and the close do (specs/shared-packages.md 7, "A
// blocked detect": the user sees why, and can press Detect again).
import assert from 'node:assert/strict';
import test from 'node:test';
import { configureStore } from '@reduxjs/toolkit';
import type { CamerasDispatch, CamerasHost, CamerasResponse } from '../../host-types.ts';
import { createCamerasReducer } from '../../store/cameras-slice.ts';
import { detectCameras } from '../../store/cameras-thunks.ts';
import { selectError } from '../../store/cameras-selectors.ts';
import { USER_DETECT } from '../../store/camera-updates.ts';

async function errorAfterDetect(answer: CamerasResponse): Promise<string | null> {
    const host: CamerasHost = {
        server: { detect: async () => answer, apply: async () => answer, searchExposure: async () => answer, closeAll: async () => answer },
        live: () => ({ cameraGroups: [], isRecording: false, serverPid: 1 }),
        usePreview: () => { throw new Error('no screen'); },
        useGuard: () => ({ requestGuardedAction: (_label, action) => action() }),
        storageKeys: { settings: 'settings', filterVirtual: 'filter' },
    };
    const store = configureStore({
        reducer: { cameras: createCamerasReducer({ isServerState: (_a): _a is never => false, isServerGone: () => false, isRecordingStopped: () => false }, host.storageKeys) },
        middleware: getDefault => getDefault({ thunk: { extraArgument: { cameras: host } } }),
    });
    await (store.dispatch as CamerasDispatch)(detectCameras(USER_DETECT));
    return selectError(store.getState());
}

test('a refused detect stores the detail of the JSON body of the server', async () => {
    for (const status of [409, 500]) {
        const error = await errorAfterDetect({ ok: false, status, statusText: 'Refused', json: async () => ({ detail: 'A camera check runs' }) });
        assert.equal(error, 'Failed to detect cameras: A camera check runs', `status ${status}`);
    }
    const fastApi = await errorAfterDetect({ ok: false, status: 422, statusText: 'Unprocessable Entity', json: async () => ({ detail: [{ msg: 'bad query' }] }) });
    assert.equal(fastApi, 'Failed to detect cameras: bad query', 'a FastAPI 422 list');
});

test('a refused detect with a body that is not JSON stores the status text', async () => {
    const error = await errorAfterDetect({ ok: false, status: 502, statusText: 'Bad Gateway', json: async () => { throw new SyntaxError('not JSON'); } });
    assert.equal(error, 'Failed to detect cameras: Bad Gateway');
});

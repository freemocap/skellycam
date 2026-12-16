import type { CamerasHost } from '@skellycam/cameras';
import { backendFetch } from '@/services/electron-ipc/backend-fetch';
import { serverUrls } from '@/services/server/server-helpers/server-urls';
import { useServer } from '@/services/server/ServerContextProvider';
import { useRecordingGuard } from '@/components/RecordingGuardProvider';
import type { RootState } from './types';

const post = (body: unknown) => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

/** What SkellyCam gives the camera module (specs/shared-packages.md 7). Import it only through the store: the two
 * providers import the store, so a first import of this file would run store.ts before this object exists. */
export const camerasHost: CamerasHost = {
    server: {
        detect: (query, request) => backendFetch(serverUrls.endpoints.detectCameras + query, post(request)),
        apply: (body, signal) => backendFetch(serverUrls.endpoints.camerasConnectOrUpdate, { ...post(body), signal }),
        searchExposure: cameraIds => backendFetch(serverUrls.endpoints.exposureAuto, post(cameraIds ? { camera_ids: cameraIds } : null)),
        closeAll: () => backendFetch(serverUrls.endpoints.closeAll, { method: 'DELETE' }),
    },
    live: (root: RootState) => ({
        cameraGroups: root.connection.cameraGroups, isRecording: root.recording.isRecording, serverPid: root.connection.serverPid,
    }),
    usePreview: () => {
        const { setTile, getTileTimings, connectedCameraIds, gridCameraIds, isConnected } = useServer();
        return { setTile, tileTimings: getTileTimings, connectedCameraIds, gridCameraIds, isConnected };
    },
    useGuard: () => useRecordingGuard(),
    storageKeys: { settings: 'skellycam-camera-settings', filterVirtual: 'skellycam-filter-virtual-cameras' },
};

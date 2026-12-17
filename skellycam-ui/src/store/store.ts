import {configureStore} from "@reduxjs/toolkit";
import {createCamerasReducer, startCameraListeners} from "@skellycam/cameras";
import type {CamerasDispatch, CamerasMatchers, CamerasRoot} from "@skellycam/cameras";
import {recordingSlice} from "./slices/recording/recording-slice";
import {connectionSlice, serverDisconnected, serverStateReceived} from "./slices/connection/connection-slice";
import {stopRecording} from "./slices/recording/recording-thunks";
import {themeSlice} from "./slices/theme/theme-slice";
import {videosSlice} from "./slices/videos/videos-slice";
import {settingsSlice} from "./slices/settings/settings-slice";
import {listener} from "./listener";
import {camerasHost} from "./cameras-host";

// typed here: the type of stopRecording comes from the type of this store
const camerasMatchers: CamerasMatchers = {
    isServerState: serverStateReceived.match, isServerGone: serverDisconnected.match, isRecordingStopped: stopRecording.fulfilled.match,
};

export const store = configureStore({
    reducer: {
        cameras: createCamerasReducer(camerasMatchers, camerasHost.storageKeys),
        recording: recordingSlice.reducer,
        connection: connectionSlice.reducer,
        theme: themeSlice.reducer,
        videos: videosSlice.reducer,
        settings: settingsSlice.reducer,
    },
    middleware: getDefaultMiddleware => getDefaultMiddleware({thunk: {extraArgument: {cameras: camerasHost}}}).prepend(listener.middleware),
});
startCameraListeners(listener.startListening.withTypes<CamerasRoot, CamerasDispatch>());

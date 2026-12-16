import {createListenerMiddleware} from '@reduxjs/toolkit';

/** The one listener middleware of the store: the stored camera settings and the requests of the camera list. */
export const listener = createListenerMiddleware();

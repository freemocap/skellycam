import {createListenerMiddleware} from '@reduxjs/toolkit';
import type {AppDispatch, RootState} from './types';

/** The one listener middleware of the store: the stored camera settings and the requests of the camera list. */
export const listener = createListenerMiddleware();
export const startAppListening = listener.startListening.withTypes<RootState, AppDispatch>();

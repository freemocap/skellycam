/** The pop-up glue of an unchecked camera model (specs/certify.md 22.4 item 6, 22.6). */

/** An unchecked camera model of a refusal of the gate. The module declares its own model types, so that it imports
 * nothing of the certify screens (specs/shared-packages.md 7, "The gate"); the host passes the models between them. */
export interface UncheckedModel {device: string; product?: string | null; name?: string; camera_ids?: string[]}
/** A model of the answer "Not now". */
export type NotNowModel = {device: string; product: string | null};

/** The error code of a refusal of the gate; the HTTP code `409` would send a tick again (camera-requests.md 1.8). */
export const CAMERA_UNCHECKED = 'camera-unchecked';
/** The window event that opens the pop-up (`UncheckedCameraPrompt`). */
export const CAMERA_UNCHECKED_EVENT = 'camera-unchecked';

export interface CameraUncheckedDetail {models: UncheckedModel[]}

/** The models of a 409 `camera-unchecked` of the gate (certify.md 2.5.1 item 4), else null. */
export function uncheckedRefusal(status: number, body: unknown): UncheckedModel[] | null {
    const detail = (body as {detail?: {code?: unknown; models?: unknown}} | null)?.detail;
    return status === 409 && detail?.code === CAMERA_UNCHECKED && Array.isArray(detail.models) && detail.models.length
        ? detail.models as UncheckedModel[] : null;
}

/** The request with the answer "Not now" for these models (2.5.1 item 5); with no model, the request unchanged. */
export function withNotNow<T extends object>(request: T, models: readonly NotNowModel[]): T {
    return models.length ? {...request, unchecked: 'not-now', not_now_models: [...models]} : request;
}

/** The detail of the event for an error of the apply thunk, only for a request that is still current: the late
 * answer of a request from before a close or a lost server opens no pop-up. */
export function uncheckedEventDetail(error: unknown, current: boolean): CameraUncheckedDetail | null {
    const models = (error as {models?: UncheckedModel[]} | null)?.models;
    return current && models?.length ? {models} : null;
}

/** The pop-up of the prompt: one mount (a new `key`) for each refusal. */
export type PromptState = {models: UncheckedModel[]; key: number} | null;

export const promptAfterEvent = (previous: PromptState, models: UncheckedModel[]): {models: UncheckedModel[]; key: number} =>
    ({models, key: (previous?.key ?? 0) + 1});

export const promptClosed = (previous: PromptState): PromptState => previous && {...previous, models: []};

/** The turn-on of an answer: a new Connect of each selected camera with the current settings, never a saved body. */
export const turnOnRequest = (notNowModels: NotNowModel[]): {kind: 'connect'; notNowModels: NotNowModel[]} =>
    ({kind: 'connect', notNowModels});

/**
 * The logic of the pop-up of an unchecked camera model (ADR-E9BT). The server's 409
 * `camera-unchecked` opens the pop-up with its models. "Not now" turns the cameras on at once with these models.
 * "Check now" runs only the camera part of the start check for the unchecked models of the server state, follows the
 * run in the state, and at its end turns the cameras on, or says why it does not. Everything comes from the current
 * server state and the answer to this pop-up's own request: a new server identity ends the pop-up, and a late end of the
 * old run turns on nothing.
 */
import type {CertifyTexts} from './texts.ts';
import type {CertifyState, StartCheckResult, UncheckedModel} from './types.ts';

/** The `not_now_models` item of a model: its USB id and its product text. */
export type NotNowModel = {device: string; product: string | null};

export const notNowModel = ({device, product}: UncheckedModel): NotNowModel => ({device, product: product ?? null});

const sameModel = (a: UncheckedModel, b: UncheckedModel) => a.device === b.device && (a.product ?? null) === (b.product ?? null);

/** The labels that "Check now" sends: one camera of each unchecked model of the server state (no plan request). */
export const checkNowLabels = (certification: CertifyState | null): string[] =>
    (certification?.unchecked_cameras ?? []).map(camera => camera.label);

/** A model of the pop-up is still unchecked in the server state (a cancelled check can still write a row). */
export const stillUnchecked = (certification: CertifyState | null, models: readonly UncheckedModel[]): boolean =>
    models.some(model => (certification?.unchecked_cameras ?? []).some(camera => sameModel(camera, model)));

/** "A and B", "A, B and C". */
export const nameList = (names: readonly string[]): string =>
    names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;

export const modelNames = (models: readonly UncheckedModel[]): string =>
    nameList([...new Set(models.map(model => model.name || model.device))]);

export type CheckNowEnd =
    /** The check ended (pass or fail: the row exists): turn the cameras on and close. */
    | {kind: 'turn-on'}
    /** The check ended and left a camera wedged: turn the other cameras on, and keep the pop-up with the text. */
    | {kind: 'hung'; text: string}
    /** The check stopped before it ended: the server holds the cameras of the checked models; no turn-on. */
    | {kind: 'stopped-badly'; text: string}
    /** A cancel: no turn-on; the buttons follow the server's unchecked list. */
    | {kind: 'cancelled'; text: string};

/** How a camera-only check ended, from `camera_results` (ADR-E9BT). A crash or an error of the whole check, or a raise
 * of the camera part, stopped it badly. A wedged camera has a `label`: two of one model give the text of the model. */
export function checkNowEnd(results: readonly StartCheckResult[], models: readonly UncheckedModel[], texts: CertifyTexts): CheckNowEnd {
    const words = texts.uncheckedCamera;
    const row = results.find(result => result.package !== undefined);
    if (!row || row.result === 'error') return {kind: 'stopped-badly', text: words.stoppedBadly(modelNames(models))};
    if (row.result === 'not-run' && row.reason === 'cancelled') return {kind: 'cancelled', text: words.cancelled};
    const byModel = new Map<string, string[]>();
    for (const camera of row.cameras ?? []) {
        if (!camera.label) continue;
        const model = camera.label.replace(/\.\d+$/, '');  // cam.<backend>.<model>.<n>: the cameras of one model
        byModel.set(model, [...byModel.get(model) ?? [], camera.name]);
    }
    if (!byModel.size) return {kind: 'turn-on'};
    return {kind: 'hung', text: [...byModel.values()].map(names => names.length > 1 ? words.hungModel(names[0]) : words.hung(names[0])).join(' ')};
}

export type CheckNowPhase =
    | {kind: 'ask'; refusal?: string}
    | {kind: 'starting'}
    | {kind: 'running'; seen: boolean}
    | {kind: 'ended'; end: CheckNowEnd}
    | {kind: 'closed'};

/**
 * One pop-up's flow. `observe` takes each new server state; `checkNow` and `notNow` are the person's answers. `turnOn`
 * is called at most once for each answer, and never after the server identity changed.
 */
export interface CheckNowOptions {
    serverKey: string;
    models: readonly UncheckedModel[];
    texts: CertifyTexts;
    start: (labels: string[]) => Promise<{code?: string; text: string} | null>;
    turnOn: (notNowModels: NotNowModel[]) => void;
    changed?: () => void;
}

export class CheckNowFlow {
    phase: CheckNowPhase = {kind: 'ask'};
    private readonly options: CheckNowOptions;

    constructor(options: CheckNowOptions) {
        this.options = options;
    }

    private set(phase: CheckNowPhase): void {
        this.phase = phase;
        this.options.changed?.();
    }

    notNow(): void {
        if (this.phase.kind === 'closed') return;
        this.options.turnOn(this.options.models.map(notNowModel));
        this.set({kind: 'closed'});
    }

    /** "Turn cameras on" after a cancel that left no model of the pop-up unchecked. */
    turnOnNow(): void {
        if (this.phase.kind === 'closed') return;
        this.options.turnOn([]);
        this.set({kind: 'closed'});
    }

    close(): void {
        this.set({kind: 'closed'});
    }

    async checkNow(certification: CertifyState | null): Promise<void> {
        if (this.phase.kind !== 'ask' && this.phase.kind !== 'ended') return;
        this.set({kind: 'starting'});
        const refusal = await this.options.start(checkNowLabels(certification))
            .catch(error => ({text: String(error)}));
        if ((this.phase as CheckNowPhase).kind !== 'starting') return;  // closed meanwhile
        this.set(refusal ? {kind: 'ask', refusal: refusal.text} : {kind: 'running', seen: false});
    }

    observe(certification: CertifyState | null, serverKey: string): void {
        if (this.phase.kind === 'closed') return;
        if (serverKey !== this.options.serverKey) {  // a lost or new server: the pop-up closes and sends nothing
            this.set({kind: 'closed'});
            return;
        }
        if (this.phase.kind !== 'running') return;
        const run = certification?.run;
        if (run?.cameras_only) {
            if (!this.phase.seen) this.set({kind: 'running', seen: true});
            return;
        }
        // shortcut: a run that starts and ends between two states is not seen and the pop-up waits; the spawn of the
        // check alone takes seconds, and the state comes every 0.5 s.
        if (!this.phase.seen || run) return;
        const end = checkNowEnd(certification?.camera_results ?? [], this.options.models, this.options.texts);
        if (end.kind === 'turn-on' || end.kind === 'hung') this.options.turnOn([]);
        this.set(end.kind === 'turn-on' ? {kind: 'closed'} : {kind: 'ended', end});
    }
}

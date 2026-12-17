/**
 * The wire types that the certify screens read, written by hand: the shared part of the server's `certification`
 * object and the bodies of the `/certify` routes. A null value is left out of the CBOR map, so a nullable field of the
 * state is optional here. freemocap checks these types against its generated client types at compile time
 * (`src/components/certification/certify-app-values.tsx`), so a change of the server fails `tsc` there.
 */

/** `label`: the certify label of a camera that the check left wedged. */
export interface StartCheckCamera {name: string; reason?: string; label?: string}

/** How one package's part of the last start check or full benchmark ended. */
export interface StartCheckResult {
    package?: string;
    result: string;
    reason?: string;
    reported_only?: string[];
    camera_outcome?: string;
    cameras?: StartCheckCamera[];
}

/** One item of a run, for example one EP on one GPU. A start check and a full benchmark have none. */
export interface CertificationPair {execution_provider: string; device_key?: string}

/** One row of a full benchmark's progress; `state` is waiting, running, partly-done or done. */
export interface FullRunRow {
    name: string;
    package: string;
    execution_provider?: string;
    device_key?: string;
    state: string;
    result?: string;
    reason?: string;
}

export interface CertificationRun {
    level: string;
    items: CertificationPair[];
    state: string;
    done: number;
    total?: number;
    seconds_estimate?: number;
    package?: string;
    rows?: FullRunRow[];
    heartbeat?: number;
    /** Only the camera part runs ("Check now" of an unchecked camera model). */
    cameras_only?: boolean;
}

/** A detected camera model that no certify row covers on this system (skellycam's `unchecked_models()`). */
export interface UncheckedCamera {
    device: string;
    product?: string;
    name: string;
    label: string;
    camera_ids: string[];
    /** The person answered "Not now" for it in this server session. */
    not_now: boolean;
}

/** A model of the 409 `camera-unchecked`, and the item of `not_now_models` (with `device` and `product` only). */
export interface UncheckedModel {device: string; product?: string | null; name?: string; camera_ids?: string[]}

export interface PendingReport {report_id: string; has_failure: boolean}

/** The shared part of the server's `certification` object; an app can send more fields. */
export interface CertifyState {
    host: {name: string; os: string};
    run?: CertificationRun;
    start_required?: boolean;
    start_results?: StartCheckResult[];
    full_results?: StartCheckResult[];
    full_rows?: FullRunRow[];
    unchecked_cameras?: UncheckedCamera[];
    /** How the last camera-only check ("Check now") of this server session ended. */
    camera_results?: StartCheckResult[];
    /** The reporting switch: false hides the full benchmark and each hand-in and issue form option. */
    reporting_enabled?: boolean;
    gpu_held_by: {kind: string; id: string}[];
    pending_reports: PendingReport[];
}

/** One package's plan, as `GET /certify/start_check/plan` and `/full_benchmark/plan` give it. */
export interface PackagePlan {
    package: string;
    seconds_estimate: number;
    downloads: {[key: string]: unknown}[];
    system_changes: string[];
    checks: string[];
    total: number;
    risks: string[];
    /** skellycam: each detected camera model with no certify row on this system. */
    unchecked?: {label: string; name: string}[];
}

export interface RelayError {status: number | null; error: string; retry: boolean; detail: string | null}

export interface HandInReport {
    report_id: string;
    kind: string | null;
    created_utc: string | null;
    has_failure: boolean;
    evidence_valid: boolean;
    state: 'pending' | 'opened' | 'covered';
    reference: string | null;
    package: string;
    incomplete: boolean;
}

export interface OutboxEntry {
    sha256: string;
    file_name: string;
    report_ids: string[];
    failed_attempts: number;
    last_error: RelayError | null;
    retry_pending: boolean;
    offer_issue_form: boolean;
}

export interface HandInList {relay_enabled: boolean; reports: HandInReport[]; outbox: OutboxEntry[]}

export interface LeftOutReport {report_id: string; code: 'privacy-rule' | 'private-data'; rule: number | null; detail: string}

export interface ReportFile {
    file_name: string;
    sha256: string;
    size_bytes: number;
    fits_relay: boolean;
    content: string;
    left_out: LeftOutReport[];
}

export interface SendOutcome {
    state: 'covered' | 'kept' | 'refused';
    issue_url: string | null;
    issue_number: number | null;
    duplicate: boolean;
    error: RelayError | null;
    offer_issue_form: boolean;
}

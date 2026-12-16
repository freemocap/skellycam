// The reopen after an unplug (specs/camera-requests.md 1.8) [U Q1705, Q1708] [ADR-J3FH]: a ticked camera of the group
// that a detection no longer lists keeps its row, and when a later detection lists the same device again, one
// "Update Cameras" of it goes. This is the one exception to "a rescan never opens a camera" (Q1078).

/** The wait after the detection that lists the camera again, before the reopen (item 2). */
export const REOPEN_WAIT_MS = 1000;
/** A camera lost again sooner than this after an automatic reopen gets no more automatic reopen (item 5). */
export const REOPEN_STABLE_MS = 60_000;

export interface ReopenRow {
    id: string;
    selected: boolean;
    inGroup?: boolean;
    connectionStatus: string;
    deviceInfo: { vendorId?: string; productId?: string };
}

export interface ReopenBook {
    gone: Record<string, ReopenRow['deviceInfo']>;  // ticked cameras of the group that the last detection did not list
    due: Record<string, number>;                     // the time of the detection that listed it again
    done: Record<string, { at: number; up: boolean; lostAt?: number }>;  // the last automatic reopen: did it stream, and when was it lost
}

export const emptyReopen = (): ReopenBook => ({ gone: {}, due: {}, done: {} });

const failed = (row: ReopenRow) => row.connectionStatus === 'error';

/** The rows that a detection keeps although it does not list them: each ticked camera of the group (item 1). */
export function keptAfterDetect<T extends ReopenRow>(rows: T[], detectedIds: Set<string>): T[] {
    return rows.filter(row => row.selected && row.inGroup && !detectedIds.has(row.id));
}

/** Item 3: the same `camera_id`, and the same vendor and product IDs where both rows have them. */
function sameDevice(was: ReopenRow['deviceInfo'], now: ReopenRow['deviceInfo']): boolean {
    const same = (a?: string, b?: string) => a === undefined || b === undefined || a === b;
    return same(was.vendorId, now.vendorId) && same(was.productId, now.productId);
}

/** Item 5: no automatic reopen yet, or the last one streamed and was lost 60 s or more after it. */
const allowed = (done?: ReopenBook['done'][string]) =>
    !done || (done.lostAt !== undefined && done.lostAt - done.at >= REOPEN_STABLE_MS);

/** The book after a detection: `rows`, the list before it; `detected`, its rows. */
export function reopenAfterDetect(book: ReopenBook, rows: ReopenRow[], detected: ReopenRow[], now: number): ReopenBook {
    const listed = new Map(detected.map(row => [row.id, row]));
    const gone = { ...book.gone }, due = { ...book.due };
    for (const row of rows.filter(row => row.selected && row.inGroup)) {
        const found = listed.get(row.id);
        if (!found) {
            gone[row.id] ??= row.deviceInfo;
            delete due[row.id];
        } else if (row.id in gone) {
            if (failed(row) && sameDevice(gone[row.id], found.deviceInfo) && allowed(book.done[row.id])) due[row.id] = now;
            delete gone[row.id];
        }
    }
    return { ...book, gone, due };
}

/** A Retry or "Update Cameras" of the user: an act of the user allows the automatic reopen again (item 5). */
export function reopenAfterUserRetry(book: ReopenBook, ids: string[]): ReopenBook {
    const done = { ...book.done };
    ids.forEach(id => { delete done[id]; });
    return { ...book, done };
}

/**
 * After each action: the cameras whose reopen goes now, and in how many ms the next reopen is due (null: none waits).
 * `blocked`: a recording, an apply or a detection runs, or a 409 waits for the live state; the reopen then waits
 * (item 4). An untick, a camera that streams again (another client) and a camera not listed end it (items 6, 7).
 */
export function reopenStep(book: ReopenBook, rows: ReopenRow[], now: number, blocked: boolean):
    { book: ReopenBook; send: string[]; wakeIn: number | null } {
    const byId = new Map(rows.map(row => [row.id, row]));
    const gone = { ...book.gone }, due = { ...book.due }, done = { ...book.done };
    for (const id of Object.keys(gone)) if (!byId.get(id)?.selected) delete gone[id];
    for (const [id, entry] of Object.entries(done)) {
        const row = byId.get(id);
        if (!row?.selected) delete done[id];  // an untick is an act of the user
        else if (entry.lostAt !== undefined) continue;
        else if (!failed(row)) done[id] = { at: entry.at, up: true };
        else if (entry.up) done[id] = { ...entry, lostAt: now };
    }
    const send: string[] = [];
    let wakeIn: number | null = null;
    for (const [id, since] of Object.entries(due)) {
        const row = byId.get(id);
        if (!row?.selected || !row.inGroup || !failed(row) || id in gone) {
            delete due[id];
        } else if (!blocked) {
            const left = since + REOPEN_WAIT_MS - now;
            if (left <= 0) {
                send.push(id);
                delete due[id];
                done[id] = { at: now, up: false };
            } else {
                wakeIn = Math.min(wakeIn ?? left, left);
            }
        }
    }
    return { book: { gone, due, done }, send, wakeIn };
}

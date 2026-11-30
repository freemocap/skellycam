// The rules of the recently opened folders (specs/player.md 5.10; ADR-8J08, ADR-FHP6): the list, its file, and
// the check at a click. Node only, so the unit tests load it with no Electron.
import {mkdir, readFile, realpath, rename, stat, writeFile} from 'node:fs/promises';
import path from 'node:path';

export const RECENT_FILE = 'recent-take-folders.json';
const MAX = 5;
const FILE_LIMIT = 1024 * 1024;
const PATH_LIMIT = 32_767;

/** The same path: case ignored on Windows (5.3). */
export const same = (a: string, b: string) => (process.platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b);

/** An item that the file may hold: an absolute path that is not UNC or a device path, with no NUL. */
const valid = (p: unknown): p is string =>
    typeof p === 'string' && p !== '' && p.length <= PATH_LIMIT && !p.includes('\0') && path.isAbsolute(p) && !/^[\\/]{2}/.test(p);

/** The list after a pick or an open of `real`: at the top, once, 5 at most. A path that is not valid adds nothing. */
export function addRecent(list: readonly string[], real: string): string[] {
    if (!valid(real)) return [...list];
    return [real, ...list.filter(p => !same(p, real))].slice(0, MAX);
}

/** The list of the text of the file. Untrusted input: each wrong file is an empty list, each wrong item is left out. */
export function parseRecent(text: string): string[] {
    let data: unknown;
    try {
        data = JSON.parse(text);
    } catch {
        return [];
    }
    if (data === null || typeof data !== 'object') return [];
    const {version, folders} = data as {version?: unknown; folders?: unknown};
    if (version !== 1 || !Array.isArray(folders)) return [];
    const out: string[] = [];
    for (const p of folders) if (valid(p) && !out.some(q => same(q, p))) out.push(p);
    return out.slice(0, MAX);
}

export const recentText = (list: readonly string[]) => JSON.stringify({version: 1, folders: list}, null, 2) + '\n';

/** The list of the file; a missing, unreadable, too large or not regular file (a FIFO would block the read) gives an empty list. */
export async function readRecent(file: string): Promise<string[]> {
    try {
        const st = await stat(file);
        if (!st.isFile() || st.size > FILE_LIMIT) return [];
        return parseRecent(await readFile(file, 'utf8'));
    } catch {
        return [];
    }
}

/** A folder where Linux and macOS mount a removable drive: directly below /Volumes, /mnt or /media, or directly below
 * /media/<name> or /run/media/<name> (5.10, ADR-FHP6). */
export const isMountFolder = (p: string) => /^\/(Volumes|mnt|media)\/[^/]+$|^\/(run\/)?media\/[^/]+\/[^/]+$/.test(p);

/** The file system calls of the check; the tests give a double to inject errors (5.10, ADR-4DP0). */
export interface FsCalls {
    realpath(p: string): Promise<string>;
    stat(p: string): Promise<{isDirectory(): boolean}>;
}
const realFs: FsCalls = {realpath, stat};
// only these codes mean that a folder does not exist; each other error keeps the entry (Q1001)
const missing = (e: unknown) => ['ENOENT', 'ENOTDIR'].includes((e as {code?: unknown} | null)?.code as string);
type Failure = 'gone' | 'offline' | 'blocked' | 'unreadable';

/** Why realpath of an entry failed (5.10): stat reads each folder of the path from the root down. ENOENT/ENOTDIR on the
 * Windows drive root or on a mount folder of Linux and macOS is a drive that is not connected (Q987, Q1000,
 * Q1004); each other error on the Windows drive root is "drive cannot be read" (Q1007); ENOENT/ENOTDIR on another
 * folder is missing; each other error is "cannot open" (Q1001). When each
 * folder reads, the folder itself included, it exists: "cannot open", whatever the realpath error (5.10). */
async function whyFailed(entry: string, fs: FsCalls): Promise<Failure> {
    const root = path.parse(entry).root;
    let p = root;
    for (const part of ['', ...entry.slice(root.length).split(/[\\/]/).filter(Boolean)]) {
        p = part ? path.join(p, part) : p;
        const err = await fs.stat(p).then(() => null, (e: unknown) => e ?? new Error('stat failed'));
        if (!err) continue;
        // a Windows drive root that exists but cannot be read: an empty reader, a locked drive, no access (Q1007)
        if (!missing(err)) return process.platform === 'win32' && p === root ? 'unreadable' : 'blocked';
        // a Windows drive root that is not there (Q1004), or a mount folder of Linux and macOS (Q1000)
        return (process.platform === 'win32' ? p === root : isMountFolder(p)) ? 'offline' : 'gone';
    }
    return 'blocked';
}

/** The check at a click (Q965): `asked` must be an entry, and the stored path must still be the real path of a
 * folder. A failure is "gone" (missing), "offline" (drive not connected) or "blocked" (cannot open, Q1001). */
export async function checkRecent(list: readonly string[], asked: unknown, fs: FsCalls = realFs):
    Promise<{ok: true; folder: string} | {ok: false; reason: 'not listed' | Failure}> {
    const entry = typeof asked === 'string' ? list.find(p => same(p, asked)) : undefined;
    if (entry === undefined) return {ok: false, reason: 'not listed'};
    let real: string;
    try {
        real = await fs.realpath(entry);
    } catch {
        return {ok: false, reason: await whyFailed(entry, fs)};
    }
    // a link put in its place, or a file: no longer the folder that the user picked (Q985)
    if (!same(real, entry)) return {ok: false, reason: 'gone'};
    try {
        if ((await fs.stat(real)).isDirectory()) return {ok: true, folder: entry};
        return {ok: false, reason: 'gone'};
    } catch (e) {
        return {ok: false, reason: missing(e) ? 'gone' : 'blocked'};
    }
}

/** The folder that the player dialog opens at: the top entry; with an empty list, the recordings folder when it
 * is a folder, else the home folder. Never undefined: Windows would open its own last folder of the program. */
export async function dialogFolder(list: readonly string[], recordingsFolder: string, home: string): Promise<string> {
    if (list.length > 0) return list[0];
    return (await stat(recordingsFolder).then(st => st.isDirectory(), () => false)) ? recordingsFolder : home;
}

/** The list of the main process and its file (5.10). The writes run one after the other; a failed write keeps
 * the list in memory. */
export async function recentStore(file: string, fs: FsCalls = realFs) {
    let recent = await readRecent(file);
    // the picks of the player dialog of this run, saved only when a take opens from them (Q988)
    let pending: {raw: string; real: string}[] = [];
    let saving = Promise.resolve();
    const set = (list: string[]) => {
        recent = list;
        const text = recentText(list);
        saving = saving.then(async () => {
            await mkdir(path.dirname(file), {recursive: true});
            await writeFile(`${file}.tmp`, text);
            await rename(`${file}.tmp`, file);
        }).catch(() => console.error('the recently opened folders were not saved'));
        return saving;
    };
    return {
        list: (): readonly string[] => recent,
        /** A pick of the player dialog: `raw` as the dialog gave it, `real` its real path. */
        pend: (raw: string, real: string) => {
            pending = [{raw, real}, ...pending.filter(p => !same(p.real, real))];
        },
        /** The open of the dialog pick `asked` ended (Q988): the pending pick with that dialog or real path ends, and
         * when a take opened (`opened`) it is saved and the call gives true. */
        async played(asked: unknown, opened: unknown = true): Promise<boolean> {
            const pick = typeof asked === 'string' ? pending.find(p => same(p.raw, asked) || same(p.real, asked)) : undefined;
            if (!pick) return false;
            pending = pending.filter(p => p !== pick);
            if (opened !== true) return false;
            await set(addRecent(recent, pick.real));
            return true;
        },
        /** "Clear list": the list, the file and the pending picks. */
        clear: () => {
            pending = [];
            return set([]);
        },
        /** A click: `onOpen` gets the stored path, the entry moves to the top. Fails with "folder not allowed" for a
         * path that is no entry, also one that a clear removed during the check, with "drive not connected",
         * "drive cannot be read" and "folder cannot be opened" (the entry stays and nothing is written, Q987, Q1007,
         * Q1001) and with "folder gone". */
        async open(asked: unknown, onOpen: (folder: string) => void): Promise<string> {
            const check = await checkRecent(recent, asked, fs);
            if (!check.ok && check.reason === 'offline') throw new Error('drive not connected');
            if (!check.ok && check.reason === 'blocked') throw new Error('folder cannot be opened');
            if (!check.ok && check.reason === 'unreadable') throw new Error('drive cannot be read');
            if (!check.ok && check.reason === 'gone') {
                await set(recent.filter(p => !same(p, asked as string)));
                throw new Error('folder gone');
            }
            if (!check.ok || !recent.some(p => same(p, check.folder))) throw new Error('folder not allowed');
            onOpen(check.folder);
            await set(addRecent(recent, check.folder));
            return check.folder;
        },
    };
}

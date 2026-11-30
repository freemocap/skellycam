// Unit tests of the recently opened folders (specs/player.md 5.10; ADR-8J08, ADR-MA1J, ADR-FHP6): T-PLAY-87, T-PLAY-88,
// T-PLAY-90, T-PLAY-91 and T-PLAY-93 to T-PLAY-96.
import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {RECENT_FILE, addRecent, checkRecent, dialogFolder, isMountFolder, parseRecent, readRecent, recentStore, recentText} from '../../main/recent-folders.ts';

const win = process.platform === 'win32';
const abs = (name: string) => path.resolve(os.tmpdir(), 'recent-test', name);
const fileOf = (folders: unknown, version: unknown = 1) => JSON.stringify({version, folders});

/** A temporary folder by its real path, as a pick stores it. `realpathSync.native`, as the product's
 * `fs.promises.realpath`: the JS `realpathSync` keeps an 8.3 short name (`RUNNER~1` on a CI runner) and the case. */
function tempDir(t: {after(fn: () => void): void}): string {
    const dir = realpathSync.native(mkdtempSync(path.join(os.tmpdir(), 'skellycam-recent-')));
    t.after(() => rmSync(dir, {recursive: true, force: true}));
    return dir;
}

test('T-PLAY-87 the list: most recent first, a repeat to the top, 5 at most, only valid paths', () => {
    const [a, b] = [abs('A'), abs('B')];
    assert.equal(RECENT_FILE, 'recent-take-folders.json');
    assert.deepEqual(addRecent([], a), [a]);
    assert.deepEqual(addRecent([a], b), [b, a]);
    assert.deepEqual(addRecent([b, a], a), [a, b], 'a repeat pick moves to the top');
    let list: string[] = [];
    for (const n of ['1', '2', '3', '4', '5', '6']) list = addRecent(list, abs(n));
    assert.deepEqual(list, ['6', '5', '4', '3', '2'].map(abs), 'the sixth pick drops the first');
    const upper = addRecent([a], a.toUpperCase());
    assert.deepEqual(upper, win ? [a.toUpperCase()] : [a.toUpperCase(), a], 'another case is the same entry on Windows only');
    assert.deepEqual(addRecent([a], 'relative/take'), [a], 'a relative pick adds no entry');
    assert.deepEqual(addRecent([a], '\\\\host\\share\\take'), [a], 'a UNC pick adds no entry');
    assert.deepEqual(addRecent([a], '//host/share/take'), [a]);
});

test('T-PLAY-87 the file text: version 1, a 2-space indent, a final LF; it reads back', () => {
    const list = [abs('B'), abs('A')];
    assert.equal(recentText(list), `{\n  "version": 1,\n  "folders": [\n    ${list.map(p => JSON.stringify(p)).join(',\n    ')}\n  ]\n}\n`);
    assert.equal(recentText([]), '{\n  "version": 1,\n  "folders": []\n}\n', 'the file of a cleared list');
    assert.deepEqual(parseRecent(recentText(list)), list);
    assert.deepEqual(parseRecent(recentText([])), []);
});

test('T-PLAY-87 the read of a wrong file gives an empty list', () => {
    const a = abs('A');
    for (const [why, text] of [
        ['not JSON', '{"version": 1, "folders": ['],
        ['empty', ''],
        ['an array', JSON.stringify([a])],
        ['null', 'null'],
        ['a string', JSON.stringify(a)],
        ['version 2', fileOf([a], 2)],
        ['version "1"', fileOf([a], '1')],
        ['no version', JSON.stringify({folders: [a]})],
        ['folders not an array', fileOf({0: a})],
        ['no folders', JSON.stringify({version: 1})],
    ] as const) assert.deepEqual(parseRecent(text), [], why);
});

test('T-PLAY-87 the read leaves out each wrong item, and keeps the first 5', () => {
    const [a, b] = [abs('A'), abs('B')];
    const wrong = [3, null, true, {path: a}, [a], '', 'x'.repeat(10), `${a}\u0000x`, 'relative/take', '.\\take',
        '\\\\host\\share\\take', '//host/share/take', '\\\\?\\C:\\take', '\\\\.\\C:\\take',
        path.resolve(os.tmpdir(), 'x'.repeat(32_768))];
    assert.deepEqual(parseRecent(fileOf([...wrong, a, b])), [a, b]);
    assert.deepEqual(parseRecent(fileOf([a, b, win ? a.toUpperCase() : a])), [a, b], 'a repeat is left out');
    const seven = ['1', '2', '3', '4', '5', '6', '7'].map(abs);
    assert.deepEqual(parseRecent(fileOf(seven)), seven.slice(0, 5));
    assert.deepEqual(parseRecent(fileOf([...wrong.slice(0, 4), ...seven])), seven.slice(0, 5), 'wrong items do not count');
});

test('T-PLAY-87 the file: missing, larger than 1 MiB, or valid', async t => {
    const dir = tempDir(t);
    const file = path.join(dir, RECENT_FILE);
    assert.deepEqual(await readRecent(file), [], 'no file');
    const a = abs('A');
    writeFileSync(file, recentText([a]));
    assert.deepEqual(await readRecent(file), [a]);
    // valid JSON, but past the limit
    writeFileSync(file, recentText([a]).replace('{', '{' + ' '.repeat(1024 * 1024)));
    assert.deepEqual(await readRecent(file), [], 'a file larger than 1 MiB');
    rmSync(file);
    mkdirSync(file);
    assert.deepEqual(await readRecent(file), [], 'a folder in place of the file');
});

test('T-PLAY-87 a FIFO in place of the file gives an empty list and does not block', {skip: win ? 'no FIFO on Windows' : false}, async t => {
    const file = path.join(tempDir(t), RECENT_FILE);
    execFileSync('mkfifo', [file]);
    const result = await Promise.race([readRecent(file), new Promise(resolve => setTimeout(() => resolve('blocked'), 2000))]);
    assert.deepEqual(result, []);
});

test('T-PLAY-88 the check at the click: a listed real folder passes with its stored path', async t => {
    const dir = tempDir(t);
    const a = path.join(dir, 'take_a');
    mkdirSync(a);
    assert.deepEqual(await checkRecent([a], a), {ok: true, folder: a});
    assert.deepEqual(await checkRecent([a], path.join(dir, 'take_b')), {ok: false, reason: 'not listed'});
    assert.deepEqual(await checkRecent([a], 7), {ok: false, reason: 'not listed'});
    assert.deepEqual(await checkRecent([], a), {ok: false, reason: 'not listed'});
    assert.deepEqual(await checkRecent([a], a.toUpperCase()), win ? {ok: true, folder: a} : {ok: false, reason: 'not listed'},
        'another case finds the stored entry on Windows only');
});

/** The 8.3 short form of a path (Windows), or the path itself when the volume makes no short names. */
const shortOf = (p: string) =>
    spawnSync('cmd', ['/d', '/s', '/c', `"for %I in ("${p}") do @echo %~sI"`], {encoding: 'utf8', windowsVerbatimArguments: true}).stdout.trim();

test('T-PLAY-88 an entry in the 8.3 short form is not a real path: gone (Windows)', {skip: win ? false : 'no 8.3 names'}, async t => {
    const a = path.join(tempDir(t), 'long_folder_name_a');
    mkdirSync(a);
    const short = shortOf(a);
    if (short.toLowerCase() === a.toLowerCase()) return t.skip('this volume makes no 8.3 names');
    assert.equal(realpathSync.native(short), a, 'the real path is the long form');
    assert.deepEqual(await checkRecent([a], a), {ok: true, folder: a});
    assert.deepEqual(await checkRecent([short], short), {ok: false, reason: 'gone'});
});

test('T-PLAY-88 the check at the click: deleted, replaced by a link, a file, a link path are gone', async t => {
    const dir = tempDir(t);
    const linkKind = win ? 'junction' : 'dir';
    const a = path.join(dir, 'take_a');
    const other = path.join(dir, 'other');
    mkdirSync(other);
    assert.deepEqual(await checkRecent([a], a), {ok: false, reason: 'gone'}, 'never made');
    mkdirSync(a);
    rmSync(a, {recursive: true});
    assert.deepEqual(await checkRecent([a], a), {ok: false, reason: 'gone'}, 'deleted');
    symlinkSync(other, a, linkKind);
    assert.deepEqual(await checkRecent([a], a), {ok: false, reason: 'gone'}, 'replaced by a link to another folder');
    rmSync(a, {recursive: true, force: true});
    writeFileSync(a, 'x');
    assert.deepEqual(await checkRecent([a], a), {ok: false, reason: 'gone'}, 'a file in its place');
    const link = path.join(dir, 'link_to_other');
    symlinkSync(other, link, linkKind);
    assert.deepEqual(await checkRecent([link], link), {ok: false, reason: 'gone'}, 'an entry that is the path of a link');
    const dotted = [other, '..', 'other'].join(path.sep);   // not path.join: it would remove the ..
    assert.deepEqual(await checkRecent([dotted], dotted), {ok: false, reason: 'gone'}, 'an entry with ..');
});

test('T-PLAY-90 the store: a click opens a listed folder, moves it to the top and writes the file', async t => {
    const dir = tempDir(t);
    const [a, b] = ['take_a', 'take_b'].map(n => path.join(dir, n));
    mkdirSync(a);
    mkdirSync(b);
    const file = path.join(dir, 'data', RECENT_FILE);
    const store = await recentStore(file);
    assert.deepEqual(store.list(), [], 'no file');
    for (const p of [a, b]) {
        store.pend(p, p);
        assert.equal(await store.played(p), true);
    }
    assert.deepEqual(store.list(), [b, a]);
    const opened: string[] = [];
    assert.equal(await store.open(a, f => opened.push(f)), a);
    assert.deepEqual(opened, [a], 'the stored path becomes the pick');
    assert.deepEqual(store.list(), [a, b]);
    assert.deepEqual(parseRecent(readFileSync(file, 'utf8')), [a, b]);
    await assert.rejects(store.open(path.join(dir, 'other'), f => opened.push(f)), /folder not allowed/);
    rmSync(b, {recursive: true});
    await assert.rejects(store.open(b, f => opened.push(f)), /folder gone/);
    assert.deepEqual(store.list(), [a], 'a gone entry leaves the list');
    assert.deepEqual(parseRecent(readFileSync(file, 'utf8')), [a]);
    assert.deepEqual(opened, [a]);
    await store.clear();
    assert.deepEqual(parseRecent(readFileSync(file, 'utf8')), []);
});

test('T-PLAY-90 the store: a clear during the check of a click opens nothing and is not undone', async t => {
    const dir = tempDir(t);
    const a = path.join(dir, 'take_a');
    mkdirSync(a);
    const file = path.join(dir, RECENT_FILE);
    const store = await recentStore(file);
    store.pend(a, a);
    await store.played(a);
    const opened: string[] = [];
    const click = store.open(a, f => opened.push(f));
    const cleared = store.clear();   // runs while the click waits for its realpath
    await assert.rejects(click, /folder not allowed/);
    await cleared;
    assert.deepEqual(opened, [], 'no pick');
    assert.deepEqual(store.list(), [], 'the clear stays');
    assert.deepEqual(parseRecent(readFileSync(file, 'utf8')), []);
});

test('T-PLAY-91 the dialog folder: the top entry; with an empty list the recordings folder, else the home folder', async t => {
    const dir = tempDir(t);
    const recordings = path.join(dir, 'recordings');
    const home = path.join(dir, 'home');
    assert.equal(await dialogFolder([abs('B'), abs('A')], recordings, home), abs('B'));
    assert.equal(await dialogFolder([], recordings, home), home, 'no recordings folder');
    writeFileSync(recordings, 'x');
    assert.equal(await dialogFolder([], recordings, home), home, 'a file in place of the recordings folder');
    rmSync(recordings);
    mkdirSync(recordings);
    assert.equal(await dialogFolder([], recordings, home), recordings);
});

/** A drive letter with no drive (Windows), or null. */
function freeDrive(): string | null {
    for (const l of 'ZYXWVUTSRQPONMLKJIHGFED') if (!existsSync(`${l}:\\`)) return `${l}:\\`;
    return null;
}

test('T-PLAY-93 the mount folders of Linux and macOS', () => {
    for (const p of ['/Volumes/USB', '/mnt/usb', '/media/usb', '/media/dom/USB DISK', '/run/media/dom/USB']) assert.equal(isMountFolder(p), true, p);
    for (const p of ['/', '/Volumes', '/mnt', '/media', '/run/media', '/run/media/dom', '/mnt/usb/takes', '/srv/takes', '/media/dom/USB/takes', 'C:\\takes'])
        assert.equal(isMountFolder(p), false, p);
});

test('T-PLAY-93 an entry on a drive that is not connected stays, with its own error (Windows)', {skip: win ? false : 'Windows drive letters'}, async t => {
    const drive = freeDrive();
    if (!drive) return t.skip('no free drive letter');
    const entry = path.join(drive, 'takes', 't1');
    assert.deepEqual(await checkRecent([entry], entry), {ok: false, reason: 'offline'});
    const dir = tempDir(t);
    const gone = path.join(dir, 'take_gone');
    const file = path.join(dir, RECENT_FILE);
    // compact JSON: the store writes a 2-space indent, so any write of the file, even of the same list, changes it
    const before = JSON.stringify({version: 1, folders: [entry, gone]});
    writeFileSync(file, before);
    const store = await recentStore(file);
    const opened: string[] = [];
    await assert.rejects(store.open(entry, f => opened.push(f)), /drive not connected/);
    assert.deepEqual(store.list(), [entry, gone], 'the entry stays');
    await new Promise(resolve => setTimeout(resolve, 100));   // a queued write would end by now
    assert.equal(readFileSync(file, 'utf8'), before, 'nothing is written');
    assert.equal(existsSync(`${file}.tmp`), false, 'no temporary file');
    await assert.rejects(store.open(gone, f => opened.push(f)), /folder gone/, 'a missing folder on a connected drive');
    assert.deepEqual(store.list(), [entry], 'it leaves the list');
    assert.deepEqual(opened, []);
});

test('T-PLAY-93 an entry below a mount folder that is not there is not connected (Linux and macOS)', {skip: win ? 'POSIX paths' : false}, async t => {
    const parent = ['/mnt', '/Volumes', '/media'].find(p => existsSync(p));
    if (!parent) return t.skip('no /mnt, /Volumes or /media');
    const entry = path.join(parent, `skellycam-absent-${process.pid}`, 'takes', 't1');
    assert.deepEqual(await checkRecent([entry], entry), {ok: false, reason: 'offline'});
    const missing = path.join(tempDir(t), 'take_gone');
    assert.deepEqual(await checkRecent([missing], missing), {ok: false, reason: 'gone'});
});

test('T-PLAY-94 a pick is saved only after a take opens from it', async t => {
    const dir = tempDir(t);
    const [a, b] = ['take_a', 'take_b'].map(n => path.join(dir, n));
    const file = path.join(dir, RECENT_FILE);
    const store = await recentStore(file);
    store.pend(a, a);
    assert.deepEqual(store.list(), [], 'a pick alone is not saved');
    assert.equal(await store.played(a), true);
    assert.deepEqual(store.list(), [a]);
    assert.deepEqual(parseRecent(readFileSync(file, 'utf8')), [a]);
    assert.equal(await store.played(a), false, 'a second played of the same pick');
    store.pend(b, b);
    assert.equal(await store.played(path.join(dir, 'other')), false, 'a path that is no pending pick');
    assert.deepEqual(store.list(), [a], 'B is not saved while no take opens from it');
    assert.equal(await store.played(b), true, 'then a take opens from B');
    assert.deepEqual(store.list(), [b, a]);
    store.pend(a, a);
    assert.equal(await store.played(a), true);
    assert.deepEqual(store.list(), [a, b], 'the repeat pick moves to the top');
});

test('T-PLAY-94 played finds a pick by the path of the dialog and by its real path', async t => {
    const dir = tempDir(t);
    const linkKind = win ? 'junction' : 'dir';
    const [r1, r2] = ['real_1', 'real_2'].map(n => path.join(dir, n));
    const [l1, l2] = ['link_1', 'link_2'].map(n => path.join(dir, n));
    for (const [r, l] of [[r1, l1], [r2, l2]]) {
        mkdirSync(r);
        symlinkSync(r, l, linkKind);   // the dialog gave the link, the pick stores the real path
    }
    const store = await recentStore(path.join(dir, RECENT_FILE));
    store.pend(l1, r1);
    assert.equal(await store.played(l1), true, 'by the path of the dialog');
    store.pend(l2, r2);
    assert.equal(await store.played(r2), true, 'by the real path');
    assert.deepEqual(store.list(), [r2, r1], 'the real paths are saved');
});

test('T-PLAY-94 a pick whose open fails, and a clear, end the pending picks', async t => {
    const dir = tempDir(t);
    const [a, b] = ['take_a', 'take_b'].map(n => path.join(dir, n));
    const store = await recentStore(path.join(dir, RECENT_FILE));
    store.pend(a, a);
    assert.equal(await store.played(a, false), false, 'an open that failed');
    assert.equal(await store.played(a), false, 'the failed pick is no longer pending');
    store.pend(b, b);
    await store.clear();
    assert.equal(await store.played(b), false, 'Clear list ends the pending picks');
    assert.deepEqual(store.list(), []);
});

/** An error with a Node `code`, as `fs` gives it. */
const fsError = (code: string) => Object.assign(new Error(code), {code});
const isDir = {isDirectory: () => true};

/** A double of realpath and stat: `real` is the realpath result or error; `statFails` maps a path to an error code. */
function fsDouble(real: string | Error, statFails: Record<string, string> = {}) {
    return {
        realpath: async (_p: string) => {
            if (real instanceof Error) throw real;
            return real;
        },
        stat: async (p: string) => {
            const code = Object.entries(statFails).find(([q]) => q.toLowerCase() === p.toLowerCase())?.[1];
            if (code) throw fsError(code);
            return isDir;
        },
    };
}

test('T-PLAY-95 only a missing folder is gone; each other error is "cannot open" (injected errors)', async () => {
    const parent = path.resolve(os.tmpdir(), 'skellycam-injected', 'parent');
    const entry = path.join(parent, 'take');
    for (const code of ['ENOENT', 'ENOTDIR'])
        assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError(code), {[entry]: code})), {ok: false, reason: 'gone'}, code);
    for (const code of ['EACCES', 'EPERM', 'EBUSY', 'EWEIRD'])
        assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError(code))), {ok: false, reason: 'blocked'}, code);
    assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError('ENOENT'), {[parent]: 'EACCES'})), {ok: false, reason: 'blocked'},
        'a parent with no access: not gone and not offline');
    assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError('ENOENT'))), {ok: false, reason: 'blocked'},
        'realpath fails with ENOENT, yet stat reads each folder of the path and the folder: it exists, so it stays');
    assert.deepEqual(await checkRecent([entry], entry, fsDouble(entry, {[entry]: 'EBUSY'})), {ok: false, reason: 'blocked'},
        'stat of the folder fails after realpath passed');
    assert.deepEqual(await checkRecent([entry], entry, fsDouble(entry, {[entry]: 'ENOENT'})), {ok: false, reason: 'gone'},
        'the folder is deleted between realpath and stat');
    assert.deepEqual(await checkRecent([entry], entry, fsDouble(entry)), {ok: true, folder: entry});
    if (win) {
        // Q1004: the drive root is "not connected" only when it is not there; Q1007: each other root error is
        // "drive cannot be read" (an empty reader or a locked drive is UNKNOWN, an open tray EIO)
        const root = path.parse(entry).root;
        for (const code of ['ENOENT', 'ENOTDIR'])
            assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError('ENOENT'), {[root]: code})), {ok: false, reason: 'offline'}, `root ${code}`);
        for (const code of ['UNKNOWN', 'EIO', 'EPERM', 'EACCES', 'EBUSY'])
            assert.deepEqual(await checkRecent([entry], entry, fsDouble(fsError('ENOENT'), {[root]: code})), {ok: false, reason: 'unreadable'}, `root ${code}`);
    }
});

test('T-PLAY-95 the store keeps an entry that cannot be opened and writes nothing', async t => {
    const dir = tempDir(t);
    const entry = path.join(dir, 'take_a');
    const file = path.join(dir, RECENT_FILE);
    const before = JSON.stringify({version: 1, folders: [entry]});   // compact: any write of the store changes it
    writeFileSync(file, before);
    const store = await recentStore(file, fsDouble(fsError('EACCES')));
    const opened: string[] = [];
    await assert.rejects(store.open(entry, f => opened.push(f)), /folder cannot be opened/);
    assert.deepEqual(store.list(), [entry], 'the entry stays');
    await new Promise(resolve => setTimeout(resolve, 100));
    assert.equal(readFileSync(file, 'utf8'), before, 'nothing is written');
    assert.deepEqual(opened, []);
});

test('T-PLAY-95 realpath ENOENT while each stat reads: the store keeps the entry and writes nothing', async t => {
    const dir = tempDir(t);
    const entry = path.join(dir, 'take_a');
    const file = path.join(dir, RECENT_FILE);
    const before = JSON.stringify({version: 1, folders: [entry]});
    writeFileSync(file, before);
    const store = await recentStore(file, fsDouble(fsError('ENOENT')));
    await assert.rejects(store.open(entry, () => undefined), /folder cannot be opened/);
    assert.deepEqual(store.list(), [entry]);
    await new Promise(resolve => setTimeout(resolve, 100));
    assert.equal(readFileSync(file, 'utf8'), before, 'nothing is written');
});

test('T-PLAY-95 a drive root that exists but cannot be read: the store keeps the entry and writes nothing (Windows)', {skip: win ? false : 'Windows drive roots'}, async t => {
    const dir = tempDir(t);
    const entry = path.join(dir, 'take_a');
    const file = path.join(dir, RECENT_FILE);
    const before = JSON.stringify({version: 1, folders: [entry]});
    writeFileSync(file, before);
    const store = await recentStore(file, fsDouble(fsError('UNKNOWN'), {[path.parse(entry).root]: 'UNKNOWN'}));
    await assert.rejects(store.open(entry, () => undefined), /drive cannot be read/);
    assert.deepEqual(store.list(), [entry]);
    await new Promise(resolve => setTimeout(resolve, 100));
    assert.equal(readFileSync(file, 'utf8'), before, 'nothing is written');
});

test('T-PLAY-96 a folder with no access stays in the list (Windows, icacls)', {skip: win ? false : 'icacls is Windows only'}, async t => {
    const dir = tempDir(t);
    const a = path.join(dir, 'take_denied');
    mkdirSync(a);
    const file = path.join(dir, RECENT_FILE);
    const before = JSON.stringify({version: 1, folders: [a]});
    writeFileSync(file, before);
    const user = os.userInfo().username;
    try {
        execFileSync('icacls', [a, '/deny', `${user}:(F)`], {stdio: 'pipe'});
    } catch (e) {
        return t.skip(`icacls cannot set the deny: ${String(e).slice(0, 80)}`);
    }
    let testError: unknown = null;
    try {
        assert.deepEqual(await checkRecent([a], a), {ok: false, reason: 'blocked'});
        const store = await recentStore(file);
        await assert.rejects(store.open(a, () => undefined), /folder cannot be opened/);
        assert.deepEqual(store.list(), [a]);
        await new Promise(resolve => setTimeout(resolve, 100));
        assert.equal(readFileSync(file, 'utf8'), before, 'nothing is written');
    } catch (e) {
        testError = e;
    }
    // the deny is always removed; a failed removal does not hide the error of the test, and the report gives both
    try {
        execFileSync('icacls', [a, '/remove:d', user], {stdio: 'pipe'});
    } catch (e) {
        throw testError ? new AggregateError([testError, e], 'the test failed, and icacls /remove:d failed too') : e;
    }
    if (testError) throw testError;
    assert.deepEqual(await checkRecent([a], a), {ok: true, folder: a}, 'after the deny is removed');
});

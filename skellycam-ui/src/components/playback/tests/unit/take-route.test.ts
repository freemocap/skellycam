// T-PLAY-81: the route of a folder that the take handler refuses (ADR-5FBS). Node, with a bridge double.
// T-PLAY-92: the picked folder path of the recording browser (specs/player.md 5.10).
// T-PLAY-97: the message of each error of a click on a recently opened folder (5.10, Q1001).
import assert from 'node:assert/strict';
import test from 'node:test';

type Bridge = {open(p: string): Promise<unknown>; close(t: string): Promise<void>};
const setBridge = (b: Bridge) => ((globalThis as {skellycamTake?: Bridge}).skellycamTake = b);

test('T-PLAY-81 a refused folder routes to not_allowed, an old folder to video', async () => {
    const {routeTake, chooseTakePlayer} = await import('../../take-route.ts');
    setBridge({open: () => Promise.reject(new Error("Error invoking remote method 'skellycam-take:open': Error: folder not allowed")), close: async () => {}});
    assert.equal(await routeTake('/outside/take'), 'not_allowed');
    assert.equal(await chooseTakePlayer('/outside/take'), 'video', 'the L1 route of today stays');
    let closed = '';
    setBridge({
        open: async () => ({token: 'a'.repeat(32), folderName: 'old', entries: [{path: 'synchronized_videos/camera_0.mp4', size: 64}]}),
        close: async t => void (closed = t),
    });
    assert.equal(await routeTake('/recordings/old'), 'video');
    assert.equal(closed, 'a'.repeat(32), 'the route closes the files');
});

test('T-PLAY-92 a picked folder path: trailing separators go, a root stays a root, white space stays; its name', async () => {
    const {folderNameOf, trimFolder} = await import('../../take-route.ts');
    assert.equal(trimFolder('D:\\'), 'D:\\', 'a drive root stays absolute');
    assert.equal(trimFolder('/'), '/');
    assert.equal(trimFolder('C:\\takes\\t1\\\\'), 'C:\\takes\\t1');
    // white space is part of a folder name: a trim would ask for another folder
    assert.equal(trimFolder('C:\\takes\\t1\u00a0'), 'C:\\takes\\t1\u00a0', 'not the sibling C:\\takes\\t1');
    assert.equal(trimFolder('C:\\\u00a0'), 'C:\\\u00a0', 'not the root C:\\');
    assert.equal(trimFolder('/srv/ '), '/srv/ ', 'not /srv');
    assert.equal(trimFolder('/srv/takes/t1/'), '/srv/takes/t1');
    assert.equal(folderNameOf('C:\\takes\\t1\\'), 't1');
    assert.equal(folderNameOf('/srv/takes/t1'), 't1');
    assert.equal(folderNameOf('D:\\'), 'D:\\', 'a root shows as itself');
    assert.equal(folderNameOf('/'), '/');
});

test('T-PLAY-97 the message of each error of a click on a recently opened folder', async () => {
    const {recentOpenMessage} = await import('../../take-route.ts');
    const ipc = (text: string) => new Error(`Error invoking remote method 'skellycam-take:open-recent': Error: ${text}`);
    assert.deepEqual(recentOpenMessage(ipc('folder gone')), {key: 'recentFolderGone', keep: false,
        text: 'This folder no longer exists or was moved. It was removed from Recently Opened.'});
    assert.deepEqual(recentOpenMessage(ipc('drive not connected')), {key: 'recentDriveNotConnected', keep: true,
        text: 'The drive of this folder is not connected. Connect it and try again.'});
    assert.deepEqual(recentOpenMessage(ipc('folder cannot be opened')), {key: 'recentFolderCannotOpen', keep: true,
        text: 'This folder cannot be opened now: there is no access to it, or it is in use. It stays in Recently Opened.'});
    assert.deepEqual(recentOpenMessage(ipc('drive cannot be read')), {key: 'recentDriveUnreadable', keep: true,
        text: 'The drive of this folder cannot be read now: it may have no media, be locked, or deny access. It stays in Recently Opened.'});
    assert.equal(recentOpenMessage(ipc('folder not allowed')), null, 'a stale list: no message');
    assert.equal(recentOpenMessage(new Error('something else')), null);
});

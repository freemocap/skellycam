// Unit test of a take with the old in-file name (specs/player.md section 10; recorder spec 6.10; ADR-CY2V,
// skellyspecs ADR-6PNN): T-PLAY-99. The reader accepts `skellyspecs` and does not accept `skellyfileformat`.
import assert from 'node:assert/strict';
import {readdirSync, readFileSync, writeFileSync} from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {defaultTake, MEDIA, writeTake} from '../fixtures/take.ts';
import type {TakePlan} from '../fixtures/take.ts';
import {nodeTakeFiles} from '../fixtures/node-take-files.ts';
import {product, tempRoot} from './helpers.ts';

type Manifest = typeof import('../../reader/manifest.ts');
type Sidecar = typeof import('../../reader/sidecar.ts');
type Take = typeof import('../../reader/take.ts');

/** The take `normal` with a capture info that gives each camera a label (8.4). */
function plan(): TakePlan {
    const p = defaultTake('normal');
    const camera_configs = Object.fromEntries(p.cameras.map((c, i) => [c.key, {
        camera_label: c.label, device: {os_index: i, os_name: 'USB Camera'}}]));
    const info = JSON.stringify({skellyspecs: 'capture_info', format_version: '2.0', format_prerelease: 1,
        writer: 'fixture 1.0.0', take_uuid: p.takeUuid, camera_configs, audio: null}, null, 2) + '\n';
    p.extraFiles = [{path: `${p.rec}_info.json`, content: info}];
    return p;
}

/** The old code path: the same take with `skellyfileformat` in each file that names the format. */
function toOldName(dir: string): void {
    const files = [...readdirSync(dir).filter(n => n.endsWith('.json')), ...readdirSync(path.join(dir, MEDIA))
        .filter(n => n.endsWith('.csv')).map(n => `${MEDIA}/${n}`)];
    for (const rel of files) {
        const text = readFileSync(path.join(dir, rel), 'utf8');
        const old = text.replace('"skellyspecs"', '"skellyfileformat"').replace(/^# skellyspecs=/, '# skellyfileformat=');
        assert.notEqual(old, text, `${rel} names the format`);
        writeFileSync(path.join(dir, rel), old);
    }
}

test('T-PLAY-99 the reader accepts skellyspecs and refuses a take with skellyfileformat', async t => {
    const {readManifest, readLabels} = await product<Manifest>('reader/manifest.ts');
    const {readSidecar} = await product<Sidecar>('reader/sidecar.ts');
    const {isTakeFolder, readTake} = await product<Take>('reader/take.ts');

    const fresh = writeTake(tempRoot(t), plan());
    const files = await nodeTakeFiles(fresh.dir);
    t.after(() => files.close());
    assert.equal(await isTakeFolder(files), true, 'a take of the new name is a take folder');
    const manifest = await readManifest(files);
    assert.ok(manifest, 'the manifest of the new name is used');
    assert.equal((await readLabels(files, manifest)).size, fresh.cameras.length, 'each camera gets its label');
    assert.equal((await readTake(files)).cameras.length, fresh.cameras.length);
    assert.equal(readSidecar(readFileSync(path.join(fresh.dir, fresh.cameras[0].csv))).state, 'finished');

    const old = writeTake(tempRoot(t), plan());
    toOldName(old.dir);
    const oldFiles = await nodeTakeFiles(old.dir);
    t.after(() => oldFiles.close());
    assert.equal(await isTakeFolder(oldFiles), false, 'SFF-864: the old name marks no device pair');
    assert.equal(await readManifest(oldFiles), null, 'the old manifest is not a manifest of this format');
    const sidecar = readSidecar(readFileSync(path.join(old.dir, old.cameras[0].csv)));
    assert.deepEqual([sidecar.state, sidecar.reason], ['invalid', 'missing_metadata'], 'no skellyspecs key');
    assert.equal((await readLabels(oldFiles, {...manifest, takeUuid: old.plan.takeUuid})).size, 0,
        'the old capture info gives no label');
    const take = await readTake(oldFiles);
    assert.equal(take.cameras.length, 0, 'the old take has no camera');
    assert.equal(take.take.manifest, 'invalid');
});

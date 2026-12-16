// T-LEG-83 (specs/player-legacy.md 13.3): the H.264 fragments of browser_stream.py play through Media Source
// Extensions in Electron. FreeMoCap's route /videos/{id}/browser serves them; its e2e browser-stream.spec.ts made the
// same checks. The server is skellycam/tests/playback/browser_stream_server.py on a port that the system chose.
import {expect} from '@playwright/test';
import {spawn, spawnSync} from 'node:child_process';
import {existsSync, readFileSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {harnessTest} from './harness.ts';

const test = harnessTest('harness');
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../..');

/** Write the numbered B-frame video into `folder` and give the interpreter of the project (no uv process to end). */
function writeVideo(folder: string): {python: string; video: string} {
    const video = path.join(folder, 'numbered_bframes.mp4');
    const code = 'import sys; from pathlib import Path; from skellycam.tests.playback.browser_stream_server import write_numbered_bframes; '
        + 'write_numbered_bframes(Path(sys.argv[1])); print(sys.executable)';
    const r = spawnSync('uv', ['run', '--no-sync', 'python', '-c', code, video], {cwd: REPO, encoding: 'utf8', windowsHide: true});
    if (r.status !== 0) throw new Error(`the fixture video was not written: ${r.stderr || String(r.error)}`);
    return {python: r.stdout.trim().split(/\r?\n/).pop()!, video};
}

test('T-LEG-83 the fragments of a B-frame video play from 0 s and from 0.25 s (a B-frame)', async ({harness: h}) => {
    test.setTimeout(120_000);
    const {python, video} = writeVideo(h.root);
    const portFile = path.join(h.root, 'port.txt');
    const server = spawn(python, ['-m', 'skellycam.tests.playback.browser_stream_server', portFile, video], {cwd: REPO, windowsHide: true});
    let errors = '';
    let spawnError: Error | null = null;
    server.on('error', e => {spawnError = e;});
    server.stderr.on('data', chunk => {errors += String(chunk);});
    const ended = () => spawnError !== null || server.exitCode !== null || server.signalCode !== null;
    const failure = () => new Error(spawnError ? `the test server failed: ${(spawnError as Error).message}` : `the test server ended:\n${errors}`);
    server.stdout.resume();
    try {
        await expect.poll(() => {
            if (ended()) throw failure();
            return existsSync(portFile) ? readFileSync(portFile, 'utf8') : '';
        }, {timeout: 20_000}).not.toBe('');
        const port = Number(readFileSync(portFile, 'utf8'));
        await h.app.evaluate((_e, p) => (globalThis as never as {__harness: {allowServerPort(p: number): void}}).__harness.allowServerPort(p), port);
        await h.page.evaluate(p => window.harness.allowServerOrigin(`http://127.0.0.1:${p}`), port);
        for (const start of [0, 0.25]) {
            const bytes = await h.page.evaluate(async ({port, start}) => {
                const mime = 'video/mp4; codecs="avc1.42E01F"';
                if (!MediaSource.isTypeSupported(mime)) throw new Error(`Unsupported MSE type: ${mime}`);
                const video = document.createElement('video');
                video.muted = true;
                document.body.append(video);
                const media = new MediaSource();
                const url = URL.createObjectURL(media);
                video.src = url;
                const abort = new AbortController();
                try {
                    await new Promise<void>(resolve => media.addEventListener('sourceopen', () => resolve(), {once: true}));
                    const buffer = media.addSourceBuffer(mime);
                    const response = await fetch(`http://127.0.0.1:${port}/?video=0&start=${start}&duration=1.2`, {signal: abort.signal});
                    if (!response.ok || !response.body) throw new Error(`Stream failed: ${response.status}`);
                    const reader = response.body.getReader();
                    let bytes = 0;
                    let playing: Promise<void> | null = null;
                    for (;;) {
                        const chunk = await reader.read();
                        if (chunk.done) break;
                        bytes += chunk.value.byteLength;
                        await new Promise<void>((resolve, reject) => {
                            const done = (): void => {cleanup(); resolve();};
                            const failed = (): void => {cleanup(); reject(new Error('MSE append failed'));};
                            const cleanup = (): void => {buffer.removeEventListener('updateend', done); buffer.removeEventListener('error', failed);};
                            buffer.addEventListener('updateend', done);
                            buffer.addEventListener('error', failed);
                            buffer.appendBuffer(chunk.value);
                        });
                        if (playing === null && buffer.buffered.length > 0) playing = video.play();
                    }
                    media.endOfStream();
                    if (playing === null) throw new Error('Stream produced no playable fragments');
                    await playing;
                    await new Promise<void>((resolve, reject) => {
                        const deadline = performance.now() + 5000;
                        const check = (): void => {
                            if (video.error) reject(new Error(video.error.message));
                            else if (video.currentTime >= 0.7) resolve();
                            else if (performance.now() > deadline) reject(new Error(`Video clock stalled at ${video.currentTime} s`));
                            else setTimeout(check, 25);
                        };
                        check();
                    });
                    return bytes;
                } finally {
                    abort.abort(); video.pause(); video.removeAttribute('src'); video.load(); video.remove(); URL.revokeObjectURL(url);
                }
            }, {port, start});
            expect(bytes, `the stream from ${start} s`).toBeGreaterThan(0);
        }
        if (spawnError) throw failure();
    } finally {
        // the harness removes the folder of the video after the test: the server must have closed it
        const exited = ended() ? null : new Promise(resolve => server.once('exit', resolve));
        server.kill();
        await exited;
    }
});

// T-PKG-5: a second host with its own React links @skellycam/style as FreeMoCap does (a link to the package folder,
// specs/shared-packages.md 4). With preserveSymlinks, the package takes React from that host, so the host has one React.
// The host is a throwaway folder outside the repository. Its packages are copies of skellycam-ui/node_modules: no network.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cpSync, existsSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, unlinkSync, writeFileSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test, {after} from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';
import react from '@vitejs/plugin-react';
import {build, type Plugin} from 'vite';

const UI = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const HOST = mkdtempSync(path.join(os.tmpdir(), 'skellycam-second-host-'));
const LINK = path.join(HOST, 'node_modules', '@skellycam', 'style');
// The link goes first, so that the clean-up can never walk into the package folder.
after(() => { if (existsSync(LINK)) unlinkSync(LINK); rmSync(HOST, {recursive: true, force: true}); });

const PEERS = ['react', 'react-dom', 'scheduler', 'clsx', '@types/react', '@types/react-dom', 'csstype'];
for (const name of PEERS) cpSync(path.join(UI, 'node_modules', name), path.join(HOST, 'node_modules', name), {recursive: true, dereference: true});
mkdirSync(path.join(HOST, 'node_modules', '@skellycam'), {recursive: true});
// A junction: Windows makes it with no extra right, and npm links a file: dependency the same way.
symlinkSync(path.join(UI, 'packages', 'style'), LINK, 'junction');
writeFileSync(path.join(HOST, 'package.json'), JSON.stringify({name: 'second-host', private: true, type: 'module'}));
writeFileSync(path.join(HOST, 'css.d.ts'), "declare module '*.css';\n");
writeFileSync(path.join(HOST, 'entry.tsx'), [
    "import {createRoot} from 'react-dom/client';",
    "import {ButtonSm} from '@skellycam/style';",
    "createRoot(document.getElementById('root')!).render(<ButtonSm text=\"Go\" />);",
].join('\n'));
writeFileSync(path.join(HOST, 'server.tsx'), [
    "import {renderToStaticMarkup} from 'react-dom/server';",
    "import {ButtonSm} from '@skellycam/style';",
    "export const render = (): string => renderToStaticMarkup(<ButtonSm text=\"Go\" />);",
].join('\n'));

// The real path of each module of the build that belongs to the React package, or to the style package.
function recorder(ids: string[]): Plugin {
    return {name: 'record-ids', buildEnd() { ids.push(...this.getModuleIds()); }};
}
const isReact = (id: string) => /[\\/]node_modules[\\/]react[\\/]/.test(id);

async function clientBuild(preserveSymlinks: boolean): Promise<string[]> {
    const ids: string[] = [];
    await build({
        root: HOST, configFile: false, logLevel: 'silent',
        resolve: {preserveSymlinks},
        plugins: [react(), recorder(ids)],
        build: {write: false, rollupOptions: {input: path.join(HOST, 'entry.tsx')}},
    });
    return ids;
}

test('T-PKG-5a a Vite build with preserveSymlinks takes React from the host only', async () => {
    const ids = await clientBuild(true);
    const reactIds = ids.filter(isReact);
    assert.ok(reactIds.length > 0, 'the build holds React');
    assert.deepEqual(reactIds.filter(id => !path.resolve(id).startsWith(HOST + path.sep)), []);
    assert.ok(ids.some(id => /[\\/]node_modules[\\/]@skellycam[\\/]style[\\/]components[\\/]ButtonSm\.tsx$/.test(id)));
    // The control: with the real path, the package takes the React of skellycam-ui, a second copy.
    const control = (await clientBuild(false)).filter(isReact);
    assert.ok(control.some(id => path.resolve(id).startsWith(path.join(UI, 'node_modules') + path.sep)), 'the control finds the second React');
});

test('T-PKG-5b tsc with preserveSymlinks and allowImportingTsExtensions passes in the host', () => {
    writeFileSync(path.join(HOST, 'tsconfig.json'), JSON.stringify({
        compilerOptions: {
            target: 'ESNext', lib: ['DOM', 'ESNext'], module: 'ESNext', moduleResolution: 'bundler', jsx: 'react-jsx',
            strict: true, noEmit: true, skipLibCheck: true, isolatedModules: true, esModuleInterop: true,
            preserveSymlinks: true, allowImportingTsExtensions: true, types: [],
        },
        include: ['entry.tsx', 'server.tsx', 'css.d.ts'],
    }));
    const tsc = spawnSync(process.execPath, [path.join(UI, 'node_modules', 'typescript', 'bin', 'tsc'), '-p', HOST], {encoding: 'utf8'});
    assert.equal(tsc.status, 0, tsc.stdout + tsc.stderr);
});

test('T-PKG-5c a server build renders the component with the React of the host', async () => {
    const out = path.join(HOST, 'dist-ssr');
    await build({
        root: HOST, configFile: false, logLevel: 'silent',
        resolve: {preserveSymlinks: true},
        ssr: {noExternal: ['@skellycam/style']},
        plugins: [react()],
        build: {ssr: path.join(HOST, 'server.tsx'), outDir: out, rollupOptions: {output: {entryFileNames: 'server.js'}}},
    });
    const {render} = await import(pathToFileURL(path.join(out, 'server.js')).href) as {render: () => string};
    const markup = render();
    assert.match(markup, /^<button\b[^>]*>/);
    assert.match(markup, />Go</);
});

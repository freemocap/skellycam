// The component tests of @skellycam/certify (specs/shared-packages.md 4, 9). Node cannot load a .tsx file, so this
// build makes each `*.test.tsx` of packages/certify/tests/unit/ one module of dist-certify-tests/, and `node --test`
// runs it, as FreeMoCap bundles these tests with esbuild. The @skellycam packages go into the bundle; React stays
// external and loads from node_modules of skellycam-ui, so there is one copy.
import {readdirSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {defineConfig} from 'vite';

const UI = path.dirname(fileURLToPath(import.meta.url));
const TESTS = path.join(UI, 'packages', 'certify', 'tests', 'unit');

export default defineConfig({
    root: UI,
    publicDir: false,
    logLevel: 'warn',
    ssr: {noExternal: [/^@skellycam\//]},
    build: {
        ssr: true,
        outDir: path.join(UI, 'dist-certify-tests'),
        emptyOutDir: true,
        minify: false,
        rollupOptions: {
            input: Object.fromEntries(readdirSync(TESTS).filter(file => file.endsWith('.test.tsx'))
                .map(file => [file.replace(/\.tsx$/, ''), path.join(TESTS, file)])),
            output: {entryFileNames: '[name].mjs'},
        },
    },
});

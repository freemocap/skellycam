// T-PKG-1 to T-PKG-4 and T-PKG-10: the package files and the boundary rule of specs/shared-packages.md sections 3 and 6,
// for each folder of packages/ that has a package.json. The player part of T-PKG-1 replaces T-PLAY-35; the cameras part
// is of step 3; the certify part, of step 4, replaces T-CERT-334.
import assert from 'node:assert/strict';
import {existsSync, readdirSync, readFileSync, statSync} from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';

const PACKAGES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const UI = path.dirname(PACKAGES);
const EXACT = /^\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?$/;

type Manifest = {
    name: string; version: string; exports?: Record<string, string>;
    dependencies?: Record<string, string>; devDependencies?: Record<string, string>; peerDependencies?: Record<string, string>;
};
const readJson = (file: string) => JSON.parse(readFileSync(file, 'utf8'));
const app: Manifest = readJson(path.join(UI, 'package.json'));
const packages = readdirSync(PACKAGES)
    .filter(name => existsSync(path.join(PACKAGES, name, 'package.json')))
    .map(name => ({dir: path.join(PACKAGES, name), manifest: readJson(path.join(PACKAGES, name, 'package.json')) as Manifest}));
const byName = new Map(packages.map(p => [p.manifest.name, p]));

function walk(dir: string, exts: RegExp): string[] {
    return readdirSync(dir).flatMap(f => {
        const full = path.join(dir, f);
        if (f === 'node_modules') return [];
        return statSync(full).isDirectory() ? walk(full, exts) : exts.test(f) ? [full] : [];
    });
}

// The specifiers of the imports, the re-exports and the dynamic imports of a script, and the @import and url() of a CSS file.
function specifiers(file: string): string[] {
    const text = readFileSync(file, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    if (file.endsWith('.css')) {
        return [...text.matchAll(/@import\s+(?:url\()?\s*['"]?([^'")\s;]+)/g), ...text.matchAll(/url\(\s*['"]?([^'")]+)['"]?\s*\)/g)]
            .map(m => m[1]).filter(s => !/^(data:|https?:|#|\/)/.test(s));
    }
    return [...text.matchAll(/(?:^|[\n;])\s*(?:import|export)\s+(?:type\s+)?(?:[^'";]*?\sfrom\s+)?['"]([^'"]+)['"]/g),
        ...text.matchAll(/\bimport\(\s*['"]([^'"]+)['"]\s*\)/g)].map(m => m[1]);
}

// shortcut: this url() names public/images/ of the host app at run time, not a file of the package; remove the entry
// when the rule or the image moves (a question of step 2 to the user).
const HOST_FILES = new Set(['@skellycam/style/styles/components.css: ../images/splashmodal_art.webp']);

const packageName = (spec: string) => spec.split('/').slice(0, spec.startsWith('@') ? 2 : 1).join('/');

function exported(manifest: Manifest, spec: string): boolean {
    const sub = '.' + spec.slice(manifest.name.length);
    return Object.keys(manifest.exports ?? {}).some(key => key === sub || (key.endsWith('*') && sub.startsWith(key.slice(0, -1))));
}

test('T-PKG-1 a package file imports only its own files, an export of a dependency, or a peer dependency', async () => {
    assert.ok(byName.has('@skellycam/style'));
    assert.ok(byName.has('@skellycam/player'));
    assert.ok(byName.has('@skellycam/cameras'));
    assert.ok(byName.has('@skellycam/certify'));
    const problems: string[] = [];
    for (const {dir, manifest} of packages) {
        for (const file of walk(dir, /\.(ts|tsx|mts|mjs|js|css)$/)) {
            const r = path.relative(dir, file).split(path.sep).join('/');
            const area = r.startsWith('tests/') ? 'tests' : r.startsWith('main/') ? 'main' : 'core';
            const where = `${manifest.name}/${r}`;
            for (const spec of specifiers(file)) {
                if (spec.startsWith('.')) {
                    const target = path.resolve(path.dirname(file), spec.replace(/[?#].*$/, ''));
                    if (!target.startsWith(dir + path.sep)) problems.push(`${where}: ${spec} is outside the package`);
                    else if (!existsSync(target) && !HOST_FILES.has(`${where}: ${spec}`)) problems.push(`${where}: ${spec} does not name a file with its extension`);
                    continue;
                }
                if (spec.startsWith('@/')) { problems.push(`${where}: ${spec} uses the app alias @/`); continue; }
                const name = packageName(spec);
                if (name.startsWith('@skellycam/')) {
                    const target = byName.get(name);
                    if (!manifest.dependencies?.[name]) problems.push(`${where}: ${name} is not a dependency`);
                    else if (!target || !exported(target.manifest, spec)) problems.push(`${where}: ${spec} is not an export of ${name}`);
                    continue;
                }
                if (manifest.peerDependencies?.[name]) continue;
                const node = spec.startsWith('node:');
                if (area === 'main' && (node || spec === 'electron')) continue;
                if (area === 'tests' && (node || spec === 'electron' || spec === '@playwright/test')) continue;
                problems.push(`${where}: ${spec} is not a peer dependency`);
            }
            if (/\.(ts|mts)$/.test(file)) {
                const source = readFileSync(file, 'utf8');
                if (/\benum\s+\w+\s*\{/.test(source)) problems.push(`${where}: enum`);
                if (/\bnamespace\s+\w+\s*\{/.test(source)) problems.push(`${where}: namespace`);
                if (/constructor\s*\([^)]*\b(private|public|protected|readonly)\s+\w+/.test(source)) problems.push(`${where}: parameter property`);
            }
        }
    }
    assert.deepEqual(problems, []);

    // Rule 4: the Node test runner loads each .ts file of the player and the .ts files of cameras and certify. A type
    // import without `import type` fails at the load. The files of main/ import electron, which Node cannot load; index.ts
    // of cameras and of certify imports the .tsx screens.
    const player = byName.get('@skellycam/player')!;
    for (const file of walk(player.dir, /\.ts$/).filter(f => !/^(main|tests)[\\/]/.test(path.relative(player.dir, f)))) {
        await import(pathToFileURL(file).href);
    }
    for (const name of ['@skellycam/cameras', '@skellycam/certify']) {
        const {dir} = byName.get(name)!;
        for (const file of walk(dir, /\.ts$/).filter(f => !/^(tests[\\/]|index\.ts$)/.test(path.relative(dir, f)))) {
            await import(pathToFileURL(file).href);
        }
    }
});

test('T-PKG-10 no import cycle among the files of a package', () => {
    const cycles: string[] = [];
    for (const {dir, manifest} of packages) {
        const files = walk(dir, /\.(ts|tsx|mts)$/);
        const edges = new Map(files.map(file => [file, specifiers(file).filter(spec => spec.startsWith('.'))
            .map(spec => path.resolve(path.dirname(file), spec)).filter(target => files.includes(target))]));
        const done = new Set<string>();
        const visit = (file: string, trail: string[]) => {
            if (trail.includes(file)) {
                cycles.push(`${manifest.name}: ${[...trail.slice(trail.indexOf(file)), file].map(f => path.relative(dir, f).split(path.sep).join('/')).join(' -> ')}`);
                return;
            }
            if (done.has(file)) return;
            for (const target of edges.get(file) ?? []) visit(target, [...trail, file]);
            done.add(file);
        };
        for (const file of files) visit(file, []);
    }
    assert.deepEqual(cycles, []);
});

test('T-PKG-2 one version, file: links for the packages, and exact peer versions equal to the app', () => {
    const lock = readJson(path.join(UI, 'package-lock.json')).packages as Record<string, {version?: string; resolved?: string; link?: boolean}>;
    const appVersions = {...app.dependencies, ...app.devDependencies};
    const problems: string[] = [];
    for (const [name, spec] of Object.entries(app.devDependencies ?? {})) {
        if (name.startsWith('@skellycam/') && spec !== `file:${path.relative(UI, byName.get(name)?.dir ?? '').split(path.sep).join('/')}`) {
            problems.push(`app: ${name} is ${spec}, not the file: path of its folder`);
        }
    }
    for (const name of Object.keys(app.dependencies ?? {})) {
        if (name.startsWith('@skellycam/')) problems.push(`app: ${name} is in dependencies, not devDependencies`);
    }
    for (const {dir, manifest} of packages) {
        const folder = path.relative(UI, dir).split(path.sep).join('/');
        if (manifest.version !== app.version) problems.push(`${manifest.name}: version ${manifest.version} is not ${app.version}`);
        if (!appVersions[manifest.name]) problems.push(`${manifest.name}: the app does not list it`);
        if (lock[folder]?.version !== app.version) problems.push(`${manifest.name}: package-lock.json has ${lock[folder]?.version}`);
        const link = lock[`node_modules/${manifest.name}`];
        if (!link?.link || link.resolved !== folder) problems.push(`${manifest.name}: package-lock.json does not link it to ${folder}`);
        for (const [name, spec] of Object.entries(manifest.dependencies ?? {})) {
            if (!name.startsWith('@skellycam/')) problems.push(`${manifest.name}: ${name} must be a peer dependency`);
            else if (spec !== `file:../${path.basename(byName.get(name)?.dir ?? '?')}`) problems.push(`${manifest.name}: ${name} is ${spec}, not a file: path`);
        }
        for (const [name, spec] of Object.entries(manifest.peerDependencies ?? {})) {
            if (name.startsWith('@skellycam/')) problems.push(`${manifest.name}: ${name} must be a dependency`);
            else if (!EXACT.test(spec) || spec !== appVersions[name]) problems.push(`${manifest.name}: peer ${name} ${spec} is not the app version ${appVersions[name]}`);
        }
        if (manifest.devDependencies) problems.push(`${manifest.name}: a package has no devDependencies`);
    }
    assert.deepEqual(problems, []);
});

test('T-PKG-3 each export names a file that exists', () => {
    const problems: string[] = [];
    for (const {dir, manifest} of packages) {
        assert.ok(manifest.exports?.['.'], `${manifest.name} exports "."`);
        for (const [key, target] of Object.entries(manifest.exports ?? {})) {
            const full = path.join(dir, target.replace(/\*.*$/, ''));
            const ok = target.includes('*')
                ? existsSync(full) && statSync(full).isDirectory() && readdirSync(full).length > 0
                : existsSync(full) && statSync(full).isFile();
            if (!ok) problems.push(`${manifest.name} ${key}: ${target}`);
        }
    }
    assert.deepEqual(problems, []);
});

test('T-PKG-4 app code imports a package only by its name, never by a path into packages/', () => {
    const problems: string[] = [];
    for (const file of [...walk(path.join(UI, 'src'), /\.(ts|tsx|mts|css)$/), ...walk(path.join(UI, 'electron'), /\.(ts|tsx|mts)$/)]) {
        for (const spec of specifiers(file)) {
            const target = spec.startsWith('.') ? path.resolve(path.dirname(file), spec)
                : spec.startsWith('@/') ? path.join(UI, 'src', spec.slice(2)) : null;
            if (target?.startsWith(PACKAGES + path.sep)) problems.push(`${path.relative(UI, file)}: ${spec}`);
            const pkg = spec.startsWith('@skellycam/') ? byName.get(packageName(spec)) : undefined;
            if (pkg && !exported(pkg.manifest, spec)) problems.push(`${path.relative(UI, file)}: ${spec} is not an export`);
            // The export ./tests/* is test code: only a file in a tests/ folder imports it (5.2).
            if (pkg && spec.startsWith(`${pkg.manifest.name}/tests/`) && !/[\\/]tests[\\/]/.test(file)) {
                problems.push(`${path.relative(UI, file)}: ${spec} is test code`);
            }
        }
    }
    assert.deepEqual(problems, []);
});

test('T-PKG-7 the texts of cameras: en has each key that a module file uses, no other language has a key that en lacks, no app locale has a key of the package', () => {
    const cameras = byName.get('@skellycam/cameras')!;
    const appLocales = path.join(UI, 'src', 'i18n', 'locales');
    const pkgLocales = path.join(cameras.dir, 'locales');
    const en: Record<string, string> = readJson(path.join(pkgLocales, 'en-english.json'));
    const app = readdirSync(appLocales).map(file => ({file, keys: Object.keys(readJson(path.join(appLocales, file)))}));
    const appKeys = new Set(app.flatMap(a => a.keys));
    const problems: string[] = [];
    assert.deepEqual(readdirSync(pkgLocales).sort(), app.map(a => a.file).sort(), 'one package locale file for each app locale file');
    for (const file of walk(cameras.dir, /\.(ts|tsx)$/).filter(f => !/^tests[\\/]/.test(path.relative(cameras.dir, f)))) {
        const where = path.relative(cameras.dir, file).split(path.sep).join('/');
        const text = readFileSync(file, 'utf8');
        for (const [, key] of text.matchAll(/\bt\(\s*['"]([^'"]+)['"]/g)) if (!(key in en)) problems.push(`${where}: t('${key}') is not in en`);
        // A key that a helper gives (a row note, a lock, a chip) is a literal of the file, not an argument of t(): such a
        // literal that is still an app key would show its key name in the namespace cameras.
        for (const [, word] of text.matchAll(/['"`]([a-z]+[A-Z][A-Za-z0-9]*)['"`]/g)) {
            if (appKeys.has(word) && !(word in en)) problems.push(`${where}: '${word}' is an app key, not a key of cameras`);
        }
    }
    for (const file of readdirSync(pkgLocales)) {
        for (const key of Object.keys(readJson(path.join(pkgLocales, file)))) if (!(key in en)) problems.push(`${file}: ${key} is not in en`);
    }
    for (const {file, keys} of app) for (const key of keys) if (key in en) problems.push(`app ${file}: ${key} is a key of cameras`);
    assert.deepEqual(problems, []);
});

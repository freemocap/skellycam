// Writes server-contract.ts from server-contract.schema.json (specs/preview-4b.md 5.10). Run it from skellycam-ui with
// `node src/services/server/server-contract-gen.ts`. T-PRV-76 calls `generate` with these same options, so the tracked
// files must be its output. `compile()` gives LF line ends; the json2ts CLI writes CRLF on Windows.
// A package file cannot import an app file, so @skellycam/cameras gets the same text in a copy of its own
// (specs/shared-packages.md 8.4).
import {compile} from 'json-schema-to-typescript';
import {readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

export const SCHEMA_FILE = fileURLToPath(new URL('./server-contract.schema.json', import.meta.url));
export const TYPES_FILE = fileURLToPath(new URL('./server-contract.ts', import.meta.url));
export const PACKAGE_TYPES_FILES = [fileURLToPath(new URL('../../../packages/cameras/server-contract.ts', import.meta.url))];

const BANNER = `/* eslint-disable */
// Generated from server-contract.schema.json by server-contract-gen.ts (specs/preview-4b.md 5.10). Do not edit:
// change skellycam/api/server_contract.py, run \`uv run python -m skellycam.api.server_contract\`, then
// \`node src/services/server/server-contract-gen.ts\` in skellycam-ui.`;

export function generate(schemaText: string): Promise<string> {
    return compile(JSON.parse(schemaText), 'ServerContract', {
        bannerComment: BANNER,
        unreachableDefinitions: true,   // each named shape, also one that no field of ServerContract names
        additionalProperties: false,    // a server shape lists its keys; an index signature would hide a typo
    });
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
    const text = await generate(readFileSync(SCHEMA_FILE, 'utf8'));
    for (const file of [TYPES_FILE, ...PACKAGE_TYPES_FILES]) writeFileSync(file, text);
}

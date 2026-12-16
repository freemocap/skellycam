// T-PRV-76: the generated server types are current, and the hand-written copies equal them (specs/preview-4b.md 5.10).
// The type checks below fail `npx tsc -p tsconfig.tests.json --noEmit`, not this run: node strips the types.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import type {z} from 'zod';
import type {CameraStateName as PlayerStateName, TileTimingSummary as Summary} from '@skellycam/player';
import type {StopRecordingResponseSchema} from '../../../../store/slices/recording/recording-types.ts';
import {generate, PACKAGE_TYPES_FILES, SCHEMA_FILE, TYPES_FILE} from '../../server-contract-gen.ts';
import type {CameraStateName, StopRecordingResponse, TimingSummary} from '../../server-contract.ts';

// Mutual assignability, not strict identity: an intersection such as `{where: string} & Stats` is the same shape as
// the generated interface but not the same type to a strict check.
type Same<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
const same = <T extends true>(): T | undefined => undefined;

// packages/player/ imports nothing outside itself, so it keeps copies of these server shapes.
same<Same<PlayerStateName, CameraStateName>>();
same<Same<Summary, TimingSummary>>();
same<Same<z.infer<typeof StopRecordingResponseSchema>, StopRecordingResponse>>();

test('T-PRV-76: server-contract.ts and each package copy are the output of the generator for the tracked schema', async () => {
    const generated = await generate(readFileSync(SCHEMA_FILE, 'utf8'));
    assert.ok(!generated.includes('\r'), 'the generator wrote a CR');
    assert.equal(readFileSync(TYPES_FILE, 'utf8'), generated);
    assert.ok(PACKAGE_TYPES_FILES.length > 0);
    for (const file of PACKAGE_TYPES_FILES) assert.equal(readFileSync(file, 'utf8'), generated, file);
});

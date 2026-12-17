// Run: node --experimental-strip-types --test packages/cameras/tests/unit/config-summary.test.ts
// The chips of a camera row: a rotation chip for each rotation, also 0° for no turn (-1); none for a missing value.
import assert from 'node:assert/strict';
import test from 'node:test';
import { createDefaultCameraConfig, getConfigSummary } from '../../store/cameras-types.ts';

test('the rotation chip of each rotation value: 0° for -1, 90° for 0, 180° for 1, 270° for 2; none for a missing value', () => {
    const config = createDefaultCameraConfig('cam0', 0, 'Camera 0');
    const size = `${config.resolution.width}×${config.resolution.height}`;
    const chips = (rotation: -1 | 0 | 1 | 2) => getConfigSummary({ ...config, rotation });
    assert.deepEqual(chips(-1), [size, '0°', config.capture_fourcc], 'no turn');
    assert.deepEqual(chips(0), [size, '90°', config.capture_fourcc]);
    assert.deepEqual(chips(1), [size, '180°', config.capture_fourcc]);
    assert.deepEqual(chips(2), [size, '270°', config.capture_fourcc]);
    for (const missing of [undefined, null]) {
        assert.deepEqual(getConfigSummary({ ...config, rotation: missing } as unknown as typeof config), [size, config.capture_fourcc], `${missing}: no chip`);
    }
});

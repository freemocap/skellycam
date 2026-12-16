// synthetic-skeleton.ts: the synthetic skeleton of the benchmark T-PLAY-106 (specs/player.md 12.3), made at bench
// time. Synthetic data: no person, no camera.
//
// Source: a TypeScript port of make_synthetic_skeleton.py, which the FreeMoCap session gave on 2026-12-08 with the
// renderer of freemocap-skeleton-draw.ts (freemocap commit a4636199, branch dom/sidecars-pipelines-jpegs). The names
// and connections are the rtmpose layout of its meta.json (printed from freemocap). The port uses the same random
// generator (Mersenne Twister, Python random.Random(7)) and the same order of draws, so it gives the 300 frames of
// the synthetic-skeleton.json of that session (ADR-ASB7). The 795 kB JSON is not in git: this file rebuilds it.
import type {SyntheticSkeletonJson} from './freemocap-skeleton-draw.ts';

const BODY = ['head_center', 'hips_center', 'left_ankle', 'left_big_toe', 'left_ear', 'left_elbow', 'left_eye', 'left_heel',
    'left_hip', 'left_knee', 'left_shoulder', 'left_small_toe', 'left_wrist', 'neck_center', 'nose', 'right_ankle',
    'right_big_toe', 'right_ear', 'right_elbow', 'right_eye', 'right_heel', 'right_hip', 'right_knee', 'right_shoulder',
    'right_small_toe', 'right_wrist', 'trunk_center'];
const FINGERS = ['index_finger', 'middle_finger', 'ring_finger', 'pinky'];
const HAND = ['wrist', 'thumb_cmc', 'thumb_mcp', 'thumb_ip', 'thumb_tip', ...FINGERS.flatMap(f => ['mcp', 'pip', 'dip', 'tip'].map(s => `${f}_${s}`))];
const HANDS = ['left_hand', 'right_hand'];
// the names of meta.json are in sorted order
const NAMES = [...BODY.map(p => `body/${p}`), ...Array.from({length: 68}, (_, i) => `face/face-${i}`),
    ...HANDS.flatMap(h => HAND.map(p => `${h}/${p}`))].sort();

const BODY_EDGES = 'left_ankle-left_knee left_knee-left_hip right_ankle-right_knee right_knee-right_hip left_hip-right_hip ' +
    'left_shoulder-left_hip right_shoulder-right_hip left_shoulder-right_shoulder left_shoulder-left_elbow ' +
    'right_shoulder-right_elbow left_elbow-left_wrist right_elbow-right_wrist left_eye-right_eye nose-left_eye nose-right_eye ' +
    'left_eye-left_ear right_eye-right_ear left_ear-left_shoulder right_ear-right_shoulder left_ankle-left_big_toe ' +
    'left_ankle-left_small_toe left_ankle-left_heel right_ankle-right_big_toe right_ankle-right_small_toe right_ankle-right_heel';
const chain = (names: string[]) => names.slice(1).map((n, i): [string, string] => [names[i], n]);
const face = (from: number, to: number) => Array.from({length: to - from + 1}, (_, i) => `face/face-${from + i}`);
const loop = (from: number, to: number) => [...chain(face(from, to)), [`face/face-${to}`, `face/face-${from}`] as [string, string]];
const CONNECTIONS: [string, string][] = [
    ...BODY_EDGES.split(' ').map(e => e.split('-').map(p => `body/${p}`) as [string, string]),
    ...HANDS.flatMap(h => [['wrist', 'thumb_cmc', 'thumb_mcp', 'thumb_ip', 'thumb_tip'], ...FINGERS.map(f => ['wrist', ...['mcp', 'pip', 'dip', 'tip'].map(s => `${f}_${s}`)])]
        .flatMap(c => chain(c.map(p => `${h}/${p}`)))),
    ...chain(face(0, 16)), ...chain(face(17, 21)), ...chain(face(22, 26)), ...chain(face(27, 35)), ['face/face-35', 'face/face-30'],
    ...loop(36, 41), ...loop(42, 47), ...loop(48, 59), ...loop(60, 67),
];

/** random() of Python random.Random(seed) for a seed below 2^32: MT19937, init_by_array([seed]), genrand_res53. */
function pythonRandom(seed: number): () => number {
    const N = 624, M = 397;
    const mt = new Uint32Array(N);
    let mti = N;
    mt[0] = 19650218;
    for (let i = 1; i < N; i++) mt[i] = (Math.imul(1812433253, mt[i - 1] ^ (mt[i - 1] >>> 30)) + i) >>> 0;
    let i = 1;
    for (let k = N; k; k--) {
        mt[i] = ((mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1664525)) + seed) >>> 0;   // key [seed], j 0
        if (++i >= N) [mt[0], i] = [mt[N - 1], 1];
    }
    for (let k = N - 1; k; k--) {
        mt[i] = ((mt[i] ^ Math.imul(mt[i - 1] ^ (mt[i - 1] >>> 30), 1566083941)) - i) >>> 0;
        if (++i >= N) [mt[0], i] = [mt[N - 1], 1];
    }
    mt[0] = 0x80000000;
    const next = () => {
        if (mti >= N) {
            for (let k = 0; k < N; k++) {
                const y = (mt[k] & 0x80000000) | (mt[(k + 1) % N] & 0x7fffffff);
                mt[k] = mt[(k + M) % N] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
            }
            mti = 0;
        }
        let y = mt[mti++];
        y ^= y >>> 11;
        y ^= (y << 7) & 0x9d2c5680;
        y ^= (y << 15) & 0xefc60000;
        y ^= y >>> 18;
        return y >>> 0;
    };
    return () => ((next() >>> 5) * 67108864 + (next() >>> 6)) / 9007199254740992;
}

// shortcut: a tie of Python round() goes to even, toFixed goes up; no value of seed 7 is a tie (the JSON of the
// FreeMoCap session gave the same 300 frames, 2026-12-08); handle ties if the seed or the layout changes
const round = (x: number, digits: number) => Number(x.toFixed(digits));

const B: Record<string, [number, number]> = {
    head_center: [960, 170], nose: [960, 180], left_eye: [975, 162], right_eye: [945, 162],
    left_ear: [992, 170], right_ear: [928, 170], neck_center: [960, 250],
    left_shoulder: [1030, 275], right_shoulder: [890, 275], left_elbow: [1060, 410], right_elbow: [860, 410],
    left_wrist: [1075, 540], right_wrist: [845, 540], trunk_center: [960, 400], hips_center: [960, 560],
    left_hip: [1005, 560], right_hip: [915, 560], left_knee: [1015, 760], right_knee: [905, 760],
    left_ankle: [1020, 950], right_ankle: [900, 950], left_heel: [1015, 970], right_heel: [905, 970],
    left_big_toe: [1050, 985], right_big_toe: [870, 985], left_small_toe: [1040, 985], right_small_toe: [880, 985],
};

/** base() of the generator: the standing layout, in image pixels. */
function base(name: string): [number, number] {
    const [grp, p] = name.split('/');
    if (grp === 'body') return B[p];
    if (grp === 'face') {
        const i = Number(p.split('-')[1]);
        const [cx, cy] = [960, 175];
        if (i < 17) {
            const a = Math.PI * (i / 16);
            return [cx + 45 * Math.cos(a) * -1, cy + 20 + 50 * Math.sin(a)];
        }
        if (i < 27) return [cx - 40 + (i - 17) * 8, cy - 28];
        if (i < 36) return [cx + (i - 31) * 5, cy - 5 + ((i - 27) % 5) * 6];
        if (i < 48) {
            const a = ((i - 36) / 6) * Math.PI;
            const s = i < 42 ? -1 : 1;
            return [cx + s * 22 + 8 * Math.cos(a), cy - 12 + 4 * Math.sin(a)];
        }
        const a = (((i - 48) / 20) * 2) * Math.PI;
        return [cx + 16 * Math.cos(a), cy + 38 + 6 * Math.sin(a)];
    }
    const [wx, wy] = B[(grp === 'left_hand' ? 'left' : 'right') + '_wrist'];
    const sgn = grp === 'left_hand' ? 1 : -1;
    if (p === 'wrist') return [wx, wy + 8];
    const f = ['thumb', 'index', 'middle', 'ring', 'pinky'].findIndex(v => p.startsWith(v));
    const k = ({cmc: 1, mcp: f ? 1 : 2, ip: 3, pip: 2, dip: 3, tip: 4} as Record<string, number>)[p.split('_').at(-1)!];
    return [wx + (f - 2) * -sgn * 6, wy + 10 + k * 12 + (f ? 0 : k * 2)];
}

/** The synthetic skeleton of the generator: 300 frames of 1920 x 1080, seed 7. */
export function syntheticSkeleton(): SyntheticSkeletonJson {
    const [W, H, frameCount] = [1920, 1080, 300];
    const random = pythonRandom(7);
    const uniform = (a: number, b: number) => a + (b - a) * random();
    const rows0 = NAMES.map(base);
    const phase = NAMES.map(() => uniform(0, 6.28));
    const frames: (number | null)[][][] = [];
    for (let t = 0; t < frameCount; t++) {
        const sway = 12 * Math.sin(t / 40);
        frames.push(rows0.map(([x, y], i) => {
            const arm = /wrist|hand|elbow/.test(NAMES[i]);
            const dx = sway + (arm ? 25 * Math.sin(t / 15 + phase[i] * 0.1) : 0) + 1.5 * Math.sin(t / 3 + phase[i]);
            const dy = 6 * Math.sin(t / 25) + (arm ? 15 * Math.cos(t / 15) : 0) + 1.5 * Math.cos(t / 3 + phase[i]);
            const low = random() < 0.03;
            const conf = round(low ? uniform(0.05, 0.3) : uniform(0.6, 0.99), 2);
            const miss = random() < 0.005;   // a few non-finite points: the real filter drops these
            return miss ? [null, null, conf] : [round(x + dx, 1), round(y + dy, 1), conf];
        }));
    }
    return {image_width: W, image_height: H, names: NAMES, connections: CONNECTIONS, frames};
}

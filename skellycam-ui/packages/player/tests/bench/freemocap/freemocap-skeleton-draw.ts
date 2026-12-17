// freemocap-skeleton-draw.ts: the skeleton overlay of FreeMoCap, as a draw callback of the tile, for the benchmark
// T-PLAY-106 (specs/player.md 8.3, 12.3; ADR-ASB7).
//
// Source: freemocap, file freemocap-ui/src/services/server/server-helpers/image-overlay/skeleton-overlay-renderer.ts,
//   commit a4636199 (branch dom/sidecars-pipelines-jpegs), with the helpers of image-overlay-system.ts (drawText)
//   and skeleton-types.ts. The FreeMoCap session made this copy on 2026-12-08. Body tracker only: one DETECTIONS
//   point layer, no landmark or box layers.
// Changed here: the types TileDrawInfo and TileDraw come from the player module, not from a local copy.
//
// Left out:
//   - the OffscreenCanvas, prepareCanvas, clearRect, drawImage and createBitmap (the tile draws the image);
//   - snapshotEqual of prepareLayer: the prepared layer is reused when names, columns and connections are the
//     same array objects (the real app keeps the identity of unchanged metadata, then snapshotEqual is cheap);
//   - landmark (REPROJECTIONS) and box layers, connectionGroups, and the wrist tracker-id label;
//     none of them applies to the default body detector.
// Same as the real code: lines first, then dots, only finite points, no use of the visibility column,
// scale = width / image_width.
import type {TileDraw} from '../../../index.ts';


/** One frame, as freemocap's OverlayFrame DETECTIONS layer plus the observation header. */
export interface SkeletonTileData {
    frame_number: number;
    image_width: number;
    image_height: number;
    names: readonly string[];
    columns: readonly string[];            // contains 'x', 'y', 'visibility'
    connections: readonly (readonly [string, string])[];
    data: Float32Array;                    // row-major, names.length * columns.length
}

export interface SyntheticSkeletonJson {
    image_width: number;
    image_height: number;
    names: string[];
    connections: [string, string][];
    frames: (number | null)[][][];         // frames[f][row] = [x, y, confidence]; null = missing
}

// The real app gets Float32Array `data` already decoded from the message (CBOR) and shares names/columns/
// connections across frames. Here the Float32Array of each frame is built once on first use and cached, so
// call frameData for every frame BEFORE timing; later calls cost a lookup only.
const columns = ['x', 'y', 'visibility'] as const;
const frameCache = new WeakMap<SyntheticSkeletonJson, SkeletonTileData[]>();
export function frameData(json: SyntheticSkeletonJson, frameIndex: number): SkeletonTileData {
    let cache = frameCache.get(json);
    if (!cache) { cache = []; frameCache.set(json, cache); }
    let value = cache[frameIndex];
    if (!value) {
        const rows = json.frames[frameIndex];
        const data = new Float32Array(rows.length * 3);
        rows.forEach((r, i) => { data[i * 3] = r[0] ?? NaN; data[i * 3 + 1] = r[1] ?? NaN; data[i * 3 + 2] = r[2] ?? 0; });
        value = cache[frameIndex] = {
            frame_number: frameIndex, image_width: json.image_width, image_height: json.image_height,
            names: json.names, columns, connections: json.connections, data,
        };
    }
    return value;
}

interface DrawStyle {
    pointColor: string; pointStroke: string; pointRadius: number;
    lineColor: string; lineWidth: number;
    labelColor: string; labelStroke: string; labelFontSize: number; showLabels: boolean;
}

interface PreparedOverlay {
    names: readonly string[];
    columns: readonly string[];
    connections: readonly (readonly [string, string])[];
    styles: DrawStyle[];
    edges: Int32Array;
    edgeStyles: DrawStyle[];
    offsets: number[];
}

const TEXT_STROKE = '#111';

type Side = 'left' | 'right' | 'center';
function classifySide(name: string): Side {
    const lc = name.toLowerCase();
    if (lc.includes('left') || lc.endsWith('.l')) return 'left';
    if (lc.includes('right') || lc.endsWith('.r')) return 'right';
    return 'center';
}
function classifyHand(name: string): 'left_hand' | 'right_hand' | null {
    const lc = name.toLowerCase();
    if (!/hand|thumb|index|middle|ring|pinky|finger|little/.test(lc)) return null;
    if (lc.startsWith('left_') || lc.endsWith('.l')) return 'left_hand';
    if (lc.startsWith('right_') || lc.endsWith('.r')) return 'right_hand';
    return null;
}
function classifyFace(name: string): boolean {
    const lc = name.toLowerCase();
    return /eye|ear|nose|jaw|mouth/.test(lc) || lc.startsWith('face');
}

const bodyStyleCenter: DrawStyle = {
    pointColor: '#00AA00', pointStroke: '#008800', pointRadius: 4,
    lineColor: 'rgba(20, 255, 20, 0.6)', lineWidth: 2,
    labelColor: '#00AA00', labelStroke: TEXT_STROKE, labelFontSize: 8, showLabels: false,
};
const bodyStyleRight: DrawStyle = {
    pointColor: '#FF4444', pointStroke: '#AA0000', pointRadius: 4,
    lineColor: 'rgba(255, 68, 68, 0.6)', lineWidth: 2,
    labelColor: '#FF4444', labelStroke: TEXT_STROKE, labelFontSize: 8, showLabels: false,
};
const bodyStyleLeft: DrawStyle = {
    pointColor: '#4488FF', pointStroke: '#0044AA', pointRadius: 4,
    lineColor: 'rgba(68, 136, 255, 0.6)', lineWidth: 2,
    labelColor: '#4488FF', labelStroke: TEXT_STROKE, labelFontSize: 8, showLabels: false,
};
const rightHandStyle: DrawStyle = {
    pointColor: '#FF6400', pointStroke: '#AA4400', pointRadius: 2,
    lineColor: '#FF6400', lineWidth: 1,
    labelColor: '#FF6400', labelStroke: TEXT_STROKE, labelFontSize: 8, showLabels: false,
};
const leftHandStyle: DrawStyle = {
    pointColor: '#00AAFF', pointStroke: '#0066AA', pointRadius: 2,
    lineColor: '#00AAFF', lineWidth: 1,
    labelColor: '#00AAFF', labelStroke: TEXT_STROKE, labelFontSize: 8, showLabels: false,
};
const faceStyle: DrawStyle = {
    pointColor: '#FFD700', pointStroke: '#AA9900', pointRadius: 1,
    lineColor: '#FFD700', lineWidth: 1,
    labelColor: '#FFD700', labelStroke: TEXT_STROKE, labelFontSize: 6, showLabels: false,
};

function styleFor(name: string): DrawStyle {
    if (classifyFace(name)) return faceStyle;
    const hand = classifyHand(name);
    if (hand === 'left_hand') return leftHandStyle;
    if (hand === 'right_hand') return rightHandStyle;
    const side = classifySide(name);
    if (side === 'left') return bodyStyleLeft;
    if (side === 'right') return bodyStyleRight;
    return bodyStyleCenter;
}

let prepared: PreparedOverlay | null = null;

function prepareLayer(values: SkeletonTileData): PreparedOverlay {
    if (values.data.length !== values.names.length * values.columns.length)
        throw new Error('Camera overlay values do not match their declared layout');
    const previous = prepared;
    if (previous && previous.names === values.names && previous.columns === values.columns
        && previous.connections === values.connections) return previous;
    if (new Set(values.columns).size !== values.columns.length) throw new Error('Camera overlay components must be unique');
    const components = ['x', 'y', 'visibility'];
    const offsets = components.map(component => values.columns.indexOf(component));
    if (offsets.some(offset => offset < 0)) throw new Error('Camera overlay is missing required components');
    const styles = values.names.map(name => styleFor(name));
    const rowsByName = new Map(values.names.map((name, row) => [name, row] as [string, number]));
    const declaredEdges = values.connections.map(pair => ({pair, color: undefined as string | undefined}));
    const edges = new Int32Array(declaredEdges.length * 2), edgeStyles: DrawStyle[] = [];
    declaredEdges.forEach(({pair: [first, second], color}, index) => {
        edges[index * 2] = rowsByName.get(first) ?? -1;
        edges[index * 2 + 1] = rowsByName.get(second) ?? -1;
        const firstStyle = styleFor(first);
        const style = firstStyle === bodyStyleCenter ? styleFor(second) : firstStyle;
        edgeStyles.push(color ? {...style, lineColor: color} : style);
    });
    return prepared = {names: values.names, columns: values.columns, connections: values.connections,
        styles, edges, edgeStyles, offsets};
}

function drawText(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, fontSize: number,
                  fillColor: string, strokeColor: string, strokeWidth: number, fontWeight: string = 'normal'): void {
    ctx.font = `${fontWeight} ${fontSize}px Arial, sans-serif`;
    ctx.textBaseline = 'middle';
    ctx.strokeStyle = strokeColor;
    ctx.lineWidth = strokeWidth + 2;
    ctx.strokeText(text, x, y);
    ctx.fillStyle = fillColor;
    ctx.fillText(text, x, y);
}

function drawPointLayer(ctx: CanvasRenderingContext2D, values: SkeletonTileData, scaleX: number, scaleY: number): number {
    const prep = prepareLayer(values);
    const {data, names, columns} = values, stride = columns.length;
    const [xOffset, yOffset] = prep.offsets;
    for (let edge = 0; edge < prep.edgeStyles.length; edge++) {
        const first = prep.edges[edge * 2], second = prep.edges[edge * 2 + 1];
        if (first < 0 || second < 0) continue;
        const x1 = data[first * stride + xOffset] * scaleX, y1 = data[first * stride + yOffset] * scaleY;
        const x2 = data[second * stride + xOffset] * scaleX, y2 = data[second * stride + yOffset] * scaleY;
        if (!Number.isFinite(x1) || !Number.isFinite(y1) || !Number.isFinite(x2) || !Number.isFinite(y2)) continue;
        const style = prep.edgeStyles[edge];
        ctx.strokeStyle = style.lineColor; ctx.lineWidth = style.lineWidth;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    }
    let finiteCount = 0;
    for (let row = 0; row < names.length; row++) {
        const x = data[row * stride + xOffset] * scaleX, y = data[row * stride + yOffset] * scaleY;
        if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
        finiteCount++;
        const style = prep.styles[row];
        ctx.beginPath(); ctx.arc(x, y, style.pointRadius, 0, Math.PI * 2);
        ctx.fillStyle = style.pointColor; ctx.fill();
        ctx.strokeStyle = style.pointStroke; ctx.lineWidth = 2; ctx.stroke();
    }
    return finiteCount;
}

function drawStats(ctx: CanvasRenderingContext2D, frameNumber: number, kp: number, lm: number): void {
    const fontSize = 11;
    const lineHeight = 16;
    const pad = 8;
    const glyphRadius = 3;
    const glyphX = 6 + pad + glyphRadius;
    const textX = glyphX + glyphRadius + 6;

    const rows: { glyph: 'dot' | 'ring' | null; label: string }[] = [
        { glyph: 'dot', label: `${kp} keypoints` },
        { glyph: 'ring', label: `${lm} landmarks` },
        { glyph: null, label: `frame ${frameNumber}` },
    ];

    const textWidth = (s: string): number => s.length * (fontSize * 0.6);
    const maxLabelWidth = Math.max(...rows.map((r) => textWidth(r.label)));
    const bgWidth = textX + maxLabelWidth + pad;
    const bgHeight = pad * 2 + rows.length * lineHeight;

    ctx.fillStyle = 'rgba(0, 0, 0, 0.55)';
    ctx.fillRect(6, 6, bgWidth, bgHeight);

    rows.forEach((row, i) => {
        const rowY = 6 + pad + i * lineHeight + lineHeight / 2;
        if (row.glyph === 'dot') {
            ctx.fillStyle = '#FFFFFF';
            ctx.beginPath();
            ctx.arc(glyphX, rowY, glyphRadius, 0, Math.PI * 2);
            ctx.fill();
        } else if (row.glyph === 'ring') {
            ctx.strokeStyle = '#FFFFFF';
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.arc(glyphX, rowY, glyphRadius, 0, Math.PI * 2);
            ctx.stroke();
        }
        drawText(ctx, row.label, textX, rowY, fontSize, '#DDDDDD', '#111111', 2);
    });
}

export const freemocapSkeletonDraw: TileDraw = (ctx, info) => {
    const observation = info.data as SkeletonTileData | null;
    if (!observation) return;
    // prepareCanvas scale rule: width / declared overlay image_width
    let scaleX = 1, scaleY = 1;
    if (observation.image_width && observation.image_height && observation.image_width > 0 && observation.image_height > 0) {
        scaleX = info.width / observation.image_width;
        scaleY = info.height / observation.image_height;
    }
    ctx.save();
    try {
        const keypointCount = drawPointLayer(ctx, observation, scaleX, scaleY);
        drawStats(ctx, observation.frame_number, keypointCount, 0);
    } finally {
        ctx.restore();
    }
};

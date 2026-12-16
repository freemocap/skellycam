// Type imports only: the node unit test loads this file directly.
import type { CameraFailure } from '../../../services/server/server-contract.ts';

interface LabelledCamera { id: string; index: number; name: string }

/** The camera label of rows, tiles and error texts: "Camera <n> · <name>" (Q13 of ADR-VYS7). */
export function cameraLabel(camera: LabelledCamera): string {
    return `Camera ${camera.index} · ${camera.name}`;
}

/**
 * The label on a tile: "Cam <n> · <name>" (Q1368 of ADR-WAD0). The player builds the same text in its own
 * `packages/player/clock/clock.ts` (`tileLabelText`), because it imports nothing from the store: change both together.
 */
export function shortCameraLabel(camera: LabelledCamera): string {
    return `Cam ${camera.index} · ${camera.name}`;
}

/**
 * Replace each known camera id that "camera", "cameras" or "Camera" leads, or that is in a list such a word starts
 * ("cameras a, b and c", "recording cameras: a, b"), by its label; drop the word, but keep "cameras:" (1.8).
 * An id with no such word stays: ids are short hex texts that also occur in numbers, GUIDs and codes.
 */
export function labelText(text: string, cameras: LabelledCamera[]): string {
    if (cameras.length === 0) return text;
    const id = `(?:${cameras.map(cam => cam.id.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})(?!\\w)`;
    const named = new RegExp(`\\b([Cc]ameras?)(:?) (${id}(?:(?:, and |, | and )${id})*)`, 'g');
    const oneId = new RegExp(`(?<!\\w)${id}`, 'g');
    return text.replace(named, (_match, word: string, colon: string, list: string) => {
        const labels = list.replace(oneId, found => cameraLabel(cameras.find(cam => cam.id === found)!));
        return colon ? `${word}: ${labels}` : labels;
    });
}

/**
 * The parts of the failure text of the row and of the tile (preview-4b.md 5.6). A `rate-low` failure with its two rates
 * gives them with 2 decimals, and the declared rate of its hint with no needless decimals (30, 29.97); each other
 * failure, and a `rate-low` failure of an older server with no rates, gives its reason with the camera labels and a
 * full stop.
 */
export function failureParts(
    failure: Omit<CameraFailure, 'camera_id'>,
    cameras: LabelledCamera[],
): { stage: string; reason?: string; rates?: { declared: string; measured: string; hintFps: string } } {
    const { stage, code, declared_fps: declared, measured_fps: measured } = failure;
    if (code === 'rate-low' && typeof declared === 'number' && typeof measured === 'number') {
        return { stage, rates: { declared: declared.toFixed(2), measured: measured.toFixed(2), hintFps: String(Number(declared.toFixed(2))) } };
    }
    const reason = labelText(failure.reason, cameras);
    return { stage, reason: /[.!?]$/.test(reason) ? reason : `${reason}.` };
}

/** The USB link chip of a camera row as i18n keys (camera-requests.md 3.5); null for a detection with no usb_link. */
export function linkChip(deviceInfo: { virtual?: boolean; usbLink?: string }): { text: string; tooltip: string } | null {
    if (deviceInfo.virtual) return { text: 'usbLinkVirtual', tooltip: 'usbLinkVirtualTooltip' };
    if (deviceInfo.usbLink === undefined) return null;
    const speed = { 'USB 1': 'usbLink1', 'USB 2': 'usbLink2', 'USB 3': 'usbLink3' }[deviceInfo.usbLink] ?? 'usbLinkUnknown';
    return { text: speed, tooltip: `${speed}Tooltip` };
}

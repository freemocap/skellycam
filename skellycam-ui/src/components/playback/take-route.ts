// The route of L1 (specs/player.md section 10): a take folder of the new format opens in the canvas
// player, each other folder in the player of today. It runs before any backend video call.
import {electronTakeFiles, isTakeFolder} from '../../player/index.ts';

/** 'not_allowed': the take handler refuses the folder (L7); the user can pick it in the folder dialog. */
export async function routeTake(folderPath: string): Promise<'canvas' | 'video' | 'not_allowed'> {
    let files;
    try {
        files = await electronTakeFiles(folderPath);
    } catch (e) {
        return String(e).includes('folder not allowed') ? 'not_allowed' : 'video';
    }
    try {
        return (await isTakeFolder(files)) ? 'canvas' : 'video';
    } finally {
        await files.close();
    }
}

/** The route of a click in the recording browser (player.md 10). A listed take whose `open_error` holds a text does
 * not open: no route and no request (a take with the old in-file name, recorder spec 10 item 14). */
export async function openRoute(entry: {path: string; open_error?: string | null}): Promise<{error: string} | 'canvas' | 'video' | 'not_allowed'> {
    if (entry.open_error) return {error: entry.open_error};
    return entry.path ? routeTake(entry.path) : 'video';
}

/** A picked folder path with no trailing separator; a root (`D:\`, `/`) stays a root, so it stays absolute. White
 * space stays: it is part of a folder name. */
export const trimFolder = (folder: string) => folder.replace(/([^:\\/])[\\/]+$/, '$1');

/** The last part of a folder path (player.md 5.10); a root shows as itself. */
export function folderNameOf(folder: string): string {
    const trimmed = trimFolder(folder);
    return trimmed.slice(Math.max(trimmed.lastIndexOf('/'), trimmed.lastIndexOf('\\')) + 1) || trimmed;
}

/** The message of an error of a click on a recently opened folder (player.md 5.10): its i18n key, its English text,
 * and whether the entry stays in the list; null for no message ("folder not allowed" from a stale list). */
export function recentOpenMessage(error: unknown): {key: string; text: string; keep: boolean} | null {
    const e = String(error);
    if (e.includes('folder gone')) return {key: 'recentFolderGone', keep: false,
        text: 'This folder no longer exists or was moved. It was removed from Recently Opened.'};
    if (e.includes('drive not connected')) return {key: 'recentDriveNotConnected', keep: true,
        text: 'The drive of this folder is not connected. Connect it and try again.'};
    if (e.includes('drive cannot be read')) return {key: 'recentDriveUnreadable', keep: true,
        text: 'The drive of this folder cannot be read now: it may have no media, be locked, or deny access. It stays in Recently Opened.'};
    if (e.includes('folder cannot be opened')) return {key: 'recentFolderCannotOpen', keep: true,
        text: 'This folder cannot be opened now: there is no access to it, or it is in use. It stays in Recently Opened.'};
    return null;
}

export async function chooseTakePlayer(folderPath: string): Promise<'canvas' | 'video'> {
    return (await routeTake(folderPath)) === 'canvas' ? 'canvas' : 'video';
}

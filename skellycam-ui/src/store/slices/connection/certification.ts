// Only relative imports: the node unit test loads this file directly.
import type { CertifyState } from '../../../certify-app/types.ts';

/** The `certification` of the current snapshot (specs/certify.md 22.4 item 2): each snapshot replaces it, and no
 * snapshot (a disconnect) clears it, so the screens show only the server's current facts. */
export const certificationAfter = (snapshot: object | null): CertifyState | null =>
    ((snapshot as { certification?: CertifyState | null } | null)?.certification ?? null);

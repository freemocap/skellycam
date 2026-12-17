// The FreeMoCap form of the values that the tests of the certify screens need: its state has `items` (its EP and GPU
// pairs), and its pair label names them, as `pairLabel` of FreeMoCap `services/server/execution-providers.ts` does.
import type {CertificationPair, CertifyState} from '../../types.ts';

export interface CertificationItem {
    execution_provider: string; device_key?: string; label?: string; device_name?: string; certified?: boolean; usable?: boolean;
}
export type Certification = CertifyState & {items: CertificationItem[]};

export function pairLabel(pair: CertificationPair, items: readonly CertificationItem[] = []): string {
    const item = items.find(({execution_provider, device_key}) => execution_provider === pair.execution_provider && device_key === pair.device_key);
    return `${item?.label ?? pair.execution_provider} on ${item?.device_name ?? pair.device_key ?? 'its device'}`;
}

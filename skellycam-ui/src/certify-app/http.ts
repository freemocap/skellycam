/**
 * The requests of the certify screens. `baseUrl` is the app's base of the `/certify` routes (freemocap:
 * `<server>/freemocap`), so the same paths work in each app.
 */

/** The server's words of a refusal: a copy of freemocap's `describeError`, as the folder takes no file of the app. */
export function describeError(details: unknown): string {
    if (typeof details === 'string') return details;
    if (Array.isArray(details)) return details.map(describeError).filter(Boolean).join('\n');
    if (details !== null && typeof details === 'object') {
        const entry = details as Record<string, unknown>;
        // This refusal has no message of the server, only its code and the run that holds the recording.
        if (entry.code === 'recording_busy') return 'The recording is in use by a run.';
        if (typeof entry.msg === 'string') {
            const path = Array.isArray(entry.loc) ? entry.loc.join('.') : '';
            return path ? `${path}: ${entry.msg}` : entry.msg;
        }
        for (const key of ['detail', 'message', 'error']) {
            if (entry[key] != null) {
                const description = describeError(entry[key]);
                if (description) return description;
            }
        }
        return JSON.stringify(details);
    }
    return details == null ? '' : String(details);
}

/** One request to a `/certify` route, with a JSON body when one is given. */
export function certifyRequest(baseUrl: string, path: string, request: typeof fetch,
    {method = 'GET', body, query, signal}: {method?: string; body?: unknown; query?: Record<string, string>; signal?: AbortSignal} = {}):
    Promise<Response> {
    const search = query && Object.keys(query).length ? `?${new URLSearchParams(query)}` : '';
    return request(`${baseUrl.replace(/\/$/, '')}/certify/${path}${search}`, {method, signal,
        ...(body === undefined ? {} : {body: JSON.stringify(body), headers: {'Content-Type': 'application/json'}})});
}

/** Ask the running check to stop; the server's state shows when and how it ended. */
export async function requestQuickCheckCancel(baseUrl: string, request: typeof fetch = fetch): Promise<void> {
    const response = await certifyRequest(baseUrl, 'quick_check', request, {method: 'DELETE'});
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
}

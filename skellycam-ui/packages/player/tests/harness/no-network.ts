// The first import of each harness page (ADR-8HHG): no request of the page goes to a server that the test did not
// start. The real fetch gets an http or https URL only for the origin that the page allowed (the ui_server.py of the
// test). Any other one rejects, so a fake answer that a test did not install sends nothing to a real server, and the
// test fails. The main process blocks the rest.
const PRODUCT_PORT = '53117';

const real = window.fetch.bind(window);
let allowedOrigin: string | null = null;

/** Let the real fetch reach `origin` (`http://127.0.0.1:<port>`, the ui_server.py of the test), never port 53117. */
export function allowServerOrigin(origin: string): void {
    const url = new URL(origin);
    if (url.port === PRODUCT_PORT) throw new Error('never the port of the product server');
    allowedOrigin = url.origin;
}

window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(input instanceof Request ? input.url : String(input), location.href);
    if (/^https?:$/.test(url.protocol) && url.origin !== allowedOrigin) {
        const method = init?.method ?? (input instanceof Request ? input.method : 'GET');
        // kept by the main process too, so the close of the app fails the test also when the product swallows the error
        (window as unknown as {harnessIpc?: {send(channel: string, entry: string): void}}).harnessIpc?.send('harness:outside', `${method} ${url.href} (refused by the fetch of the page)`);
        return Promise.reject(new Error(`harness page: no fake answer for ${method} ${url.href}; a browser test sends no request outside its harness`));
    }
    return real(input, init);
};

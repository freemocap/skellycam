import { placeTooltip } from './tooltip-place';

// The hosts of a hover tooltip: the selectors of the hover rules of tooltips.css
const HOSTS = '.icon-button, .button-sm-group, .tooltip-wrapper, .stats-th, .stats-source-cell';
const SOURCE = '.tooltip-container:not(.prompt-tooltip-container)';

let installed = false;

/**
 * The one tooltip layer (camera-requests.md 1.8, Q1049 of ADR-H6MG). Each hover tooltip stays in its host, hidden by
 * tooltips.css; at a hover or a keyboard focus of the host, this layer at the end of the body shows a copy of its
 * DOM nodes (never parsed HTML), placed by `placeTooltip` inside the window, so that no panel cuts it.
 * Each component that renders a `.tooltip-container` calls it once; later calls do nothing.
 */
export function installTooltipLayer(): void {
    if (installed || typeof document === 'undefined') return;
    installed = true;
    const layer = document.createElement('div');
    layer.setAttribute('role', 'tooltip');
    layer.hidden = true;
    let host: Element | null = null;
    const observer = new MutationObserver(() => { if (host) show(host); });  // a text that changes while it shows

    const sourceOf = (h: Element) => [...h.querySelectorAll(SOURCE)].find(t => t.closest(HOSTS) === h) ?? null;
    const hostOf = (target: EventTarget | null): Element | null => {
        let h = target instanceof Element ? target.closest(HOSTS) : null;
        while (h && !sourceOf(h)) h = h.parentElement?.closest(HOSTS) ?? null;
        return h;
    };

    function hide(): void {
        host = null;
        observer.disconnect();
        layer.hidden = true;
        layer.replaceChildren();
    }

    function show(h: Element): void {
        const source = sourceOf(h);
        if (!source || !h.isConnected || !(source.textContent ?? '').trim()) { hide(); return; }
        if (!layer.isConnected) document.body.appendChild(layer);
        host = h;
        observer.disconnect();
        layer.className = ['tooltip-layer', ...[...source.classList].filter(c => c !== 'tooltip-container' && !c.startsWith('pos-'))].join(' ');
        layer.replaceChildren(...[...source.childNodes].map(node => node.cloneNode(true)));
        layer.hidden = false;
        layer.style.visibility = 'hidden';
        layer.style.left = '0px';
        layer.style.top = '0px';
        const size = layer.getBoundingClientRect();
        const position = [...source.classList].find(c => c.startsWith('pos-')) ?? 'pos-bottom';
        const view = document.documentElement;
        const p = placeTooltip(h.getBoundingClientRect(), { width: size.width, height: size.height },
                               { width: view.clientWidth, height: view.clientHeight }, position);
        layer.style.left = `${p.left}px`;
        layer.style.top = `${p.top}px`;
        layer.dataset.side = p.side;
        layer.style.setProperty('--tooltip-arrow', `${p.arrow}px`);
        layer.style.visibility = '';
        observer.observe(source, { subtree: true, childList: true, characterData: true });
    }

    const enter = (e: Event) => {
        const h = hostOf(e.target);
        if (h && h !== host) show(h);
        else if (!h && host && !host.isConnected) hide();  // its host left the page with no pointerout
    };
    const leave = (e: Event) => {  // only a pointer or a focus that leaves the host hides it
        const to = (e as PointerEvent | FocusEvent).relatedTarget;
        if (host && e.target instanceof Node && host.contains(e.target) && !(to instanceof Node && host.contains(to))) hide();
    };
    document.addEventListener('pointerover', enter, true);
    document.addEventListener('focusin', enter, true);
    document.addEventListener('pointerout', leave, true);
    document.addEventListener('focusout', leave, true);
    document.addEventListener('keydown', e => { if (e.key === 'Escape') hide(); }, true);
    // A scroll (also the one of a focus that brings its button into view) or a resize places it again
    const placeAgain = () => { if (host) show(host); };
    document.addEventListener('scroll', placeAgain, true);
    window.addEventListener('resize', placeAgain);
}

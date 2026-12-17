// The harness page `dropdown`: NameDropdownSelector inside a real Modal whose body scrolls (ADR-M8NG). The tests read
// `window.dropdown.chosen` (each `onChange` value) and `window.dropdown.closed` (each `onClose` of the Modal).
import '@skellycam/player/tests/harness/no-network.ts';   // first: no request leaves the page (ADR-8HHG)
import ReactDOM from 'react-dom/client';
import '@/index.css';
import {Modal, NameDropdownSelector} from '@skellycam/style';

declare global {
    interface Window {dropdown: {chosen: string[]; closed: number}}
}
window.dropdown = {chosen: [], closed: 0};

const ICON_OPTIONS = [
    'first',
    {value: 'cloud', label: 'Cloud model', iconClass: 'download-icon', iconLabel: 'Downloaded from the cloud'},
    {value: 'local', label: 'Local model'},
];

function Page() {
    return <Modal open title="Dropdown harness" size="md" onClose={() => { window.dropdown.closed++; }}>
        {/* A tall block above the selectors: the body must scroll to reach them, and the list must not be cut off. */}
        <div style={{height: 500}}>Scroll down</div>
        <NameDropdownSelector ariaLabel="Model" options={ICON_OPTIONS} initialValue="first"
                              onChange={value => window.dropdown.chosen.push(value)}/>
        <NameDropdownSelector ariaLabel="Plain" options={['alpha', 'beta']} initialValue="alpha"
                              onChange={value => window.dropdown.chosen.push(value)}/>
        <div style={{height: 100}}/>
    </Modal>;
}

ReactDOM.createRoot(document.getElementById('root')!).render(<Page/>);

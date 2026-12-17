// The harness page `dropdown`: NameDropdownSelector inside a real Modal whose body scrolls (ADR-M8NG), with the button kinds
// of a dialog footer and an enabled and a disabled Checkbox. The tests read
// `window.dropdown.chosen` (each `onChange` value) and `window.dropdown.closed` (each `onClose` of the Modal).
import '@skellycam/player/tests/harness/no-network.ts';   // first: no request leaves the page (ADR-8HHG)
import ReactDOM from 'react-dom/client';
import '@/index.css';
import {ButtonSm, Checkbox, Modal, NameDropdownSelector} from '@skellycam/style';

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
    // The footer holds the button kinds of a dialog footer, so a test can compare their heights.
    const footer = <>
        <ButtonSm text="Secondary" buttonType="secondary" className="probe-secondary"/>
        <ButtonSm text="Primary" textColor="text-white" className="primary accent probe-accent"/>
        <ButtonSm text="Quiet" className="probe-plain"/>
    </>;
    return <Modal open title="Dropdown harness" size="md" footer={footer} onClose={() => { window.dropdown.closed++; }}>
        <Checkbox label="Enabled box" checked onChange={() => {}}/>
        <Checkbox label="Disabled box" checked disabled onChange={() => {}}/>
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

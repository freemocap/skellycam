import React from 'react';
import {type Block, parseInline, parseReportMarkdown, resultTone, warnedCameras} from './report-markdown.ts';
import './certification-sections.css';

const line = (text: string) => parseInline(text).map((part, index) => part.kind === 'bold' ? <strong key={index}>{part.text}</strong>
    : part.kind === 'code' ? <code key={index} className="font-mono">{part.text}</code> : part.text);

// Colour only: the text stays the file's text, as sent (owner, Q306, ADR-3BJ7).
const TONE = {pass: 'text-success', warning: 'report-tone-warning', fail: 'text-error'} as const;

function BlockView({block, warned}: {block: Block; warned: ReadonlySet<string>}) {
    switch (block.kind) {
        case 'heading': return block.level === 1 ? <h2 className="text-white report-heading-1">{line(block.text)}</h2>
            : <h3 className="text-white report-heading-2">{line(block.text)}</h3>;
        case 'paragraph': return <p className="text sm text-white">{block.lines.map((text, index) =>
            <React.Fragment key={index}>{index > 0 && <br/>}{line(text)}</React.Fragment>)}</p>;
        case 'list': return <ul className="text sm text-white report-list">
            {block.items.map((item, index) => <li key={index}>{line(item)}</li>)}</ul>;
        case 'quote': return <blockquote className="text sm text-gray report-quote">
            {block.lines.map((text, index) => <React.Fragment key={index}>{index > 0 && <br/>}{line(text)}</React.Fragment>)}</blockquote>;
        case 'table': return <table className="data-table report-table text-white">
            <thead><tr>{block.header.map((text, index) => <th key={index}>{line(text)}</th>)}</tr></thead>
            <tbody>{block.rows.map((row, rowIndex) => <tr key={rowIndex}>
                {row.map((text, index) => {
                    const tone = resultTone(block, row, index, warned);
                    return <td key={index} className={tone ? TONE[tone] : undefined}>{line(text)}</td>;
                })}</tr>)}</tbody>
        </table>;
        case 'code': return <pre className="text sm text-white bg-dark p-1 br-1 font-mono pre-wrap-anywhere report-code">{block.text}</pre>;
    }
}

/** The report file as written by the server, read as Markdown: the summary on top, the data block (own scroll) below.
 * Result cells are coloured: pass green, fail red, a camera that the dialog shows as a warning yellow. */
export function ReportMarkdown({text}: {text: string}) {
    const blocks = parseReportMarkdown(text);
    const warned = warnedCameras(blocks);
    return <div className="flex flex-col gap-2">{blocks.map((block, index) => <BlockView key={index} block={block} warned={warned}/>)}</div>;
}

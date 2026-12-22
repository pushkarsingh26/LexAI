import { createPortal } from 'react-dom'
import { useEffect } from 'react'
import type { FullProvision, Thread } from './api'
import type { Result } from './Research'

export type Note = Thread & { history: Result[]; pins: FullProvision[]; generated: string }

function sourceLink(url: string, page: number | null) {
  const link = new URL(url)
  if (page !== null) link.hash = 'page=' + page
  return link.toString()
}

export function PrintableNote({ note }: { note: Note }) {
  useEffect(() => { window.print() }, [note])
  return createPortal(<article className="print-note" aria-label="Printable research note">
    <h1>{note.title}</h1>
    <p>LexAI research note · Generated {note.generated}</p>
    <h2>Saved research</h2>
    {!note.history.length && <p>No saved questions or answers.</p>}
    {note.history.map(entry => <section key={entry.answer_id}>
      <h3>{entry.question}</h3>
      <p className={entry.status === 'unsupported' ? 'print-refusal' : ''}>
        <strong>{entry.status === 'unsupported' ? 'Refusal — insufficient evidence' : 'Supported answer'}</strong>
      </p>
      <p className="print-text">{entry.answer}</p>
      {entry.citations.map((citation, index) => <div key={index} className="print-citation">
        <strong>{citation.document_title} · {citation.provision_type} {citation.provision_number} · {citation.heading}</strong>
        <p>{citation.document_version} · {citation.provision_id}</p>
        <blockquote className="print-text">{citation.excerpt}</blockquote>
        <a href={sourceLink(citation.source_url, citation.page_start)}>{sourceLink(citation.source_url, citation.page_start)}</a>
      </div>)}
    </section>)}
    <h2>Pinned provisions</h2>
    {!note.pins.length && <p>No pinned provisions.</p>}
    {note.pins.map(pin => <section key={pin.id}>
      <h3>{pin.provenance.document_title} · {pin.provision_type} {pin.provision_number} · {pin.heading}</h3>
      <p>{pin.provenance.document_version} · {pin.id}</p>
      <a href={sourceLink(pin.provenance.source_url, pin.page_start)}>{sourceLink(pin.provenance.source_url, pin.page_start)}</a>
      <p className="print-text">{pin.text}</p>
    </section>)}
  </article>, document.body)
}

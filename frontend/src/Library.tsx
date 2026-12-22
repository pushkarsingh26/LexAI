import { useEffect, useState, type FormEvent } from 'react'
import { button, input, request, type Document, type FullProvision, type Provision } from './api'

export function ProvisionReader({ base, id, pinned, onPin }: {
  base: string; id: string; pinned: boolean; onPin?: (id: string) => Promise<void>
}) {
  const [data, setData] = useState<FullProvision | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    let active = true
    request<FullProvision>(base, '/sections/' + encodeURIComponent(id))
      .then(value => { if (active) setData(value) })
      .catch(() => { if (active) setError('Unable to load provision.') })
    return () => { active = false }
  }, [base, id])
  async function toggle() {
    if (!onPin) return
    setBusy(true)
    setError('')
    try { await onPin(id) } catch { setError('Unable to update pin.') }
    finally { setBusy(false) }
  }
  if (!data) return <p role={error ? 'alert' : 'status'}>{error || 'Loading provision…'}</p>
  const url = new URL(data.provenance.source_url)
  if (data.page_start !== null) url.hash = 'page=' + data.page_start
  return <article aria-label="Full provision" className="rounded-xl border border-stone-300 bg-white/80 p-5">
    <h2 className="font-serif text-2xl capitalize">{data.provision_type} {data.provision_number} · {data.heading}</h2>
    <p className="mt-2 text-sm">{data.provenance.document_title} · {data.provenance.document_version}</p>
    <div className="my-4 flex flex-wrap items-center gap-3">
      <a className="text-[#285c50] underline" href={url.toString()} target="_blank" rel="noreferrer">Open official PDF {data.page_start !== null && '(p. ' + data.page_start + ')'}</a>
      {onPin && <button type="button" className={button} disabled={busy} onClick={() => void toggle()}>{pinned ? 'Unpin provision' : 'Pin provision'}</button>}
    </div>
    {error && <p role="alert">{error}</p>}
    <p className="whitespace-pre-wrap break-words leading-relaxed">{data.text}</p>
  </article>
}

function ProvisionList({ rows, open }: { rows: Provision[]; open: (id: string) => void }) {
  return <ul className="space-y-2 py-2">{rows.map(row => <li key={row.id}>
    <button className="text-left text-sm text-[#285c50] underline" onClick={() => open(row.id)}>
      <span className="capitalize">{row.provision_type}</span> {row.provision_number} · {row.heading}
    </button>
  </li>)}</ul>
}

function DocumentTree({ base, document, open }: { base: string; document: Document; open: (id: string) => void }) {
  const [rows, setRows] = useState<Provision[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    request<Provision[]>(base, '/documents/' + document.id + '/sections')
      .then(data => { if (active) setRows(data) }).catch(() => { if (active) setError('Unable to load contents.') })
    return () => { active = false }
  }, [base, document.id])
  const groups = new Map<string, Provision[]>()
  for (const row of rows || []) {
    const label = [row.part_number && 'Part ' + row.part_number,
      row.chapter_number && 'Chapter ' + row.chapter_number + (row.chapter_heading ? ' · ' + row.chapter_heading : '')].filter(Boolean).join(' / ') || 'Provisions'
    const group = groups.get(label) || []
    group.push(row)
    groups.set(label, group)
  }
  return <details className="rounded-lg border border-stone-300 bg-white/70 p-3">
    <summary className="cursor-pointer font-semibold">{document.title}</summary>
    <p className="my-2 text-xs text-stone-600">{document.version}</p>
    <a href={document.download_url} target="_blank" rel="noreferrer" className="text-sm underline">Official PDF</a>
    {error && <p role="alert">{error}</p>}
    {!rows && !error && <p role="status">Loading contents…</p>}
    {rows?.length === 0 && <p>No provisions found.</p>}
    {[...groups].map(([label, group]) => <details key={label} className="mt-3 border-t border-stone-200 pt-2">
      <summary className="cursor-pointer text-sm font-medium">{label}</summary>
      <ProvisionList rows={group} open={open} />
    </details>)}
  </details>
}

export function Library({ base, pins, onPin }: { base: string; pins: Provision[]; onPin?: (id: string) => Promise<void> }) {
  const [documents, setDocuments] = useState<Document[] | null>(null)
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<Provision[] | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [opened, setOpened] = useState('')
  useEffect(() => {
    let active = true
    request<Document[]>(base, '/documents').then(data => { if (active) setDocuments(data) })
      .catch(() => { if (active) setError('Unable to load documents.') })
    return () => { active = false }
  }, [base])
  async function search(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setResults(null)
    try { setResults(await request<Provision[]>(base, '/search?q=' + encodeURIComponent(query.trim()))) }
    catch { setError('Unable to search the library.') }
    finally { setLoading(false) }
  }
  return <section aria-label="Legal library" className="space-y-5">
    <form className="flex flex-wrap gap-2" onSubmit={search}>
      <label htmlFor="library-search" className="w-full font-semibold">Search provisions</label>
      <input id="library-search" className={input + ' flex-1 min-w-36'} value={query} maxLength={1200} onChange={e => setQuery(e.target.value)} placeholder="Keyword, heading or provision ID" required />
      <button className={button} disabled={loading || !query.trim()}>Search</button>
      <button type="button" className={button} disabled={loading} onClick={() => { setQuery(''); setResults(null); setError('') }}>Clear</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {loading && <p role="status">Searching…</p>}
    <div className="grid gap-5 md:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
      <div className="space-y-3">
        {results !== null && <section aria-label="Search results">
          <h2 className="font-semibold">Search results ({results.length})</h2>
          {results.length === 0 && <p>No matching provisions.</p>}
          {documents?.map(document => {
            const rows = results.filter(row => row.document_id === document.id)
            return rows.length > 0 && <div key={document.id} className="mt-3">
              <h3 className="text-sm font-semibold">{document.title}</h3><ProvisionList rows={rows} open={setOpened} />
            </div>
          })}
        </section>}
        <h2 className="font-semibold">Indexed documents</h2>
        {!documents && !error && <p role="status">Loading library…</p>}
        {documents?.length === 0 && <p>No indexed documents.</p>}
        {documents?.map(document => <DocumentTree key={document.id} base={base} document={document} open={setOpened} />)}
      </div>
      {opened && <ProvisionReader key={opened} base={base} id={opened} pinned={pins.some(pin => pin.id === opened)} onPin={onPin} />}
    </div>
  </section>
}

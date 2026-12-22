import { useEffect, useState, type FormEvent } from 'react'
import { SourceLink } from './SourceLink'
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
  const uploaded = data.provenance.legal_status === 'user-uploaded'
  return <article aria-label="Full provision" className="rounded-xl border border-stone-300 bg-white/80 p-5">
    <h2 className="font-serif text-2xl capitalize">{data.provision_type} {data.provision_number} · {data.heading}</h2>
    <p className="mt-2 text-sm">{data.provenance.document_title} · {data.provenance.document_version}</p>
    {uploaded && <p className="mt-2 text-sm font-semibold text-amber-900">Unverified source</p>}
    <div className="my-4 flex flex-wrap items-center gap-3">
      <SourceLink base={base} documentId={data.document_id} title={data.provenance.document_title}
        url={data.provenance.source_url} page={data.page_start} uploaded={uploaded} className="text-[#285c50] underline" />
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
    {document.verification_status === 'unverified' && <p className="my-2 text-sm font-semibold text-amber-900">Unverified source</p>}
    <SourceLink base={base} documentId={document.id} title={document.title} url={document.download_url}
      uploaded={document.legal_status === 'user-uploaded'} className="text-sm underline" />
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
  const [file, setFile] = useState<File | null>(null)
  const [documentType, setDocumentType] = useState('act')
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [uploadStatus, setUploadStatus] = useState('')
  const [refresh, setRefresh] = useState(0)
  useEffect(() => {
    let active = true
    request<Document[]>(base, '/documents').then(data => { if (active) setDocuments(data) })
      .catch(() => { if (active) setError('Unable to load documents.') })
    return () => { active = false }
  }, [base, refresh])
  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file || uploading) return
    const form = event.currentTarget
    setUploadError('')
    setUploadStatus('')
    const extension = file.name.split('.').pop()?.toLowerCase()
    const mediaType = extension === 'pdf' ? 'application/pdf' :
      extension === 'html' || extension === 'htm' ? 'text/html' : null
    if (!mediaType) { setUploadError('Choose a PDF or HTML file.'); return }
    if (file.size === 0 || file.size > 5 * 1024 * 1024) {
      setUploadError('Choose a non-empty file of no more than 5 MiB.')
      return
    }
    setUploading(true)
    try {
      const params = new URLSearchParams({ filename: file.name, document_type: documentType })
      const result = await request<{ document_id: string; provisions: number }>(base, '/documents/upload?' + params, {
        method: 'POST', headers: { 'Content-Type': mediaType }, body: file,
        signal: AbortSignal.timeout(180000),
      })
      setUploadStatus(`Uploaded ${file.name}: ${result.provisions} provision(s) indexed as an unverified source.`)
      setFile(null)
      form.reset()
      setDocumentType('act')
      setResults(null)
      setRefresh(old => old + 1)
    } catch (failure) {
      setUploadError(failure instanceof Error ? failure.message : 'Unable to upload the document.')
    } finally {
      setUploading(false)
    }
  }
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
    <form onSubmit={upload} className="rounded-lg border border-stone-300 bg-white/70 p-3 space-y-3">
      <label htmlFor="library-upload" className="block font-semibold">Upload document (PDF or HTML, up to 5 MiB)</label>
      <div className="flex flex-wrap items-end gap-2">
        <input id="library-upload" type="file" accept=".pdf,.html,.htm,application/pdf,text/html"
          className={input + ' min-w-0 max-w-full'} disabled={uploading}
          onChange={e => { setFile(e.target.files?.[0] ?? null); setUploadError(''); setUploadStatus('') }} />
        <label className="text-sm">Provision type
          <select className={input + ' ml-2'} value={documentType} disabled={uploading}
            onChange={e => setDocumentType(e.target.value)}>
            <option value="act">Sections</option>
            <option value="rules">Rules</option>
          </select>
        </label>
        <button type="submit" className={button} disabled={!file || uploading}>
          {uploading ? 'Uploading and indexing…' : 'Upload document'}
        </button>
      </div>
      {uploading && <p role="status">Processing document and indexing provisions…</p>}
      {uploadStatus && <p role="status" className="text-sm text-[#285c50]">{uploadStatus}</p>}
      {uploadError && <p role="alert" className="text-sm text-rose-900">{uploadError}</p>}
    </form>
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

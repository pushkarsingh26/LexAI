import { useEffect, useState, type FormEvent } from 'react'
import { PrintableNote, type Note } from './PrintableNote'
import { Research, type Result } from './Research'
import { Library, ProvisionReader } from './Library'
import { button, input, request, type Thread, type Provision, type FullProvision } from './api'

type Detail = Thread & { history: Result[]; pins: Provision[] }

export function Workspace({ base }: { base: string }) {
  const [threads, setThreads] = useState<Thread[] | null>(null)
  const [selected, setSelected] = useState<number | null>(null)
  const [detail, setDetail] = useState<Detail | null>(null)
  const [name, setName] = useState('')
  const [page, setPage] = useState<'research' | 'library'>('research')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [opened, setOpened] = useState('')
  useEffect(() => {
    let active = true
    request<Thread[]>(base, '/threads').then(data => {
      if (!active) return
      setThreads(data)
      const restored = Number(localStorage.getItem('lexai-thread'))
      setSelected(data.find(thread => thread.id === restored)?.id ?? data[0]?.id ?? null)
    }).catch(() => { if (active) setError('Unable to load research threads.') })
    return () => { active = false }
  }, [base])
  useEffect(() => {
    if (selected === null) return
    let active = true
    request<Detail>(base, '/threads/' + selected).then(data => {
      if (active) { setDetail(data); setName(data.title) }
    }).catch(() => { if (active) setError('Unable to open research thread.') })
    return () => { active = false }
  }, [base, selected])
  function select(id: number) {
    if (id === selected) return
    setDetail(null)
    setError('')
    setOpened('')
    setSelected(id)
    localStorage.setItem('lexai-thread', String(id))
  }
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const title = String(new FormData(form).get('title') || '').trim()
    if (!title) return
    setBusy(true); setError('')
    try {
      const thread = await request<Thread>(base, '/threads', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title })
      })
      setThreads(old => [thread, ...(old || [])])
      select(thread.id)
      form.reset()
    } catch { setError('Unable to create thread.') }
    finally { setBusy(false) }
  }
  async function rename(event: FormEvent) {
    event.preventDefault()
    if (!detail || !name.trim()) return
    const id = detail.id
    setBusy(true); setError('')
    try {
      const thread = await request<Thread>(base, '/threads/' + id, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: name })
      })
      setThreads(old => old?.map(item => item.id === id ? thread : item) || [])
      setDetail(old => old?.id === id ? { ...old, title: thread.title } : old)
    } catch { setError('Unable to rename thread.') }
    finally { setBusy(false) }
  }
  async function togglePin(id: string) {
    if (!detail) return
    const threadId = detail.id
    await request(base, '/threads/' + threadId + '/pins/' + encodeURIComponent(id), {
      method: detail.pins.some(pin => pin.id === id) ? 'DELETE' : 'PUT'
    })
    const data = await request<Detail>(base, '/threads/' + threadId)
    setDetail(old => old?.id === threadId ? { ...old, pins: data.pins } : old)
  }
  const [note, setNote] = useState<Note | null>(null)
  async function exportNote() {
    if (!current) return
    setBusy(true)
    setError('')
    try {
      const saved = await request<Detail>(base, '/threads/' + current.id)
      const pins = await Promise.all(saved.pins.map(pin =>
        request<FullProvision>(base, '/sections/' + encodeURIComponent(pin.id))))
      setNote({ ...saved, pins, generated: new Date().toLocaleString() })
    } catch { setError('Unable to prepare complete research note.') }
    finally { setBusy(false) }
  }
  const current = detail?.id === selected ? detail : null
  return <div className="space-y-6">
    {note && <PrintableNote note={note} />}
    <nav aria-label="Workspace" className="flex flex-wrap gap-2">
      <button className={button} aria-pressed={page === 'research'} onClick={() => setPage('research')}>Research threads</button>
      <button className={button} aria-pressed={page === 'library'} onClick={() => setPage('library')}>Legal library</button>
    </nav>
    {error && <p role="alert" className="text-rose-900">{error}</p>}
    <section aria-label="Research threads" className="rounded-xl border border-stone-300 bg-white/70 p-4 space-y-3">
      <label className="block font-semibold" htmlFor="thread">Active matter</label>
      <select className={input + ' max-w-full'} id="thread" value={selected ?? ''} disabled={!threads || busy}
        onChange={event => select(Number(event.target.value))}>
        <option value="" disabled>{threads === null ? 'Loading threads…' : 'Select a thread'}</option>
        {threads?.map(thread => <option key={thread.id} value={thread.id}>{thread.title}</option>)}
      </select>
      <form onSubmit={create} className="flex flex-wrap gap-2">
        <label htmlFor="new-thread" className="sr-only">New thread name</label>
        <input id="new-thread" name="title" className={input} placeholder="New matter name" required maxLength={100} />
        <button className={button} disabled={busy}>Create thread</button>
      </form>
      {current && <button className={button} disabled={busy} onClick={() => void exportNote()}>Print / Save as PDF</button>}
      {current && <form onSubmit={rename} className="flex flex-wrap gap-2">
        <label htmlFor="rename-thread" className="sr-only">Rename thread</label>
        <input id="rename-thread" className={input} value={name} onChange={event => setName(event.target.value)} required maxLength={100} />
        <button className={button} disabled={busy || name.trim() === current.title}>Rename thread</button>
      </form>}
    </section>
    {page === 'library' ? <Library base={base} pins={current?.pins || []} onPin={current ? togglePin : undefined} /> :
      current ? <>
        <section aria-label="Pinned provisions" className="rounded-xl border border-stone-300 bg-white/70 p-4">
          <h2 className="font-semibold">Pinned provisions ({current.pins.length})</h2>
          {current.pins.length === 0 && <p className="mt-2 text-sm text-stone-600">No pinned provisions. Open a citation or visit the library to pin one.</p>}
          {current.pins.map(pin => <div key={pin.id} className="mt-2 flex flex-wrap items-center gap-3 text-sm">
            <button className="text-[#285c50] underline" onClick={() => setOpened(pin.id)}>{pin.document_id} · {pin.provision_type} {pin.provision_number} · {pin.heading}</button>
            <button className={button} onClick={() => void togglePin(pin.id).catch(() => setError('Unable to unpin provision.'))}>Unpin</button>
          </div>)}
          {opened && <div className="mt-3"><button className="mb-2 underline text-sm" onClick={() => setOpened('')}>Close provision</button>
            <ProvisionReader key={opened} base={base} id={opened} pinned={current.pins.some(pin => pin.id === opened)} onPin={togglePin} /></div>}
        </section>
        <Research key={current.id} apiBaseUrl={base} threadId={current.id} history={current.history}
          pins={current.pins.map(pin => pin.id)} onPin={togglePin}
          onSaved={result => setDetail(old => old?.id === result.thread_id ? { ...old, history: [...old.history, result] } : old)} />
      </> : <p role="status">{selected ? 'Loading research thread…' : 'Create a research thread to begin.'}</p>}
  </div>
}

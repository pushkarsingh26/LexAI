import { useState, type FormEvent } from 'react'

import { SourceLink } from './SourceLink'
import { authHeaders } from "./api"

type ProvisionReference = {
  provision_id: string
  document_title: string
  document_version: string
  provision_type: string
  provision_number: string
  heading: string
  page_start: number | null
  page_end: number | null
  source_url: string
  legal_status?: string
}

type Citation = ProvisionReference & { excerpt: string }
export type Result = {
  answer_id: number
  thread_id: number
  question: string
  status: 'answered' | 'unsupported'
  answer: string
  citations: Citation[]
  suggestions: ProvisionReference[]
  latency_ms: number
}

function pages(first: number | null, last: number | null) {
  if (first === null) return ''
  return last === null || last === first ? `PDF p. ${first}` : `PDF pp. ${first}–${last}`
}

export function Research({ apiBaseUrl, threadId, history, onSaved, pins, onPin }: {
  apiBaseUrl: string; threadId: number; history: Result[]; onSaved: (result: Result) => void
  pins: string[]; onPin: (id: string) => Promise<void>
}) {
  const [question, setQuestion] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [opened, setOpened] = useState<{ source: ProvisionReference; text: string } | null>(null)
  const [opening, setOpening] = useState(false)
  const [provisionError, setProvisionError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading || opening || !question.trim()) return
    setLoading(true)
    setOpened(null)
    setProvisionError('')
    setError('')
    try {
      const response = await fetch(`${apiBaseUrl}/research`, {
        method: 'POST',
        headers: { ...authHeaders(), 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: question.trim(), thread_id: threadId }),
        signal: AbortSignal.timeout(180000),
      })
      const payload = await response.json()
      if (!response.ok) {
        setError(payload.error?.message ?? 'The research request failed.')
        return
      }
      onSaved({ ...payload, question: question.trim() })
      setQuestion('')
    } catch {
      setError('The research request could not reach the backend or timed out.')
    } finally {
      setLoading(false)
    }
  }

  async function openProvision(source: ProvisionReference) {
    setOpening(true)
    setOpened(null)
    setProvisionError('')
    try {
      const response = await fetch(`${apiBaseUrl}/sections/${encodeURIComponent(source.provision_id)}`, {
        headers: authHeaders(), signal: AbortSignal.timeout(10000),
      })
      if (!response.ok) throw new Error()
      const payload = await response.json()
      setOpened({ source, text: payload.text })
    } catch {
      setProvisionError('The provision could not be loaded. Use the source link to access the document.')
    } finally {
      setOpening(false)
    }
  }


  return (
    <section className="max-w-3xl" aria-label="Legal research">
      <form onSubmit={submit} className="rounded-xl border border-stone-300 bg-white/70 p-5 sm:p-7">
        <label htmlFor="question" className="text-sm font-semibold">Research question</label>
        <textarea
          id="question"
          className="mt-2 block min-h-24 w-full resize-y rounded-md border border-stone-400 bg-white p-3 leading-relaxed focus-visible:outline-2 focus-visible:outline-[#285c50]"
          placeholder="What is identity theft under the Information Technology Act, 2000?"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          required
          maxLength={1200}
        />
        <button
          className="mt-4 rounded-md bg-[#18352e] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#285c50] focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50"
          type="submit"
          disabled={loading || opening || !question.trim()}
        >
          {loading ? 'Researching…' : 'Ask LexAI'}
        </button>
      </form>
      <p className="mt-3 text-sm leading-relaxed text-stone-600">
        For legal research only. Verify the official text and its current commencement before relying on an answer.
      </p>
      {loading && <p role="status" className="mt-5 text-sm">Retrieving provisions and checking citations…</p>}
      {error && <p role="alert" className="mt-5 rounded-md border border-rose-300 bg-rose-50 p-4 text-rose-900">{error}</p>}
      {[...history].reverse().map(result => {
        const sources: ProvisionReference[] = result.status === 'answered' ? result.citations : result.suggestions
        return (
        <article key={result.answer_id} className="my-8 rounded-xl border border-stone-300 bg-white/80 p-5 sm:p-7" aria-label="Research result">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 pb-3">
            <h2 className="font-serif text-2xl">{result.status === 'answered' ? 'Answer' : 'Insufficient evidence'}</h2>
            <span className="text-xs text-stone-600">{(result.latency_ms / 1000).toFixed(2)} s response time</span>
          </div>
          <h3 className="mt-4 font-semibold">{result.question}</h3>
          <p className="mt-4 whitespace-pre-wrap leading-relaxed">{result.answer}</p>
          {sources.length > 0 && (
            <section className="mt-7" aria-label="Legal sources">
              <h3 className="font-semibold">{result.status === 'answered' ? 'Citations' : 'Suggested provisions for further research'}</h3>
              {result.status === 'unsupported' && <p className="mt-2 text-sm text-stone-600">These related sources may help with further research. No answer has been established.</p>}
              <ol className="mt-2 divide-y divide-stone-200">
                {sources.map((source, index) => (
                  <li key={source.provision_id} className="py-4">
                    <button
                      type="button"
                      className="text-left font-semibold text-[#285c50] underline underline-offset-4 disabled:opacity-60"
                      onClick={() => void openProvision(source)}
                      disabled={opening}
                    >
                      [{index + 1}] <span className="capitalize">{source.provision_type}</span> {source.provision_number} · {source.heading}
                    </button>
                    <p className="mt-1 text-sm text-stone-700">{source.document_title} · {pages(source.page_start, source.page_end)}</p>
                    <p className="mt-1 text-xs text-stone-600">{source.document_version}</p>
                    {'excerpt' in source && (
                      <blockquote className="mt-3 whitespace-pre-wrap border-l-2 border-[#285c50] pl-3 text-sm leading-relaxed">
                        {(source as Citation).excerpt}
                      </blockquote>
                    )}
                    {source.legal_status === 'user-uploaded' && <p className="mt-2 text-sm font-semibold text-amber-900">Unverified source</p>}
                    <SourceLink base={apiBaseUrl} documentId={source.provision_id.split(':')[0]}
                      title={source.document_title} url={source.source_url} page={source.page_start}
                      uploaded={source.legal_status === 'user-uploaded'} className="mt-3 inline-block text-sm text-[#285c50] underline" />
                  </li>
                ))}
              </ol>
            </section>
          )}
          {opening && <p role="status" className="mt-4 text-sm">Opening provision…</p>}
          {provisionError && <p role="alert" className="mt-4 text-sm text-rose-900">{provisionError}</p>}
          {opened && sources.some(source => source.provision_id === opened.source.provision_id) && (
            <section aria-label="Full provision" className="mt-5 rounded-lg border border-stone-300 bg-stone-50 p-4" tabIndex={-1}
              ref={(element) => element?.focus()}>
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-semibold">Full provision · {opened.source.provision_number}</h3>
                <button className="text-sm underline" type="button" onClick={() => setOpened(null)}>Close</button>
              </div>
              <p className="mt-1 text-sm text-stone-600">{opened.source.document_title}</p>
              <button type="button" disabled={opening} className="mt-2 text-sm underline" onClick={async () => {
                setOpening(true)
                try { await onPin(opened.source.provision_id) }
                catch { setProvisionError('Unable to update pin.') }
                finally { setOpening(false) }
              }}>{pins.includes(opened.source.provision_id) ? 'Unpin provision' : 'Pin provision'}</button>
              <p className="mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-words text-sm leading-relaxed">{opened.text}</p>
            </section>
          )}
        </article>
      )})}
    </section>
  )
}

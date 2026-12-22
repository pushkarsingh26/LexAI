import { useState } from 'react'
import { authHeaders } from './api'

export function SourceLink({ base, documentId, title, url, page, uploaded, className }: {
  base: string; documentId: string; title: string; url: string; page?: number | null
  uploaded: boolean; className?: string
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function download() {
    setBusy(true)
    setError('')
    try {
      const response = await fetch(base + '/documents/' + encodeURIComponent(documentId) + '/source', {
        headers: authHeaders(), signal: AbortSignal.timeout(30000),
      })
      if (!response.ok) throw new Error('Download failed')
      const blob = new Blob([await response.arrayBuffer()], { type: 'application/octet-stream' })
      const objectUrl = URL.createObjectURL(blob)
      const link = window.document.createElement('a')
      link.href = objectUrl
      link.download = title.replace(/ \(unverified upload\)$/, '').replace(/[\\/]/g, '_')
      window.document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 30000)
    } catch {
      setError('Unable to download the uploaded source. Check your connection and sign-in.')
    } finally {
      setBusy(false)
    }
  }
  if (uploaded) return <span>
    <button type="button" className={className} disabled={busy} onClick={() => void download()}>
      {busy ? 'Downloading…' : 'Download uploaded source'}
    </button>
    {error && <span role="alert" className="ml-2 text-sm text-rose-900">{error}</span>}
  </span>
  const link = new URL(url)
  if (page != null) link.hash = 'page=' + page
  return <a className={className} href={link.toString()} target="_blank" rel="noreferrer">
    Open official PDF {page != null && '(p. ' + page + ')'}
  </a>
}

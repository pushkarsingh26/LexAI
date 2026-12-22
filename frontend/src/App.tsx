import { useEffect, useState } from 'react'
import { AccountWorkspace } from './AccountWorkspace'

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000')
  .replace(/\/+$/, '')

const connection = {
  checking: { label: 'Checking connection', color: 'bg-amber-400' },
  connected: { label: 'Backend connected', color: 'bg-emerald-400' },
  unavailable: { label: 'Backend unavailable', color: 'bg-rose-400' },
}

export function App() {
  const [status, setStatus] = useState<keyof typeof connection>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    let active = true

    async function checkConnection() {
      try {
        const response = await fetch(`${apiBaseUrl}/health`, {
          cache: 'no-store',
          signal: controller.signal,
        })
        if (!response.ok) throw new Error('Health request failed')
        const health = await response.json()
        if (health?.status !== 'ok' || health?.database !== 'ok') {
          throw new Error('Unexpected health response')
        }
        if (active) setStatus('connected')
      } catch {
        if (active) setStatus('unavailable')
      } finally {
        window.clearTimeout(timeout)
      }
    }

    void checkConnection()
    return () => {
      active = false
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [attempt])

  return (
    <div className="mx-auto flex min-h-svh max-w-6xl flex-col px-6 sm:px-12">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-300 py-6">
        <span className="text-xl font-semibold tracking-tight">LexAI</span>
        <div className="flex items-center gap-3">
          <p role="status" className="flex items-center gap-2 text-xs font-medium">
            <span aria-hidden="true" className={`size-2.5 rounded-full ${connection[status].color}`} />
            {connection[status].label}
          </p>
          <button
            type="button"
            className="rounded-md px-2 py-1 text-xs underline hover:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50"
            disabled={status === 'checking'}
            onClick={() => {
              setStatus('checking')
              setAttempt((previous) => previous + 1)
            }}
          >
            Check again
          </button>
        </div>
      </header>
      <main className="flex flex-1 flex-col py-12 sm:py-16">
        <h1 className="max-w-3xl font-serif text-4xl leading-tight tracking-tight sm:text-6xl">
          Cited legal research
        </h1>
        <p className="mb-8 mt-2 text-lg text-[#285c50]">Indian IT and data protection law</p>
        <AccountWorkspace base={apiBaseUrl} />
      </main>
    </div>
  )
}

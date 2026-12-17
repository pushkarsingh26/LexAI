import { useEffect, useState } from 'react'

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
      <header className="border-b border-stone-300 py-7">
        <span className="text-xl font-semibold tracking-tight">LexAI</span>
      </header>

      <main className="flex flex-1 flex-col justify-center py-20 sm:py-28">
        <h1 className="max-w-4xl font-serif text-5xl leading-[1.05] tracking-tight sm:text-7xl lg:text-8xl">
          Cited legal research
          <span className="mt-2 block text-[#285c50]">for Indian IT and data protection law</span>
        </h1>

        <section aria-label="Service status" className="mt-12 flex w-full max-w-lg flex-wrap items-center justify-between gap-4 rounded-xl bg-[#18352e] px-5 py-4 text-white sm:mt-16">
          <p role="status" className="flex items-center gap-3 text-sm font-medium">
            <span aria-hidden="true" className={`size-2.5 rounded-full ${connection[status].color}`} />
            {connection[status].label}
          </p>
          <button
            type="button"
            className="rounded-md border border-white/35 px-3 py-1.5 text-sm hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50"
            disabled={status === 'checking'}
            onClick={() => {
              setStatus('checking')
              setAttempt((previous) => previous + 1)
            }}
          >
            Check again
          </button>
        </section>
      </main>
    </div>
  )
}

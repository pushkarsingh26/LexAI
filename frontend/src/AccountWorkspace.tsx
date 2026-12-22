import { useEffect, useState } from 'react'
import { request, button, input } from './api'
import { Workspace } from './Workspace'

type Row = {
  id: string; question: string; expected_outcome: string; expected_provision_ids: string[]
  actual_ids: string[]; retrieved_ids: string[]; status: string; correct: boolean; latency_ms: number
}
type Evaluation = { id: string; timestamp: string; running: boolean; metrics: Record<string, number>; rows: Row[] }
type Usage = { providers: {provider: string; model: string}[]; requests: {
  timestamp: string; provider: string; model: string; status: string; latency_ms: number; tokens: number | null
}[] }

function EvaluationView({ base }: {base: string}) {
  const [runs, setRuns] = useState<Evaluation[]>([])
  const [selected, setSelected] = useState('')
  const [error, setError] = useState('')
  const [starting, setStarting] = useState(false)
  useEffect(() => {
    let active = true
    const refresh = () => request<Evaluation[]>(base, '/evaluation').then(data => {
      if (active) setRuns(data)
    }).catch(e => { if (active) setError(String(e)) })
    void refresh()
    const timer = window.setInterval(refresh, 3000)
    return () => { active = false; window.clearInterval(timer) }
  }, [base])
  const run = runs.find(r => r.id === selected) ?? runs[0]
  return <section className="space-y-4" aria-label="Evaluation">
    <h2 className="text-2xl font-semibold">Evaluation</h2>
    <button className={button} disabled={starting || runs.some(r => r.running)} onClick={async () => {
      setStarting(true); setError('')
      try { await request(base, '/evaluation', {method: 'POST'}); setSelected('') }
      catch (e) { setError(String(e)) } finally { setStarting(false) }
    }}>Run 40 questions</button>
    {error && <p role="alert">{error}</p>}
    {run && <>
      <label className="block">Saved run <select className={input} value={run.id} onChange={e => setSelected(e.target.value)}>
        {runs.map(r => <option key={r.id} value={r.id}>{r.timestamp}</option>)}
      </select></label>
      <p role="status">{run.metrics.completed} / 40 completed {run.running ? ' — running' : ''}</p>
      <progress value={run.metrics.completed} max={40}/>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {Object.entries(run.metrics).map(([key, value]) => <div key={key} className="rounded border border-stone-300 p-3">
          <dt>{key.replaceAll('_', ' ')}</dt><dd className="font-semibold">{key.endsWith('accuracy') || key.endsWith('rate') ? (value * 100).toFixed(1) + '%' : value}</dd>
        </div>)}
      </dl>
      <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr>
        {['Question', 'Expected citations', 'Actual citations', 'Retrieved', 'Result', 'Latency'].map(k => <th key={k} scope="col" className="p-2 text-left">{k}</th>)}
      </tr></thead><tbody>{run.rows.map(r => <tr key={r.id} className="border-t border-stone-300 align-top">
        <td className="p-2">{r.id} {r.question}</td><td className="p-2">{r.expected_provision_ids.join(', ') || r.expected_outcome}</td>
        <td className="p-2">{r.actual_ids.join(', ') || '—'}</td><td className="p-2">{r.retrieved_ids.join(', ')}</td>
        <td className="p-2">{r.correct ? 'Correct' : 'Incorrect'} · {r.status}</td><td className="p-2">{r.latency_ms} ms</td>
      </tr>)}</tbody></table></div>
    </>}
  </section>
}

function UsageView({base}: {base: string}) {
  const [usage, setUsage] = useState<Usage>()
  const [error, setError] = useState('')
  useEffect(() => { void request<Usage>(base, '/usage').then(setUsage).catch(e => setError(String(e))) }, [base])
  return <section className="space-y-4"><h2 className="text-2xl font-semibold">Usage and status</h2>
    {error && <p role="alert">{error}</p>}
    {usage && <><p>Configured providers: {usage.providers.map(p => p.provider + ' / ' + p.model).join(', ') || 'None'}</p>
      <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr>
        {['Timestamp', 'Provider', 'Model', 'Status', 'Latency', 'Tokens'].map(k => <th className="p-2 text-left" key={k}>{k}</th>)}
      </tr></thead><tbody>{usage.requests.map((r, i) => <tr key={i} className="border-t border-stone-300">{[r.timestamp,r.provider,r.model,r.status,r.latency_ms+' ms',r.tokens??'Unavailable'].map((v,j)=><td key={j} className="p-2">{v}</td>)}</tr>)}</tbody></table></div>
    </>}
  </section>
}

export function AccountWorkspace({base}: {base: string}) {
  const [account,setAccount] = useState('')
  const [username,setUsername] = useState('')
  const [password,setPassword] = useState('')
  const [error,setError] = useState('')
  const [view,setView] = useState('Research')
  useEffect(() => { if (sessionStorage.getItem('lexai-token')) void request<{username:string}>(base,'/auth/me').then(r=>setAccount(r.username)).catch(()=>sessionStorage.removeItem('lexai-token')) },[base])
  if (!account) return <form className="max-w-sm space-y-4" onSubmit={async e=>{
    e.preventDefault();setError('')
    try {
      const result=await request<{token:string;username:string}>(base,'/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username,password})})
      sessionStorage.setItem('lexai-token',result.token);setAccount(result.username);setPassword('')
    } catch(e){setError(String(e))}
  }}><h2 className="text-2xl font-semibold">Sign in</h2>
    <label className="block">Username<input className={input+' block w-full'} autoComplete="username" value={username} onChange={e=>setUsername(e.target.value)} required/></label>
    <label className="block">Password<input className={input+' block w-full'} type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} required/></label>
    <button className={button}>Sign in</button>{error && <p role="alert">{error}</p>}
  </form>
  return <><nav className="mb-6 flex flex-wrap gap-2" aria-label="Workspace navigation">
    {['Research','Evaluation','Usage'].map(v=><button key={v} className={button} aria-pressed={view===v} onClick={()=>setView(v)}>{v}</button>)}
    <button className={button} onClick={async()=>{try{await request(base,'/auth/logout',{method:'POST'})}finally{sessionStorage.removeItem('lexai-token');setAccount('')}}}>Sign out</button>
  </nav>{view==='Research'?<Workspace base={base}/>:view==='Evaluation'?<EvaluationView base={base}/>:<UsageView base={base}/>}</>
}

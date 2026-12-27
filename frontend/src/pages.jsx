import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import api, { message, useData } from './api.js'

export const Status = ({ loading, error }) => loading ? <p>Loading…</p> : error ? <p className="text-red-600">{error}</p> : null

export function Table({ rows, columns, action }) {
  if (!rows.length) return <p>No records yet.</p>
  return (
    <div className="card overflow-x-auto"><table className="w-full">
      <thead><tr>{columns.map(c => <th key={c}>{c}</th>)}{action && <th />}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={r.id ?? i}>{columns.map(c => <td key={c}>{String(r[c] ?? '-')}</td>)}{action && <td>{action(r)}</td>}</tr>)}</tbody>
    </table></div>
  )
}

export function Login() {
  const [isNew, setNew] = useState(false)
  const [error, setError] = useState('')
  const go = useNavigate()
  async function submit(e) {
    e.preventDefault()
    const f = Object.fromEntries(new FormData(e.target))
    try {
      if (isNew) await api.post('/auth/register', f)
      const r = await api.post('/auth/login', new URLSearchParams({ username: f.email, password: f.password }))
      sessionStorage.setItem('token', r.data.access_token)
      go('/')
    } catch (err) { setError(message(err)) }
  }
  return (
    <form onSubmit={submit} className="card mx-auto mt-16 max-w-sm space-y-3">
      <h1 className="text-2xl font-bold">EduPredict</h1>
      {isNew && <input name="name" placeholder="Name" required />}
      <input name="email" type="email" placeholder="Email" required />
      <input name="password" type="password" placeholder="Password" minLength={8} required />
      <p className="text-red-600">{error}</p>
      <button>{isNew ? 'Register' : 'Log in'}</button>
      <p className="cursor-pointer text-indigo-600" onClick={() => setNew(!isNew)}>{isNew ? 'I have an account' : 'Create an account'}</p>
    </form>
  )
}

function Chart({ title, data, x, y }) {
  return (
    <div className="card"><h2 className="font-semibold">{title}</h2>
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={data}><XAxis dataKey={x} /><YAxis /><Tooltip /><Bar dataKey={y} fill="#4f46e5" /></BarChart>
      </ResponsiveContainer>
    </div>
  )
}

function Watchlist() {
  const w = useData('/watchlist')
  return <div className="space-y-2"><h2 className="text-xl font-bold">Students needing support</h2><Status {...w} />
    {w.data && <Table rows={w.data} columns={['student_reference', 'subject', 'risk_score']}
      action={r => <Link className="text-indigo-600" to={`/students/${r.id}`}>Open</Link>} />}</div>
}

export function Dashboard() {
  const [subject, setSubject] = useState('maths')
  const s = useData(`/analytics?subject=${subject}`)
  return (<>
    <select value={subject} onChange={e => setSubject(e.target.value)}><option value="maths">Maths</option><option value="portuguese">Portuguese</option></select>
    <Watchlist />
    <Status {...s} />
    {s.data && <>
      <p className="text-sm">UCI dataset records, not your saved students.</p>
      <div className="grid gap-4 sm:grid-cols-4">
        {[['Records', s.data.records], ['At risk', s.data.at_risk], ['At risk %', s.data.at_risk_percent], ['Average grade', s.data.average_G3]].map(([k, v]) => <div key={k} className="card">{k}<p className="text-2xl font-bold">{v}</p></div>)}
      </div>
      <Chart title="Final grades" data={s.data.grades} x="grade" y="count" />
      <Chart title="Average grade by study time" data={s.data.studytime} x="studytime" y="average" />
    </>}
  </>)
}

export function History() {
  const s = useData('/predictions')
  return <><Status {...s} />{s.data && <Table rows={s.data} columns={['student_id', 'predicted_class', 'risk_probability', 'model_name', 'prediction_date']} />}</>
}

export function Models() {
  const s = useData('/model-metrics')
  return <><Status {...s} />{s.data && <Table rows={s.data} columns={['subject', 'scenario', 'model', 'accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'selected']} />}</>
}

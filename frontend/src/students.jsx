import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import api, { message, useData } from './api.js'
import { Status, Table } from './pages.jsx'

const choices = { subject: ['maths', 'portuguese'], school: ['GP', 'MS'], schoolsup: ['no', 'yes'], famsup: ['yes', 'no'], internet: ['yes', 'no'], higher: ['yes', 'no'] }
const numbers = { age: [15, 22, 'Age'], studytime: [1, 4, 'Study time (1-4)'], failures: [0, 4, 'Past failures'], absences: [0, 93, 'Absences'], Medu: [0, 4, "Mother's education (0-4)"], Fedu: [0, 4, "Father's education (0-4)"], G1: [0, 20, 'G1 (optional)'], G2: [0, 20, 'G2 (optional)'] }
const labels = { subject: 'Subject', school: 'School', schoolsup: 'School support', famsup: 'Family support', internet: 'Internet at home', higher: 'Wants higher education' }

function StudentForm({ initial = {}, button, onSave }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault()
    const body = Object.fromEntries(new FormData(e.target))
    for (const k in numbers) body[k] = body[k] === '' ? null : Number(body[k])
    setBusy(true); setError('')
    try { await onSave(body) } catch (err) { setError(message(err)) }
    setBusy(false)
  }
  return (
    <form onSubmit={submit} className="card grid gap-3 sm:grid-cols-2">
      <label>Student reference<input name="student_reference" defaultValue={initial.student_reference} required /></label>
      {Object.entries(choices).map(([k, list]) => <label key={k}>{labels[k]}<select name={k} defaultValue={initial[k]}>{list.map(v => <option key={v}>{v}</option>)}</select></label>)}
      {Object.entries(numbers).map(([k, [min, max, name]]) => <label key={k}>{name}<input name={k} type="number" min={min} max={max} defaultValue={initial[k] ?? ''} required={!k.startsWith('G')} /></label>)}
      <p className="text-red-600 sm:col-span-2">{error}</p>
      <button disabled={busy}>{busy ? 'Saving…' : button}</button>
    </form>
  )
}

export function AddStudent() {
  const go = useNavigate()
  return <><h1 className="text-2xl font-bold">Add student</h1>
    <StudentForm button="Add student" onSave={async b => go(`/students/${(await api.post('/students', b)).data.id}`)} /></>
}

export function Predict() {
  const go = useNavigate()
  return <><h1 className="text-2xl font-bold">New prediction</h1>
    <StudentForm button="Save and predict" onSave={async b => {
      const { data } = await api.post('/students', b)
      try { await api.post(`/students/${data.id}/predict`) } finally { go(`/students/${data.id}`) }
    }} /></>
}

export function EditStudent() {
  const { id } = useParams()
  const go = useNavigate()
  const s = useData(`/students/${id}`)
  return <><h1 className="text-2xl font-bold">Edit student</h1><Status {...s} />
    {s.data && <StudentForm initial={s.data} button="Save changes" onSave={async b => { await api.put(`/students/${id}`, b); go(`/students/${id}`) }} />}</>
}

export function StudentDetail() {
  const { id } = useParams()
  const s = useData(`/students/${id}`)
  const history = useData(`/students/${id}/predictions`)
  const [result, setResult] = useState()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function predict() {
    setBusy(true); setError('')
    try { setResult((await api.post(`/students/${id}/predict`)).data); history.reload() } catch (e) { setError(message(e)) }
    setBusy(false)
  }
  if (!s.data) return <Status {...s} />
  return (<>
    <h1 className="text-2xl font-bold">Student report: {s.data.student_reference}</h1>
    <div className="flex flex-wrap items-center gap-3 print:hidden">
      <button onClick={predict} disabled={busy}>Run prediction</button>
      <Link className="text-indigo-600" to={`/students/${id}/edit`}>Edit</Link>
      <button onClick={() => window.print()}>Print / Save as PDF</button>
    </div>
    <p className="text-red-600">{error}</p>
    {result && <div className="card">
      <h2 className="text-xl font-bold">{result.predicted_class} (risk score {result.risk_score})</h2>
      <p>{result.note}</p>
      <ul className="list-disc pl-5">{result.suggested_actions.map(a => <li key={a}>{a}</li>)}</ul>
    </div>}
    <div className="card grid grid-cols-2 gap-2 sm:grid-cols-3">
      {[...Object.keys(choices), ...Object.keys(numbers)].map(k => <p key={k}><span className="text-slate-500">{labels[k] || numbers[k][2].replace(' (optional)', '')}: </span>{s.data[k] ?? '-'}</p>)}
    </div>
    <h2 className="font-semibold">Prediction history (from the details at the time)</h2>
    {history.data && <Table rows={history.data} columns={['prediction_date', 'predicted_class', 'risk_probability', 'model_name']} />}
  </>)
}

function download(rows) {
  const cols = ['student_reference', ...Object.keys(choices), ...Object.keys(numbers)]
  const cell = v => {
    let t = String(v ?? '')
    if (/^[=+\-@]/.test(t)) t = `'${t}`  // stop spreadsheet formula injection
    return `"${t.replaceAll('"', '""')}"`
  }
  const csv = [cols, ...rows.map(r => cols.map(c => r[c]))].map(r => r.map(cell).join(',')).join('\r\n')
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
  a.download = 'students.csv'
  a.click()
  URL.revokeObjectURL(a.href)
}

export function Students() {
  const [search, setSearch] = useState('')
  const [subject, setSubject] = useState('')
  const [page, setPage] = useState(0)
  const [error, setError] = useState('')
  const s = useData(`/students?search=${encodeURIComponent(search)}&skip=${page * 10}&limit=10${subject && `&subject=${subject}`}`)
  const me = useData('/auth/me')
  async function remove(r) {
    if (!confirm(`Delete ${r.student_reference}?`)) return
    try { await api.delete(`/students/${r.id}`); s.reload() } catch (e) { setError(message(e)) }
  }
  async function exportAll() {
    try {
      const all = []
      let batch
      do {
        batch = (await api.get(`/students?skip=${all.length}&limit=100`)).data
        all.push(...batch)
      } while (batch.length === 100)
      download(all)
    } catch (e) { setError(message(e)) }
  }
  return (<>
    <div className="flex flex-wrap gap-2">
      <Link to="/students/new" className="rounded bg-indigo-600 px-4 py-2 text-white">+ Add student</Link>
      <button onClick={exportAll}>Export all as CSV</button>
    </div>
    <div className="grid gap-2 sm:grid-cols-2">
      <input placeholder="Search by reference" value={search} onChange={e => { setSearch(e.target.value); setPage(0) }} />
      <select value={subject} onChange={e => { setSubject(e.target.value); setPage(0) }}><option value="">All subjects</option><option value="maths">Maths</option><option value="portuguese">Portuguese</option></select>
    </div>
    <p className="text-red-600">{error}</p>
    <Status {...s} />
    {s.data && <Table rows={s.data} columns={['student_reference', 'subject', 'school', 'age', 'absences']}
      action={r => <span className="flex gap-3"><Link className="text-indigo-600" to={`/students/${r.id}`}>View</Link>
        {me.data?.role === 'admin' && <button onClick={() => remove(r)}>Delete</button>}</span>} />}
    <div className="flex items-center gap-3">
      <button disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</button>
      <span>Page {page + 1}</span>
      <button disabled={(s.data?.length ?? 0) < 10} onClick={() => setPage(page + 1)}>Next</button>
    </div>
  </>)
}

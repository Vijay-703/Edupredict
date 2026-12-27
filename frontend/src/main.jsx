import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from 'react-router-dom'
import './index.css'
import { Dashboard, History, Login, Models } from './pages.jsx'
import { AddStudent, EditStudent, Predict, StudentDetail, Students } from './students.jsx'

const links = [['/', 'Dashboard'], ['/predict', 'Predict'], ['/students', 'Students'], ['/history', 'History'], ['/models', 'Models']]

function Layout() {
  const go = useNavigate()
  if (!sessionStorage.getItem('token')) return <Navigate to="/login" replace />
  return (
    <div className="min-h-screen md:flex">
      <nav className="flex flex-wrap gap-2 bg-slate-900 p-4 text-white print:hidden md:w-48 md:flex-col">
        <b className="text-lg">EduPredict</b>
        {links.map(([to, name]) => <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `rounded p-2 ${isActive ? 'bg-indigo-600' : ''}`}>{name}</NavLink>)}
        <button onClick={() => { sessionStorage.removeItem('token'); go('/login') }}>Log out</button>
      </nav>
      <main className="min-w-0 flex-1 space-y-4 p-4"><Outlet /></main>
    </div>
  )
}

createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="predict" element={<Predict />} />
        <Route path="students" element={<Students />} />
        <Route path="students/new" element={<AddStudent />} />
        <Route path="students/:id" element={<StudentDetail />} />
        <Route path="students/:id/edit" element={<EditStudent />} />
        <Route path="history" element={<History />} />
        <Route path="models" element={<Models />} />
      </Route>
    </Routes>
  </BrowserRouter>,
)

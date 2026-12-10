import React, { useEffect, useState } from 'react'
import { api, me, getToken, setToken } from './api.js'
import Login from './pages/Login.jsx'
import AdminUsers from './pages/AdminUsers.jsx'
import AdminDrugs from './pages/AdminDrugs.jsx'
import StaffPatients from './pages/StaffPatients.jsx'
import NewPrescription from './pages/NewPrescription.jsx'
import RxList from './pages/RxList.jsx'
import PatientHome from './pages/PatientHome.jsx'
import ScanDrug from './pages/ScanDrug.jsx'
import PatientRecords from './pages/PatientRecords.jsx'

const MENUS = {
  admin: [
    ['users', '👥 کاربران سامانه'],
    ['patients', '🗂 بیماران'],
    ['drugs', '💊 بانک دارو'],
    ['myrx', '📄 همه نسخه‌ها'],
  ],
  doctor: [
    ['newrx', '📝 نسخه جدید (OCR)'],
    ['myrx', '📄 نسخه‌های من'],
    ['patients', '🗂 بیماران'],
    ['drugs', '💊 بانک دارو'],
  ],
  pharmacy: [
    ['queue', '📥 صف نسخه‌ها'],
    ['patients', '🗂 بیماران (مشتریان)'],
    ['drugs', '💊 بانک دارو'],
  ],
  patient: [
    ['home', '🏠 داشبورد من'],
    ['myrx', '📄 نسخه‌های من'],
    ['scan', '📷 اسکن دارو'],
    ['records', '🗂 سوابق و آزمایش'],
  ],
}

const TITLES = {
  users: AdminUsers, drugs: AdminDrugs, patients: StaffPatients,
  newrx: NewPrescription, myrx: () => <RxList user={window.__SAMANE_USER} mode="doctor" />,
  queue: () => <RxList user={window.__SAMANE_USER} mode="pharmacy" />,
  home: PatientHome, scan: ScanDrug, records: PatientRecords,
}

function useHashRoute() {
  const [route, setRoute] = useState(() => (window.location.hash || '#/').slice(2))
  useEffect(() => {
    const fn = () => setRoute((window.location.hash || '#/').slice(2))
    window.addEventListener('hashchange', fn)
    return () => window.removeEventListener('hashchange', fn)
  }, [])
  return route
}

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const route = useHashRoute()

  useEffect(() => {
    if (getToken()) {
      me().then(u => setUser(u)).catch(() => setToken('')).finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  if (loading) return <div style={{ padding: 40 }}>در حال بارگذاری…</div>
  if (!user) return <Login onLogin={setUser} />

  window.__SAMANE_USER = user
  const menus = MENUS[user.role] || []
  const current = menus.some(m => m[0] === route) ? route : (menus[0] ? menus[0][0] : '')
  window.location.hash = '#/' + current
  const Page = TITLES[current] || PatientHome

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">💊 LabelVoice<small>سامانه مدیریت دارو و نسخه</small></div>
        <nav>
          {menus.map(([key, label]) => (
            <button key={key} className={current === key ? 'active' : ''} onClick={() => { window.location.hash = '#/' + key }}>
              {label}
            </button>
          ))}
        </nav>
        <div className="who">
          <b>{user.full_name}</b>
          {user.role_fa} — {user.username}
          <button className="btn sm gray" style={{ marginTop: 8, width: '100%' }}
            onClick={() => { setToken(''); setUser(null) }}>خروج</button>
        </div>
      </aside>
      <main className="main">
        <Page user={user} />
        <div className="muted" style={{ marginTop: 30, textAlign: 'center' }}>
          LabelVoice v4.0.0 — این سامانه ابزار مدیریت و اطلاع‌رسانی است و جایگزین تشخیص یا تجویز پزشک نیست.
        </div>
      </main>
    </div>
  )
}

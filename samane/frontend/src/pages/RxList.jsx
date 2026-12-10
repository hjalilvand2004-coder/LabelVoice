import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Err, StatusBadge, Modal } from '../components.jsx'
import { faDate, faDateTime, faNum } from '../jalali.js'

const TABS = [
  ['', 'همه'], ['issued', 'صادرشده'], ['received', 'دریافت داروخانه'],
  ['prepared', 'آماده تحویل'], ['delivered', 'در حال درمان'], ['finished', 'پایان‌یافته'],
]

export default function RxList({ user, mode }) {
  const [list, setList] = useState([])
  const [status, setStatus] = useState('')
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')
  const [openRx, setOpenRx] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      setList(await api(`/api/prescriptions?status=${status}&query=${encodeURIComponent(q)}`))
    } catch (e) { setErr(e.message) }
  }
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [status, q])

  async function setStatusOf(rxId, next) {
    setErr(''); setBusy(true)
    try {
      await api(`/api/prescriptions/${rxId}/status`, { method: 'POST', body: { status: next } })
      setOpenRx(null)
      load()
    } catch (e) { setErr(e.message) } finally { setBusy(false) }
  }

  const canAct = mode === 'pharmacy' && ['admin', 'pharmacy'].includes(user.role)
  const title = mode === 'pharmacy' ? 'صف نسخه‌های داروخانه' : 'نسخه‌های من'

  return (
    <div>
      <h2>{title}</h2>
      <div className="tabs">
        {TABS.map(([k, l]) => (
          <button key={k || 'all'} className={status === k ? 'active' : ''} onClick={() => setStatus(k)}>{l}</button>
        ))}
      </div>
      <input placeholder="جستجو کد نسخه یا نام بیمار…" value={q} onChange={e => setQ(e.target.value)} />
      <Err msg={err} />
      <div className="tbl-wrap" style={{ marginTop: 12 }}>
        <table className="tbl">
          <thead><tr><th>کد</th><th>بیمار</th><th>وضعیت</th><th>تاریخ</th><th>اقلام</th><th>داروخانه</th><th></th></tr></thead>
          <tbody>
            {list.map(rx => (
              <tr key={rx.id}>
                <td><b>{rx.code}</b></td>
                <td>{rx.patient.full_name} <span className="muted">({rx.patient.code})</span></td>
                <td><StatusBadge status={rx.status} /></td>
                <td>{faDate(rx.issue_date)}</td>
                <td>{rx.items_count} قلم</td>
                <td>{rx.pharmacy || '—'}</td>
                <td><button className="btn sm" onClick={async () => setOpenRx(await api(`/api/prescriptions/${rx.id}`))}>جزئیات</button></td>
              </tr>
            ))}
            {!list.length && <tr><td colSpan={7}>نسخه‌ای در این وضعیت نیست</td></tr>}
          </tbody>
        </table>
      </div>

      {openRx && (
        <Modal title={`نسخه ${openRx.code}`} onClose={() => setOpenRx(null)} wide>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <StatusBadge status={openRx.status} />
            <span className="muted">بیمار: {openRx.patient.full_name} | پزشک: {openRx.doctor} | {faDate(openRx.issue_date)}</span>
          </div>
          {openRx.notes && <p className="muted">یادداشت: {openRx.notes}</p>}
          <table className="tbl" style={{ marginTop: 10 }}>
            <thead><tr><th>دارو</th><th>مصرف</th><th>دفعات</th><th>مدت</th><th>پیشرفت</th></tr></thead>
            <tbody>
              {openRx.items.map(i => (
                <tr key={i.id}>
                  <td><b>{i.drug_name}</b> {i.strength}</td>
                  <td>{i.dose_text}{i.instructions ? ` — ${i.instructions}` : ''}</td>
                  <td>{faNum(i.frequency)} بار/روز {i.times_text ? `(${i.times_text})` : ''}</td>
                  <td>{faNum(i.duration_days)} روز</td>
                  <td>
                    {i.progress
                      ? `${faNum(i.progress.taken)} مصرف / ${faNum(i.progress.missed)} فراموش / ${faNum(i.progress.pending)} باقی`
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <h4 style={{ marginTop: 14 }}>تاریخچه</h4>
          {openRx.events.map((e, k) => (
            <div key={k} className="muted">• {faDateTime(e.at)} — {e.by}: {e.note || e.event}</div>
          ))}
          {canAct && openRx.status === 'issued' && (
            <button className="btn" disabled={busy} onClick={() => setStatusOf(openRx.id, 'received')}>دریافت در داروخانه</button>
          )}
          {canAct && openRx.status === 'received' && (
            <button className="btn" disabled={busy} onClick={() => setStatusOf(openRx.id, 'prepared')}>آماده‌سازی اقلام</button>
          )}
          {canAct && openRx.status === 'prepared' && (
            <button className="btn green" disabled={busy} onClick={() => setStatusOf(openRx.id, 'delivered')}>
              تحویل به بیمار → ساخت برنامه مصرف
            </button>
          )}
          {['admin', 'doctor'].includes(user.role) && openRx.status === 'delivered' && (
            <button className="btn gray" disabled={busy} onClick={() => setStatusOf(openRx.id, 'finished')}>پایان دوره درمان</button>
          )}
        </Modal>
      )}
    </div>
  )
}

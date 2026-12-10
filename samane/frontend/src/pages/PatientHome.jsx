import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Err } from '../components.jsx'
import { faDate, faNum } from '../jalali.js'

const STATUS_FA = { pending: 'در انتظار مصرف', taken: 'مصرف شد', missed: 'فراموش‌شده', skipped: 'رد شده' }

export default function PatientHome({ user }) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  const [busyId, setBusyId] = useState(null)

  const load = async () => { try { setData(await api('/api/doses/today')) } catch (e) { setErr(e.message) } }
  useEffect(() => { load() }, [])

  async function act(dose, action) {
    setBusyId(dose.id); setErr('')
    try {
      await api(`/api/doses/${dose.id}/${action}`, { method: 'POST', body: {} })
      load()
    } catch (e) { setErr(e.message) } finally { setBusyId(null) }
  }

  if (err && !data) return <div><h2>داشبورد من</h2><Err msg={err} /></div>
  if (!data) return <h2>داشبورد من</h2>

  const ad = data.adherence
  const takenToday = data.doses.filter(d => d.status === 'taken').length

  return (
    <div>
      <h2>داشبورد من — {faDate(data.date)}</h2>
      {data.next && (
        <div className="reminder">
          <div>
            <div className="big">⏰ دوز بعدی: {faNum(data.next.time)}</div>
            <div>{data.next.drug_name} — {data.next.dose_text}</div>
          </div>
          <div style={{ textAlign: 'left' }}>
            <div>دوزهای امروز: {faNum(takenToday)}/{faNum(data.doses.length)}</div>
            <div className="muted" style={{ color: '#bbdefb' }}>فراموش‌شده در ۷ روز اخیر: {faNum(data.missed_recent)}</div>
          </div>
        </div>
      )}
      {!data.next && data.doses.length === 0 && (
        <div className="card"><p>امروز دوزی برنامه‌ریزی نشده است. نسخه‌های فعال شما پس از تحویل داروخانه اینجا نمایش داده می‌شوند.</p></div>
      )}

      <div className="card">
        <h3>دوزهای امروز</h3>
        <Err msg={err} />
        {data.doses.map(d => (
          <div key={d.id} className={`dose-card ${d.status}`}>
            <div className="dose-time">{faNum(d.time)}</div>
            <div style={{ flex: 1 }}>
              <b>{d.drug_name} {d.strength}</b> — {d.dose_text}
              {d.instructions && <div className="muted">{d.instructions}</div>}
            </div>
            <span className={`badge ${d.status === 'taken' ? 'green' : d.status === 'pending' ? 'blue' : d.status === 'missed' ? 'red' : 'gray'}`}>
              {STATUS_FA[d.status]}
            </span>
            {(d.status === 'pending' || d.status === 'missed') && (
              <div>
                <button className="btn sm green" disabled={busyId === d.id} onClick={() => act(d, 'take')}>مصرف کردم ✓</button>{' '}
                <button className="btn sm gray" disabled={busyId === d.id} onClick={() => act(d, 'skip')}>رد کردن</button>
              </div>
            )}
          </div>
        ))}
        {!data.doses.length && <p className="muted">امروز دوزی ثبت نشده است.</p>}
      </div>

      <div className="card">
        <h3>روند درمان</h3>
        <div className="grid3">
          <div className="stat-box"><div className="stat-num">{faNum(ad.taken)}</div><div className="lbl">مصرف‌شده از شروع درمان</div></div>
          <div className="stat-box"><div className="stat-num" style={{ color: ad.missed ? 'var(--red)' : 'var(--green)' }}>{faNum(ad.missed)}</div><div className="lbl">فراموش‌شده</div></div>
          <div className="stat-box"><div className="stat-num">{ad.adherence_percent === null ? '—' : faNum(ad.adherence_percent) + '٪'}</div><div className="lbl">پایبندی به درمان</div></div>
        </div>
        <div className="disclaimer" style={{ marginTop: 12 }}>{data.missed_guide}</div>
      </div>
    </div>
  )
}

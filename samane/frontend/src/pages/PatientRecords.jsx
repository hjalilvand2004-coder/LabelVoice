import React, { useEffect, useState } from 'react'
import { api, getToken } from '../api.js'
import { Err, StatusBadge } from '../components.jsx'
import { faDate, faNum } from '../jalali.js'

const KIND_FA = { illness: 'بیماری', chronic: 'بیماری زمینه‌ای', surgery: 'جراحی', allergy: 'حساسیت', vaccine: 'واکسیناسون', note: 'یادداشت' }

export default function PatientRecords({ user }) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    if (user.patient_id) {
      api(`/api/patients/${user.patient_id}`).then(setData).catch(e => setErr(e.message))
    } else {
      setErr('حساب شما به پرونده بیمار متصل نیست؛ با داروخانه تماس بگیرید.')
    }
  }, [])

  if (err) return <div><h2>سوابق و آزمایش‌های من</h2><Err msg={err} /></div>
  if (!data) return <h2>سوابق و آزمایش‌های من</h2>

  const reportUrl = `/api/patients/${data.id}/report.html?token=${encodeURIComponent(getToken())}`

  return (
    <div>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h2>سوابق و آزمایش‌های من</h2>
        <a className="btn green" href={reportUrl} target="_blank" rel="noreferrer">گزارش کامل 📄</a>
      </div>
      <p className="muted">کد پرونده: {data.code}</p>

      <div className="card">
        <h3>حساسیت‌ها و بیماری زمینه‌ای</h3>
        <p>حساسیت‌ها: <b>{data.allergies || 'ثبت نشده'}</b></p>
        <p>بیماری‌های زمینه‌ای: <b>{data.chronic || 'ثبت نشده'}</b></p>
      </div>

      <div className="card">
        <h3>نتایج آزمایش</h3>
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>تاریخ</th><th>آزمایش</th><th>نتیجه</th><th>دامنه مرجع</th><th>وضعیت</th></tr></thead>
            <tbody>
              {(data.labs || []).map(l => (
                <tr key={l.id}>
                  <td>{faDate(l.date)}</td><td>{l.test_name}</td><td><b>{l.value} {l.unit}</b></td><td>{l.ref_range}</td>
                  <td><span className={`badge ${l.status === 'normal' ? 'green' : l.status === 'high' ? 'red' : 'amber'}`}>{l.status_fa}</span></td>
                </tr>
              ))}
              {!(data.labs || []).length && <tr><td colSpan={5}>نتیجه‌ای ثبت نشده است</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>سوابق بیماری</h3>
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>تاریخ</th><th>نوع</th><th>عنوان</th><th>توضیح</th></tr></thead>
            <tbody>
              {(data.histories || []).map(h => (
                <tr key={h.id}>
                  <td>{faDate(h.date)}</td><td><span className="badge blue">{h.kind_fa || KIND_FA[h.kind]}</span></td>
                  <td>{h.title}</td><td>{h.description}</td>
                </tr>
              ))}
              {!(data.histories || []).length && <tr><td colSpan={4}>سابقه‌ای ثبت نشده است</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>نسخه‌های من</h3>
        {(data.prescriptions || []).map(rx => (
          <div key={rx.id} style={{ borderBottom: '1px dashed var(--line)', padding: '8px 0' }}>
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <b>{rx.code}</b><StatusBadge status={rx.status} />
              <span className="muted">{faDate(rx.issue_date)} — {rx.doctor}</span>
            </div>
            {rx.items.map((i, k) => (
              <div key={k} className="muted">• {i.drug_name} {i.strength} — {i.dose_text} × {faNum(i.frequency)} بار در روز — {faNum(i.duration_days)} روز</div>
            ))}
          </div>
        ))}
        {!(data.prescriptions || []).length && <p className="muted">نسخه‌ای ثبت نشده است.</p>}
      </div>
    </div>
  )
}

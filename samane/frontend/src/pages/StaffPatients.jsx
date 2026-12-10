import React, { useEffect, useState } from 'react'
import { api, getToken } from '../api.js'
import { Err, Ok, Modal, Field, StatusBadge, FreqLabel } from '../components.jsx'
import { faDate } from '../jalali.js'

const KINDS = [['illness', 'بیماری'], ['chronic', 'بیماری زمینه‌ای'], ['surgery', 'جراحی'],
  ['allergy', 'حساسیت'], ['vaccine', 'واکسیناسون'], ['note', 'یادداشت']]
const LAB_STATUSES = [['normal', 'طبیعی'], ['high', 'بالا'], ['low', 'پایین'], ['borderline', 'مرزی']]

const emptyPatient = { full_name: '', national_id: '', phone: '', birth_year: '', gender: '', blood_type: '', allergies: '', chronic: '', notes: '', account_username: '', account_password: '' }
const emptyHistory = { date: '', kind: 'illness', title: '', description: '' }
const emptyLab = { date: '', test_name: '', value: '', unit: '', ref_range: '', status: 'normal', notes: '' }

export default function StaffPatients({ user }) {
  const [list, setList] = useState([])
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')
  const [ok, setOk] = useState('')
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ ...emptyPatient })
  const [selected, setSelected] = useState(null)   // patient detail object
  const [tab, setTab] = useState('profile')
  const [histForm, setHistForm] = useState({ ...emptyHistory })
  const [labForm, setLabForm] = useState({ ...emptyLab })

  const load = async () => { try { setList(await api(`/api/patients?query=${encodeURIComponent(q)}`)) } catch (e) { setErr(e.message) } }
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [q])

  async function openDetail(id) {
    setErr(''); setOk('')
    try {
      setSelected(await api(`/api/patients/${id}`))
      setTab('profile')
    } catch (e) { setErr(e.message) }
  }

  async function create() {
    setErr(''); setOk('')
    try {
      const body = { ...form, birth_year: form.birth_year ? Number(form.birth_year) : null }
      const p = await api('/api/patients', { method: 'POST', body })
      setCreating(false)
      setOk(`بیمار با کد ${p.code} ثبت شد`)
      setForm({ ...emptyPatient })
      load()
    } catch (e) { setErr(e.message) }
  }

  async function addHistory() {
    setErr(''); setOk('')
    try {
      await api(`/api/patients/${selected.id}/history`, { method: 'POST', body: histForm })
      setOk('سابقه ثبت شد')
      setHistForm({ ...emptyHistory })
      openDetail(selected.id)
    } catch (e) { setErr(e.message) }
  }

  async function addLab() {
    setErr(''); setOk('')
    try {
      await api(`/api/patients/${selected.id}/labs`, { method: 'POST', body: labForm })
      setOk('نتیجه آزمایش ثبت شد')
      setLabForm({ ...emptyLab })
      openDetail(selected.id)
    } catch (e) { setErr(e.message) }
  }

  const reportUrl = selected ? `/api/patients/${selected.id}/report.html?token=${encodeURIComponent(getToken())}` : ''

  return (
    <div>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h2>بیماران و مشتریان ({list.length})</h2>
        <button className="btn" onClick={() => setCreating(true)}>+ بیمار جدید</button>
      </div>
      <input placeholder="جستجو با نام، کد پرونده، تلفن یا کد ملی…" value={q} onChange={e => setQ(e.target.value)} />
      <Err msg={err} /><Ok msg={ok} />

      <div className="tbl-wrap" style={{ marginTop: 12 }}>
        <table className="tbl">
          <thead><tr><th>کد</th><th>نام</th><th>تلفن</th><th>حساب کاربری</th><th>حساسیت/زمینه</th><th></th></tr></thead>
          <tbody>
            {list.map(p => (
              <tr key={p.id}>
                <td><b>{p.code}</b></td>
                <td>{p.full_name}</td>
                <td>{p.phone || '—'}</td>
                <td>{p.has_account ? <span className="badge green">{p.account_username}</span> : <span className="badge gray">بدون حساب</span>}</td>
                <td className="muted">{[p.allergies, p.chronic].filter(Boolean).join(' / ') || '—'}</td>
                <td><button className="btn sm" onClick={() => openDetail(p.id)}>پرونده</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {creating && (
        <Modal title="بیمار / مشتری جدید" onClose={() => setCreating(false)} wide>
          <div className="grid2">
            <Field label="نام کامل *"><input value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} /></Field>
            <Field label="کد ملی"><input value={form.national_id} onChange={e => setForm({ ...form, national_id: e.target.value })} /></Field>
            <Field label="تلفن"><input value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} /></Field>
            <Field label="سال تولد"><input value={form.birth_year} onChange={e => setForm({ ...form, birth_year: e.target.value })} /></Field>
            <Field label="جنسیت">
              <select value={form.gender} onChange={e => setForm({ ...form, gender: e.target.value })}>
                <option value="">—</option><option value="f">زن</option><option value="m">مرد</option>
              </select>
            </Field>
            <Field label="گروه خونی"><input value={form.blood_type} onChange={e => setForm({ ...form, blood_type: e.target.value })} /></Field>
          </div>
          <Field label="حساسیت‌های دارویی/غذایی"><textarea value={form.allergies} onChange={e => setForm({ ...form, allergies: e.target.value })} /></Field>
          <Field label="بیماری‌های زمینه‌ای"><textarea value={form.chronic} onChange={e => setForm({ ...form, chronic: e.target.value })} /></Field>
          <Field label="یادداشت"><textarea value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} /></Field>
          <h3 style={{ marginTop: 14 }}>حساب کاربری بیمار (اختیاری — برای دیدن داشبورد خودش)</h3>
          <div className="grid2">
            <Field label="نام کاربری"><input value={form.account_username} onChange={e => setForm({ ...form, account_username: e.target.value })} /></Field>
            <Field label="گذرواژه"><input value={form.account_password} onChange={e => setForm({ ...form, account_password: e.target.value })} /></Field>
          </div>
          <button className="btn" style={{ marginTop: 16 }} onClick={create}>ثبت</button>
        </Modal>
      )}

      {selected && (
        <Modal title={`پرونده ${selected.full_name} (${selected.code})`} onClose={() => setSelected(null)} wide>
          <div className="tabs">
            {[['profile', 'مشخصات'], ['histories', 'سوابق بیماری'], ['labs', 'نتایج آزمایش'],
              ['prescriptions', 'نسخه‌ها'], ['treatment', 'روند درمان'], ['report', 'گزارش']].map(([k, l]) => (
              <button key={k} className={tab === k ? 'active' : ''} onClick={() => setTab(k)}>{l}</button>
            ))}
          </div>

          {tab === 'profile' && (
            <div>
              <div className="grid2">
                <div>کد ملی: <b>{selected.national_id || '—'}</b></div>
                <div>تلفن: <b>{selected.phone || '—'}</b></div>
                <div>سال تولد: <b>{selected.birth_year || '—'}</b></div>
                <div>گروه خونی: <b>{selected.blood_type || '—'}</b></div>
                <div>حساسیت‌ها: <b>{selected.allergies || '—'}</b></div>
                <div>زمینه‌ای: <b>{selected.chronic || '—'}</b></div>
              </div>
              {selected.notes && <p className="muted">یادداشت: {selected.notes}</p>}
            </div>
          )}

          {tab === 'histories' && (
            <div>
              <table className="tbl">
                <thead><tr><th>تاریخ</th><th>نوع</th><th>عنوان</th><th>توضیح</th></tr></thead>
                <tbody>
                  {(selected.histories || []).map(h => (
                    <tr key={h.id}><td>{faDate(h.date)}</td><td><span className="badge blue">{h.kind_fa}</span></td><td>{h.title}</td><td>{h.description}</td></tr>
                  ))}
                  {!(selected.histories || []).length && <tr><td colSpan={4}>سابقه‌ای ثبت نشده است</td></tr>}
                </tbody>
              </table>
              <h3 style={{ marginTop: 16 }}>ثبت سابقه جدید</h3>
              <div className="grid3">
                <Field label="تاریخ (میلادی YYYY-MM-DD)"><input value={histForm.date} placeholder="2026-12-10" onChange={e => setHistForm({ ...histForm, date: e.target.value })} /></Field>
                <Field label="نوع">
                  <select value={histForm.kind} onChange={e => setHistForm({ ...histForm, kind: e.target.value })}>
                    {KINDS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                  </select>
                </Field>
                <Field label="عنوان"><input value={histForm.title} onChange={e => setHistForm({ ...histForm, title: e.target.value })} /></Field>
              </div>
              <Field label="توضیح"><textarea value={histForm.description} onChange={e => setHistForm({ ...histForm, description: e.target.value })} /></Field>
              <button className="btn" onClick={addHistory}>ثبت سابقه</button>
            </div>
          )}

          {tab === 'labs' && (
            <div>
              <table className="tbl">
                <thead><tr><th>تاریخ</th><th>آزمایش</th><th>نتیجه</th><th>دامنه</th><th>وضعیت</th><th>یادداشت</th></tr></thead>
                <tbody>
                  {(selected.labs || []).map(l => (
                    <tr key={l.id}>
                      <td>{faDate(l.date)}</td><td>{l.test_name}</td><td><b>{l.value} {l.unit}</b></td><td>{l.ref_range}</td>
                      <td><span className={`badge ${l.status === 'normal' ? 'green' : l.status === 'high' ? 'red' : 'amber'}`}>{l.status_fa}</span></td>
                      <td>{l.notes}</td>
                    </tr>
                  ))}
                  {!(selected.labs || []).length && <tr><td colSpan={6}>نتیجه‌ای ثبت نشده است</td></tr>}
                </tbody>
              </table>
              <h3 style={{ marginTop: 16 }}>ثبت نتیجه جدید</h3>
              <div className="grid3">
                <Field label="تاریخ"><input value={labForm.date} placeholder="2026-12-10" onChange={e => setLabForm({ ...labForm, date: e.target.value })} /></Field>
                <Field label="نام آزمایش"><input value={labForm.test_name} onChange={e => setLabForm({ ...labForm, test_name: e.target.value })} /></Field>
                <Field label="نتیجه"><input value={labForm.value} onChange={e => setLabForm({ ...labForm, value: e.target.value })} /></Field>
                <Field label="واحد"><input value={labForm.unit} onChange={e => setLabForm({ ...labForm, unit: e.target.value })} /></Field>
                <Field label="دامنه مرجع"><input value={labForm.ref_range} onChange={e => setLabForm({ ...labForm, ref_range: e.target.value })} /></Field>
                <Field label="وضعیت">
                  <select value={labForm.status} onChange={e => setLabForm({ ...labForm, status: e.target.value })}>
                    {LAB_STATUSES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
                  </select>
                </Field>
              </div>
              <Field label="یادداشت"><input value={labForm.notes} onChange={e => setLabForm({ ...labForm, notes: e.target.value })} /></Field>
              <button className="btn" onClick={addLab}>ثبت نتیجه</button>
            </div>
          )}

          {tab === 'prescriptions' && (
            <table className="tbl">
              <thead><tr><th>کد</th><th>وضعیت</th><th>تاریخ</th><th>پزشک</th><th>اقلام</th></tr></thead>
              <tbody>
                {(selected.prescriptions || []).map(rx => (
                  <tr key={rx.id}>
                    <td><b>{rx.code}</b></td><td><StatusBadge status={rx.status} /></td><td>{faDate(rx.issue_date)}</td>
                    <td>{rx.doctor}</td>
                    <td>{rx.items.map((i, k) => <div key={k}>{i.drug_name} {i.strength} — {i.dose_text} × <FreqLabel n={i.frequency} /></div>)}</td>
                  </tr>
                ))}
                {!(selected.prescriptions || []).length && <tr><td colSpan={5}>نسخه‌ای ثبت نشده است</td></tr>}
              </tbody>
            </table>
          )}

          {tab === 'treatment' && <TreatmentTab patientId={selected.id} />}

          {tab === 'report' && (
            <div>
              <p>گزارش کامل پرونده (سوابق، آزمایش‌ها، نسخه‌ها و روند مصرف) قابل چاپ و ذخیره PDF:</p>
              <a className="btn green" href={reportUrl} target="_blank" rel="noreferrer">باز کردن گزارش 📄</a>
            </div>
          )}
        </Modal>
      )}
    </div>
  )
}

export function TreatmentTab({ patientId }) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    api(`/api/patients/${patientId}/treatment`).then(setData).catch(e => setErr(e.message))
  }, [patientId])
  if (err) return <Err msg={err} />
  if (!data) return <p className="muted">در حال بارگذاری…</p>
  const ad = data.adherence
  return (
    <div>
      <div className="grid3">
        <div className="stat-box"><div className="stat-num">{ad.total}</div><div className="lbl">کل دوزهای برنامه‌ریزی‌شده</div></div>
        <div className="stat-box"><div className="stat-num">{ad.taken}</div><div className="lbl">مصرف‌شده</div></div>
        <div className="stat-box"><div className="stat-num" style={{ color: ad.missed ? 'var(--red)' : 'var(--green)' }}>{ad.missed}</div><div className="lbl">فراموش‌شده</div></div>
      </div>
      <p style={{ marginTop: 10 }}>پایبندی به درمان: <b>{ad.adherence_percent === null ? '—' : ad.adherence_percent + '٪'}</b></p>
      {data.active_prescriptions.length === 0 && <p className="muted">نسخه فعال در حال درمانی وجود ندارد.</p>}
      {data.active_prescriptions.map(rx => (
        <div className="card" key={rx.id}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <h3>{rx.code} — {rx.doctor}</h3>
            <StatusBadge status={rx.status} />
          </div>
          {rx.items_detail.map((i, k) => (
            <div key={k} style={{ borderBottom: '1px dashed var(--line)', paddingBottom: 8, marginBottom: 8 }}>
              <b>{i.drug_name} {i.strength}</b> — {i.dose_text} × <FreqLabel n={i.frequency} /> {i.times_text && `(${i.times_text})`} — {i.duration_days} روز
              <div className="row" style={{ marginTop: 6 }}>
                <div className="progress"><div style={{ width: (i.percent || 0) + '%' }} /></div>
                <span className="muted">{i.taken} مصرف / {i.missed} فراموش / {i.remaining_days} روز باقی‌مانده</span>
              </div>
              {i.instructions && <div className="muted">دستور: {i.instructions}</div>}
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Err, Ok, Modal, Field, DrugPicker } from '../components.jsx'

const emptyDrug = {
  name_fa: '', name_en: '', form: 'قرص', strengths: '', category: '',
  effects: '', usage: '', food: '', side_effects: '', warnings: '',
  interactions: '', default_frequency: 1,
}

export default function AdminDrugs({ user }) {
  const [drugs, setDrugs] = useState([])
  const [q, setQ] = useState('')
  const [err, setErr] = useState('')
  const [ok, setOk] = useState('')
  const [form, setForm] = useState(null)   // null | {...emptyDrug} | drug for edit
  const isEdit = form && form.id

  const load = async () => {
    try { setDrugs(await api(`/api/drugs?query=${encodeURIComponent(q)}`)) } catch (e) { setErr(e.message) }
  }
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [q])

  async function save() {
    setErr(''); setOk('')
    try {
      const body = { ...form, default_frequency: Number(form.default_frequency) || 1 }
      if (isEdit) await api(`/api/drugs/${form.id}`, { method: 'PUT', body })
      else await api('/api/drugs', { method: 'POST', body })
      setOk(isEdit ? 'دارو ویرایش شد' : 'دارو اضافه شد')
      setForm(null)
      load()
    } catch (e) { setErr(e.message) }
  }

  async function retire(d) {
    if (!window.confirm(`«${d.name_fa}» از بانک کنار گذاشته شود؟`)) return
    try { await api(`/api/drugs/${d.id}`, { method: 'DELETE' }); load() } catch (e) { setErr(e.message) }
  }

  const canEdit = user.role === 'admin'

  return (
    <div>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h2>بانک دارو ({drugs.length} دارو)</h2>
        {canEdit && <button className="btn" onClick={() => setForm({ ...emptyDrug })}>+ داروی جدید</button>}
      </div>
      <input placeholder="جستجو در نام، نام انگلیسی یا دسته…" value={q} onChange={e => setQ(e.target.value)} />
      <Err msg={err} /><Ok msg={ok} />
      <div className="tbl-wrap" style={{ marginTop: 12 }}>
        <table className="tbl">
          <thead><tr><th>نام فارسی</th><th>انگلیسی</th><th>فرم</th><th>دوزها</th><th>دسته</th><th>مصرف پیش‌فرض</th><th></th></tr></thead>
          <tbody>
            {drugs.map(d => (
              <tr key={d.id}>
                <td><b>{d.name_fa}</b></td>
                <td>{d.name_en}</td>
                <td>{d.form}</td>
                <td>{d.strengths || '—'}</td>
                <td>{d.category || '—'}</td>
                <td>{d.default_frequency} بار/روز</td>
                <td>
                  {canEdit && <>
                    <button className="btn sm gray" onClick={() => setForm({ ...emptyDrug, ...d })}>ویرایش</button>{' '}
                    <button className="btn sm red" onClick={() => retire(d)}>حذف</button>
                  </>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {form && (
        <Modal title={isEdit ? `ویرایش ${form.name_fa}` : 'داروی جدید'} onClose={() => setForm(null)} wide>
          <div className="grid2">
            <Field label="نام فارسی"><input value={form.name_fa} onChange={e => setForm({ ...form, name_fa: e.target.value })} /></Field>
            <Field label="نام انگلیسی"><input value={form.name_en} onChange={e => setForm({ ...form, name_en: e.target.value })} /></Field>
            <Field label="فرم دارویی"><input value={form.form} onChange={e => setForm({ ...form, form: e.target.value })} /></Field>
            <Field label="دوزها (با کاما)"><input value={form.strengths} onChange={e => setForm({ ...form, strengths: e.target.value })} placeholder="500 mg, 325 mg" /></Field>
            <Field label="دسته"><input value={form.category} onChange={e => setForm({ ...form, category: e.target.value })} /></Field>
            <Field label="دفعات پیش‌فرض در روز">
              <select value={form.default_frequency} onChange={e => setForm({ ...form, default_frequency: e.target.value })}>
                {[1, 2, 3, 4, 5, 6].map(n => <option key={n} value={n}>{n}</option>)}
              </select>
            </Field>
          </div>
          <Field label="کارکرد دارو"><textarea value={form.effects} onChange={e => setForm({ ...form, effects: e.target.value })} /></Field>
          <Field label="نحوه مصرف"><textarea value={form.usage} onChange={e => setForm({ ...form, usage: e.target.value })} /></Field>
          <Field label="نسبت با غذا"><input value={form.food} onChange={e => setForm({ ...form, food: e.target.value })} /></Field>
          <Field label="عوارض"><textarea value={form.side_effects} onChange={e => setForm({ ...form, side_effects: e.target.value })} /></Field>
          <Field label="هشدارها"><textarea value={form.warnings} onChange={e => setForm({ ...form, warnings: e.target.value })} /></Field>
          <Field label="تداخلات"><textarea value={form.interactions} onChange={e => setForm({ ...form, interactions: e.target.value })} /></Field>
          <button className="btn" style={{ marginTop: 16 }} onClick={save}>ذخیره</button>
        </Modal>
      )}
    </div>
  )
}

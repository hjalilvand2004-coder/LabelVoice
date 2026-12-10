import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Err, Ok, Modal, Field } from '../components.jsx'

const ROLE_FA = { admin: 'ادمین سیستم', doctor: 'پزشک', pharmacy: 'داروخانه', patient: 'بیمار / مشتری' }

const emptyUser = { username: '', password: '', full_name: '', role: 'patient', phone: '' }
const emptyPatient = { full_name: '', phone: '', national_id: '', birth_year: '', gender: '', blood_type: '', allergies: '', chronic: '' }

export default function AdminUsers({ user }) {
  const [users, setUsers] = useState([])
  const [err, setErr] = useState('')
  const [ok, setOk] = useState('')
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ ...emptyUser, patient: { ...emptyPatient } })
  const [editing, setEditing] = useState(null)
  const [newPass, setNewPass] = useState('')

  const load = async () => { try { setUsers(await api('/api/users')) } catch (e) { setErr(e.message) } }
  useEffect(() => { load() }, [])

  async function create() {
    setErr(''); setOk('')
    try {
      const body = { ...form, patient: form.role === 'patient'
        ? { ...form.patient, birth_year: form.patient.birth_year ? Number(form.patient.birth_year) : null }
        : undefined }
      await api('/api/users', { method: 'POST', body })
      setOk('کاربر جدید ساخته شد')
      setCreating(false)
      setForm({ ...emptyUser, patient: { ...emptyPatient } })
      load()
    } catch (e) { setErr(e.message) }
  }

  async function saveEdit() {
    setErr(''); setOk('')
    try {
      const body = { full_name: editing.full_name, phone: editing.phone, role: editing.role, active: editing.active }
      if (newPass) body.password = newPass
      await api(`/api/users/${editing.id}`, { method: 'PUT', body })
      setOk('تغییرات ذخیره شد')
      setEditing(null); setNewPass('')
      load()
    } catch (e) { setErr(e.message) }
  }

  async function toggle(u) {
    setErr(''); setOk('')
    try {
      await api(`/api/users/${u.id}`, { method: 'PUT', body: { active: !u.active } })
      load()
    } catch (e) { setErr(e.message) }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h2>کاربران سامانه</h2>
        <button className="btn" onClick={() => setCreating(true)}>+ کاربر جدید</button>
      </div>
      <Err msg={err} /><Ok msg={ok} />
      <div className="tbl-wrap">
        <table className="tbl">
          <thead><tr><th>نام کاربری</th><th>نام</th><th>نقش</th><th>تلفن</th><th>پرونده</th><th>وضعیت</th><th></th></tr></thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id}>
                <td><b>{u.username}</b></td>
                <td>{u.full_name}</td>
                <td><span className="badge blue">{ROLE_FA[u.role]}</span></td>
                <td>{u.phone || '—'}</td>
                <td>{u.patient_code || '—'}</td>
                <td>{u.active ? <span className="badge green">فعال</span> : <span className="badge red">غیرفعال</span>}</td>
                <td>
                  <button className="btn sm gray" onClick={() => { setEditing({ ...u }); setNewPass('') }}>ویرایش</button>{' '}
                  {u.id !== user.id && (
                    <button className={`btn sm ${u.active ? 'red' : 'green'}`} onClick={() => toggle(u)}>
                      {u.active ? 'غیرفعال' : 'فعال‌سازی'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {creating && (
        <Modal title="کاربر جدید" onClose={() => setCreating(false)}>
          <div className="grid2">
            <Field label="نام کاربری"><input value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} /></Field>
            <Field label="گذرواژه"><input value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></Field>
            <Field label="نام کامل"><input value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} /></Field>
            <Field label="تلفن"><input value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} /></Field>
            <Field label="نقش">
              <select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}>
                {Object.entries(ROLE_FA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </Field>
          </div>
          {form.role === 'patient' && (
            <>
              <h3 style={{ marginTop: 14 }}>پرونده بیمار متصل به این حساب</h3>
              <div className="grid2">
                <Field label="نام بیمار"><input value={form.patient.full_name} onChange={e => setForm({ ...form, patient: { ...form.patient, full_name: e.target.value } })} /></Field>
                <Field label="کد ملی"><input value={form.patient.national_id} onChange={e => setForm({ ...form, patient: { ...form.patient, national_id: e.target.value } })} /></Field>
                <Field label="سال تولد"><input value={form.patient.birth_year} onChange={e => setForm({ ...form, patient: { ...form.patient, birth_year: e.target.value } })} /></Field>
                <Field label="گروه خونی"><input value={form.patient.blood_type} onChange={e => setForm({ ...form, patient: { ...form.patient, blood_type: e.target.value } })} /></Field>
                <Field label="حساسیت‌ها"><input value={form.patient.allergies} onChange={e => setForm({ ...form, patient: { ...form.patient, allergies: e.target.value } })} /></Field>
                <Field label="بیماری زمینه‌ای"><input value={form.patient.chronic} onChange={e => setForm({ ...form, patient: { ...form.patient, chronic: e.target.value } })} /></Field>
              </div>
            </>
          )}
          <button className="btn" style={{ marginTop: 16 }} onClick={create}>ایجاد</button>
        </Modal>
      )}

      {editing && (
        <Modal title={`ویرایش ${editing.username}`} onClose={() => setEditing(null)}>
          <div className="grid2">
            <Field label="نام کامل"><input value={editing.full_name} onChange={e => setEditing({ ...editing, full_name: e.target.value })} /></Field>
            <Field label="تلفن"><input value={editing.phone} onChange={e => setEditing({ ...editing, phone: e.target.value })} /></Field>
            <Field label="نقش">
              <select value={editing.role} onChange={e => setEditing({ ...editing, role: e.target.value })}>
                {Object.entries(ROLE_FA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </Field>
            <Field label="گذرواژه جدید (اختیاری)"><input value={newPass} onChange={e => setNewPass(e.target.value)} placeholder="خالی = بدون تغییر" /></Field>
          </div>
          <button className="btn" style={{ marginTop: 16 }} onClick={saveEdit}>ذخیره</button>
        </Modal>
      )}
    </div>
  )
}

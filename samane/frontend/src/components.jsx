import React, { useEffect, useState } from 'react'
import { api } from './api.js'

export function Modal({ title, onClose, children, wide }) {
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal" style={wide ? { maxWidth: 920 } : null} onClick={e => e.stopPropagation()}>
        <div className="row" style={{ justifyContent: 'space-between', marginBottom: 10 }}>
          <h3>{title}</h3>
          <button className="btn gray sm" onClick={onClose}>بستن ✕</button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Err({ msg }) { return msg ? <div className="err">⚠ {msg}</div> : null }
export function Ok({ msg }) { return msg ? <div className="ok">✓ {msg}</div> : null }

export const RX_STATUS_BADGE = {
  issued: ['gray', 'صادر شده'],
  received: ['amber', 'دریافت داروخانه'],
  prepared: ['blue', 'آماده تحویل'],
  delivered: ['green', 'تحویل شده — در حال درمان'],
  finished: ['gray', 'پایان دوره'],
  canceled: ['red', 'لغو شده'],
}

export function StatusBadge({ status }) {
  const [cls, label] = RX_STATUS_BADGE[status] || ['gray', status]
  return <span className={`badge ${cls}`}>{label}</span>
}

/** انتخاب‌گر دارو با جستجو در بانک */
export function DrugPicker({ onPick, placeholder = 'نام دارو…' }) {
  const [q, setQ] = useState('')
  const [list, setList] = useState([])
  const [open, setOpen] = useState(false)
  useEffect(() => {
    if (!open) return
    const t = setTimeout(async () => {
      try { setList(await api(`/api/drugs?query=${encodeURIComponent(q)}`)) } catch { setList([]) }
    }, 250)
    return () => clearTimeout(t)
  }, [q, open])
  return (
    <div style={{ position: 'relative' }}>
      <input value={q} placeholder={placeholder}
        onChange={e => { setQ(e.target.value); setOpen(true) }} onFocus={() => setOpen(true)} />
      {open && list.length > 0 && (
        <div style={{ position: 'absolute', top: '100%', right: 0, left: 0, background: '#fff',
          border: '1px solid var(--line)', borderRadius: 10, zIndex: 30, maxHeight: 260, overflowY: 'auto' }}>
          {list.map(d => (
            <div key={d.id} style={{ padding: '8px 12px', cursor: 'pointer', borderBottom: '1px solid var(--line)' }}
              onMouseDown={() => { onPick(d); setOpen(false); setQ('') }}>
              <b>{d.name_fa}</b> <span className="muted">{d.name_en} — {d.form} {d.strengths}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

/** انتخاب بیمار از فهرست (برای کارکنان) */
export function PatientSelect({ value, onChange }) {
  const [list, setList] = useState([])
  useEffect(() => { api('/api/patients').then(setList).catch(() => setList([])) }, [])
  return (
    <select value={value} onChange={e => onChange(e.target.value)}>
      <option value="">— انتخاب بیمار —</option>
      {list.map(p => <option key={p.id} value={p.id}>{p.full_name} ({p.code})</option>)}
    </select>
  )
}

export function FreqLabel({ n }) {
  return `${n} بار در روز`
}

export function Field({ label, children }) {
  return <div><label>{label}</label>{children}</div>
}

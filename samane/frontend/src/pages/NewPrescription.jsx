import React, { useState } from 'react'
import { api } from '../api.js'
import { Err, Ok, DrugPicker, PatientSelect, Field } from '../components.jsx'
import { runOcr } from '../ocr.js'

const blankItem = (drug) => ({
  drug_id: drug ? drug.id : null,
  drug_name: drug ? drug.name_fa : '',
  name_en: drug ? drug.name_en : '',
  strength: drug ? (drug.strengths.split(',')[0] || '').trim() : '',
  dose_text: '1',
  frequency: drug ? drug.default_frequency : 1,
  times_text: '',
  duration_days: 5,
  instructions: drug ? drug.food : '',
  matched: !!drug,
  candidates: [],
})

export default function NewPrescription({ user }) {
  const [patientId, setPatientId] = useState('')
  const [image, setImage] = useState(null)          // File یا dataURL
  const [imagePreview, setImagePreview] = useState('')
  const [ocrText, setOcrText] = useState('')
  const [ocrBusy, setOcrBusy] = useState(false)
  const [ocrStatus, setOcrStatus] = useState('')
  const [ocrProgress, setOcrProgress] = useState(0)
  const [items, setItems] = useState([])
  const [notes, setNotes] = useState('')
  const [err, setErr] = useState('')
  const [ok, setOk] = useState('')
  const [savedCode, setSavedCode] = useState('')

  function onFile(e) {
    const f = e.target.files[0]
    if (!f) return
    setImage(f)
    setImagePreview(URL.createObjectURL(f))
    setOk(''); setErr('')
  }

  async function browserOcr() {
    if (!imagePreview) { setErr('ابتدا عکس نسخه را انتخاب کنید'); return }
    setErr(''); setOcrBusy(true); setOcrProgress(0); setOcrStatus('آماده‌سازی موتور OCR…')
    try {
      const text = await runOcr(imagePreview, (status, progress) => {
        setOcrStatus(status === 'recognizing text' ? 'در حال خواندن متن…' : status)
        setOcrProgress(Math.round((progress || 0) * 100))
      })
      setOcrText(text.trim())
      if (!text.trim()) setErr('متنی خوانده نشد — عکس واضح‌تر بگیرید یا متن را دستی وارد کنید')
    } catch (ex) {
      setErr('OCR مرورگر: ' + ex.message)
    } finally {
      setOcrBusy(false)
    }
  }

  async function parseText() {
    setErr(''); setOk('')
    try {
      const res = await api('/api/ocr/parse', { method: 'POST', body: { text: ocrText } })
      setItems(res.items)
      setOk(`${res.items.filter(i => i.matched).length} قلم با بانک دارو تطبیق یافت — قبل از ثبت، پارامترها را بررسی و اصلاح کنید`)
    } catch (ex) { setErr(ex.message) }
  }

  function updateItem(idx, patch) {
    setItems(items.map((it, i) => i === idx ? { ...it, ...patch } : it))
  }

  async function save() {
    setErr(''); setOk('')
    if (!patientId) { setErr('بیمار را انتخاب کنید'); return }
    if (!items.length) { setErr('حداقل یک قلم دارویی لازم است'); return }
    try {
      const body = {
        patient_id: Number(patientId),
        items: items.filter(i => i.drug_id || i.drug_name).map(i => ({
          drug_id: i.drug_id, drug_name: i.drug_name || 'قلم دستی',
          strength: i.strength, dose_text: i.dose_text, frequency: Number(i.frequency) || 1,
          times_text: i.times_text, duration_days: Number(i.duration_days) || 5,
          instructions: i.instructions,
        })),
        notes, ocr_text: ocrText,
      }
      const rx = await api('/api/prescriptions', { method: 'POST', body })
      setSavedCode(rx.code)
      setItems([]); setOcrText(''); setImage(null); setImagePreview(''); setNotes('')
    } catch (ex) { setErr(ex.message) }
  }

  return (
    <div>
      <h2>نسخه جدید</h2>
      {savedCode && <div className="ok">✓ نسخه <b>{savedCode}</b> ثبت شد و در صف داروخانه قرار گرفت.</div>}
      <div className="card">
        <Field label="بیمار"><PatientSelect value={patientId} onChange={setPatientId} /></Field>
      </div>

      <div className="card">
        <h3>۱) عکس نسخه و OCR</h3>
        <div className="grid2">
          <div>
            <input type="file" accept="image/*" capture="environment" onChange={onFile} />
            {imagePreview && (
              <div style={{ marginTop: 10 }}>
                <img src={imagePreview} alt="پیش‌نمایش نسخه" style={{ maxWidth: '100%', borderRadius: 10, border: '1px solid var(--line)' }} />
              </div>
            )}
          </div>
          <div>
            <button className="btn" onClick={browserOcr} disabled={ocrBusy || !imagePreview}>
              {ocrBusy ? 'در حال تحلیل…' : 'تحلیل با مرورگر (OCR آفلاین)'}
            </button>
            {ocrBusy && <div className="ocr-progress"><div style={{ width: ocrProgress + '%' }} /></div>}
            {ocrBusy && <p className="muted">{ocrStatus} — {ocrProgress}٪</p>}
            <p className="muted">
              موتور OCR فارسی+انگلیسی کاملاً لوکال در مرورگر اجرا می‌شود (بدون اینترنت).
              متن خوانده‌شده قابل ویرایش است؛ سپس «تحلیل متن» را بزنید.
            </p>
          </div>
        </div>
        <Field label="متن نسخه (خودکار یا دستی — قابل ویرایش)">
          <textarea value={ocrText} onChange={e => setOcrText(e.target.value)}
            placeholder={'مثال:\nاستامینوفن 500 mg\n2 قرص هر 8 ساعت به مدت 5 روز'} />
        </Field>
        <button className="btn green" onClick={parseText} disabled={!ocrText.trim()}>تحلیل متن → اقلام نسخه</button>
      </div>

      {items.length > 0 && (
        <div className="card">
          <h3>۲) اقلام نسخه — بررسی و اصلاح</h3>
          {items.map((it, idx) => (
            <ItemEditor key={idx} it={it} idx={idx} onUpdate={updateItem}
              onRemove={() => setItems(items.filter((_, i) => i !== idx))} />
          ))}
          <button className="btn gray sm" onClick={() => setItems([...items, blankItem(null)])}>+ قلم دستی</button>
        </div>
      )}

      <div className="card">
        <h3>۳) ثبت نهایی</h3>
        <Field label="یادداشت پزشک (اختیاری)"><textarea value={notes} onChange={e => setNotes(e.target.value)} /></Field>
        <button className="btn" onClick={save}>ثبت نسخه و ارسال به داروخانه</button>
      </div>
      <div className="disclaimer">این فرم ابزار ثبت و اطلاع‌رسانی است؛ مسئولیت تجویز با پزشک است. پس از تحویل داروخانه، برنامه مصرف بیمار به‌طور خودکار ساخته می‌شود.</div>
    </div>
  )
}

function ItemEditor({ it, idx, onUpdate, onRemove }) {
  return (
    <div style={{ border: '1px dashed var(--line)', borderRadius: 10, padding: '10px 14px', marginBottom: 10 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <span>
          {it.matched
            ? <span className="badge green">✓ تطبیق بانک دارو{it.confidence ? ` (${it.confidence})` : ''}</span>
            : <span className="badge amber">بدون تطبیق — دارو را انتخاب کنید</span>}
        </span>
        <button className="btn sm red" onClick={onRemove}>حذف</button>
      </div>
      {!it.matched && it.candidates && it.candidates.length > 0 && (
        <div className="row" style={{ marginTop: 6 }}>
          <span className="muted">پیشنهادها:</span>
          {it.candidates.map(c => (
            <button key={c.id} className="btn sm gray"
              onClick={() => api(`/api/drugs/${c.id}`).then(d => onUpdate(idx, blankItem(d)))}>
              {c.name_fa} ({c.score})
            </button>
          ))}
        </div>
      )}
      <div className="grid2" style={{ marginTop: 8 }}>
        <Field label="دارو (جستجو در بانک)">
          <div className="row">
            <b style={{ minWidth: 110 }}>{it.drug_name || '—'}</b>
            <DrugPicker onPick={d => onUpdate(idx, blankItem(d))} placeholder="تغییر دارو…" />
          </div>
        </Field>
        <Field label="دوز (مثلاً 500 mg)"><input value={it.strength} onChange={e => onUpdate(idx, { strength: e.target.value })} /></Field>
        <Field label="میزان هر مصرف (مثلاً 2 قرص)"><input value={it.dose_text} onChange={e => onUpdate(idx, { dose_text: e.target.value })} /></Field>
        <Field label="دفعات در روز">
          <select value={it.frequency} onChange={e => onUpdate(idx, { frequency: Number(e.target.value) })}>
            {[1, 2, 3, 4, 5, 6].map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        </Field>
        <Field label="ساعات مصرف (اختیاری)"><input value={it.times_text} onChange={e => onUpdate(idx, { times_text: e.target.value })} placeholder="صبح و شب" /></Field>
        <Field label="مدت (روز)">
          <input type="number" min="1" max="180" value={it.duration_days}
            onChange={e => onUpdate(idx, { duration_days: e.target.value })} />
        </Field>
      </div>
      <Field label="دستور خاص (با غذا، ناشتا و…)"><input value={it.instructions} onChange={e => onUpdate(idx, { instructions: e.target.value })} /></Field>
    </div>
  )
}

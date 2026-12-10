import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { Err, DrugPicker } from '../components.jsx'
import { runOcr } from '../ocr.js'
import { faNum } from '../jalali.js'

export default function ScanDrug({ user }) {
  const videoRef = useRef(null)
  const streamRef = useRef(null)
  const [camOn, setCamOn] = useState(false)
  const [shot, setShot] = useState(null)
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('')
  const [ocrText, setOcrText] = useState('')
  const [result, setResult] = useState(null)
  const [err, setErr] = useState('')
  const [manualDrug, setManualDrug] = useState(null)

  useEffect(() => () => stopCam(), [])

  async function startCam() {
    setErr('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 } }, audio: false,
      })
      streamRef.current = stream
      setCamOn(true)
      setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream
          videoRef.current.play()
        }
      }, 50)
    } catch (e) {
      setErr('دسترسی به دوربین ممکن نشد: ' + e.message + ' — می‌توانید عکس را از گالری انتخاب کنید.')
    }
  }

  function stopCam() {
    if (streamRef.current) { streamRef.current.getTracks().forEach(t => t.stop()); streamRef.current = null }
    setCamOn(false)
  }

  function capture() {
    const video = videoRef.current
    if (!video) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth || 1280
    canvas.height = video.videoHeight || 720
    canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
    setShot(canvas.toDataURL('image/jpeg', 0.9))
    stopCam()
  }

  function onFile(e) {
    const f = e.target.files[0]
    if (!f) return
    setShot(URL.createObjectURL(f))
    setResult(null); setOcrText('')
  }

  async function analyze() {
    if (!shot) return
    setErr(''); setBusy(true); setResult(null); setProgress(0); setStatus('آماده‌سازی موتور OCR…')
    try {
      const text = await runOcr(shot, (st, pr) => {
        setStatus(st === 'recognizing text' ? 'خواندن متن جعبه دارو…' : st)
        setProgress(Math.round((pr || 0) * 100))
      })
      setOcrText(text.trim())
      const res = await api('/api/identify/drug', { method: 'POST', body: { text } })
      setResult(res)
    } catch (ex) {
      setErr(ex.message)
    } finally {
      setBusy(false); setStatus('')
    }
  }

  async function pickCandidate(c) {
    try { setManualDrug(await api(`/api/drugs/${c.id}`)) } catch (e) { setErr(e.message) }
  }

  return (
    <div>
      <h2>اسکن دارو با دوربین</h2>
      <p className="muted">از جعبهٔ دارو عکس بگیرید؛ سامانه متن روی جعبه را می‌خواند و بر اساس نسخهٔ شما توضیح می‌دهد دارو چیست و چگونه مصرف شود.</p>
      <Err msg={err} />

      <div className="cam-box">
        {camOn
          ? <video ref={videoRef} playsInline muted />
          : shot
            ? <img src={shot} alt="عکس دارو" />
            : <div style={{ padding: '60px 20px', textAlign: 'center', color: '#b0bec5' }}>📷 دوربین خاموش است</div>}
        <div className="cam-actions">
          {!camOn && !shot && <button className="btn" onClick={startCam}>روشن کردن دوربین</button>}
          {camOn && <button className="btn green" onClick={capture}>عکس بگیر 📸</button>}
          {shot && <button className="btn gray" onClick={() => { setShot(null); setResult(null); setOcrText('') }}>عکس جدید</button>}
          {shot && <button className="btn" onClick={analyze} disabled={busy}>{busy ? 'در حال تحلیل…' : 'تشخیص دارو'}</button>}
        </div>
      </div>

      <div className="row" style={{ justifyContent: 'center', marginTop: 10 }}>
        <input type="file" accept="image/*" onChange={onFile} style={{ maxWidth: 320 }} />
      </div>

      {busy && <div className="ocr-progress" style={{ maxWidth: 640, margin: '14px auto' }}><div style={{ width: progress + '%' }} /></div>}
      {busy && <p style={{ textAlign: 'center' }} className="muted">{status} — {progress}٪</p>}

      {ocrText && (
        <div className="card" style={{ marginTop: 14 }}>
          <h3>متن خوانده‌شده</h3>
          <pre style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit', fontSize: 13 }}>{ocrText}</pre>
        </div>
      )}

      {result && (result.matched ? <DrugResult res={result} /> : (
        <div className="card">
          <h3>شناسایی نشد</h3>
          <p>{result.message}</p>
          {result.candidates.length > 0 && (
            <div>
              <p className="muted">پیشنهاد نزدیک‌ترین داروها:</p>
              {result.candidates.map(c => (
                <button key={c.id} className="btn sm gray" style={{ margin: 4 }} onClick={() => pickCandidate(c)}>
                  {c.name_fa} ({faNum(c.score)})
                </button>
              ))}
            </div>
          )}
          <div className="row" style={{ marginTop: 10 }}>
            <DrugPicker onPick={d => setManualDrug(d)} placeholder="یا مستقیم از بانک دارو انتخاب کنید…" />
          </div>
        </div>
      ))}

      {!result && manualDrug && <DrugResult res={{ drug: manualDrug, personal: null, message: 'اطلاعات عمومی دارو:', missed_guide: '' }} manual />}

      <div className="disclaimer" style={{ marginTop: 14 }}>
        هشدار: توضیحات این بخش صرفاً اطلاع‌رسانی عمومی است و جایگزین نظر پزشک/داروخانه نیست. در صورت تردید مصرف نکنید و با داروخانه تماس بگیرید.
      </div>
    </div>
  )
}

function DrugResult({ res, manual }) {
  const d = res.drug
  const personal = res.personal
  return (
    <div className="card drug-result" style={{ marginTop: 14 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <h3>💊 {d.name_fa} <span className="muted">({d.name_en})</span></h3>
        <span className="badge blue">{d.category}</span>
      </div>
      {!manual && res.message && <p><b>{res.message}</b></p>}

      {personal && personal.in_prescription && (
        <div style={{ background: 'var(--green-bg)', borderRadius: 10, padding: '10px 14px', margin: '10px 0' }}>
          <h4>بر اساس نسخه شما:</h4>
          {personal.entries.map((e, k) => (
            <div key={k} style={{ marginBottom: 8 }}>
              نسخه <b>{e.rx_code}</b> — {e.dose_text}، <b>{faNum(e.frequency)} بار در روز</b>
              {e.times_text ? ` (${e.times_text})` : ''} — به مدت {faNum(e.duration_days)} روز
              {e.instructions ? ` — ${e.instructions}` : ''}
              <div className="muted">دوزهای امروز باقی‌مانده: {faNum(e.remaining_today)}
                {e.next_times.length ? ` در ساعت ${e.next_times.map(faNum).join('، ')}` : ' (کامل شده)'}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="section"><h4>دارو چیست و چه کاری می‌کند؟</h4><p>{d.effects}</p></div>
      <div className="section"><h4>نحوه مصرف عمومی</h4><p>{d.usage}</p></div>
      <div className="section"><h4>نسبت با غذا</h4><p>{d.food || 'محدودیت خاصی ندارد.'}</p></div>
      <div className="section"><h4>عوارض احتمالی</h4><p>{d.side_effects}</p></div>
      <div className="section"><h4>هشدارها</h4><p>{d.warnings}</p></div>
      <div className="section"><h4>تداخلات مهم</h4><p>{d.interactions}</p></div>
      {res.missed_guide && <div className="disclaimer">{res.missed_guide}</div>}
    </div>
  )
}

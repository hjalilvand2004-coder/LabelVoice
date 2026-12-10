import React, { useState } from 'react'
import { login } from '../api.js'

export default function Login({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try {
      const user = await login(username.trim(), password)
      onLogin(user)
    } catch (ex) {
      setErr(ex.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-wrap">
      <form className="login-card" onSubmit={submit}>
        <div className="logo">💊 LabelVoice</div>
        <div className="sub">سامانه مدیریت دارو و نسخه — نسخه ۴.۰.۰</div>
        <label>نام کاربری</label>
        <input value={username} onChange={e => setUsername(e.target.value)} autoFocus />
        <label>گذرواژه</label>
        <input type="password" value={password} onChange={e => setPassword(e.target.value)} />
        <div className="err" style={{ display: err ? 'block' : 'none' }}>⚠ {err}</div>
        <button className="btn" style={{ width: '100%', marginTop: 14 }} disabled={busy}>
          {busy ? 'در حال ورود…' : 'ورود'}
        </button>
        <div className="demo-creds">
          حساب‌های نمونه (اگر ادمین تغییرشان نداده باشد):<br />
          ادمین: <b>admin / admin123</b> — پزشک: <b>doctor / doctor123</b><br />
          داروخانه: <b>pharmacy / pharmacy123</b> — بیمار: <b>patient / patient123</b>
        </div>
      </form>
    </div>
  )
}

// تبدیل میلادی به جلالی (الگوریتم استاندارد) + ابزار نمایش تاریخ فارسی
export function toJalali(gy, gm, gd) {
  const g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
  let jy = gy <= 1600 ? 0 : 979
  gy -= gy <= 1600 ? 621 : 1600
  const gy2 = gm > 2 ? gy + 1 : gy
  let days = 365 * gy + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100)
    + Math.floor((gy2 + 399) / 400) - 80 + gd + g_d_m[gm - 1]
  jy += 33 * Math.floor(days / 12053)
  days %= 12053
  jy += 4 * Math.floor(days / 1461)
  days %= 1461
  if (days > 365) {
    jy += Math.floor((days - 1) / 365)
    days = (days - 1) % 365
  }
  const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30)
  const jd = 1 + (days < 186 ? days % 31 : (days - 186) % 30)
  return [jy, jm, jd]
}

const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'
export function faNum(s) {
  return String(s ?? '').replace(/\d/g, d => FA_DIGITS[+d])
}

export function faDate(iso) {
  if (!iso) return '—'
  const m = String(iso).match(/(\d{4})-(\d{2})-(\d{2})/)
  if (!m) return String(iso)
  const [jy, jm, jd] = toJalali(+m[1], +m[2], +m[3])
  return faNum(`${jy}/${String(jm).padStart(2, '0')}/${String(jd).padStart(2, '0')}`)
}

export function faDateTime(iso) {
  if (!iso) return '—'
  const [d, t] = String(iso).split('T')
  const hhmm = (t || '').slice(0, 5)
  return faDate(d) + (hhmm ? ` — ${faNum(hhmm)}` : '')
}

export const MONTHS_FA = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
  'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']

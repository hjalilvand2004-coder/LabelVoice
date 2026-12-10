// موتور OCR مرورگر (tesseract.js) — کاملاً آفلاین با فایل‌های لوکال در /tess/
let workerPromise = null

function tessPaths() {
  // با روتینگ hash مسیر همیشه "/" است؛ مسیرهای مطلق امن‌اند
  const base = import.meta.env.BASE_URL || './'
  const b = base.endsWith('/') ? base : base + '/'
  return {
    workerPath: b + 'tess/worker.min.js',
    mainPath: b + 'tess/tesseract.min.js',
    corePath: b + 'tess/',
    langPath: b + 'tess/',
  }
}

export function ocrProgressSetup(onProgress) {
  return (m) => {
    if (onProgress && m && m.status) onProgress(m.status, m.progress || 0)
  }
}

async function getWorker(onProgress) {
  if (!window.Tesseract) {
    throw new Error('موتور OCR بارگذاری نشده است — صفحه را دوباره باز کنید')
  }
  if (!workerPromise) {
    workerPromise = window.Tesseract.createWorker(['fas', 'eng'], 1, {
      ...tessPaths(),
      gzip: false,
      logger: ocrProgressSetup(onProgress),
    }).catch(err => { workerPromise = null; throw err })
  }
  return workerPromise
}

/** متن یک تصویر (Blob/File/dataURL/canvas) را OCR می‌کند */
export async function runOcr(imageSource, onProgress) {
  const worker = await getWorker(onProgress)
  const { data } = await worker.recognize(imageSource)
  return data.text || ''
}

export async function terminateOcr() {
  if (workerPromise) {
    const w = await workerPromise.catch(() => null)
    if (w) await w.terminate()
    workerPromise = null
  }
}

import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// base نسبی برای کار با هر مسیر (پرتیبل هم روی 127.0.0.1 سرو می‌شود)
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { outDir: 'dist', sourcemap: false },
  server: {
    port: 5173,
    proxy: { '/api': 'http://127.0.0.1:8800' },
  },
})

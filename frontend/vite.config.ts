import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Override with API_URL=http://localhost:5001 npm run dev
      '/api': process.env.API_URL ?? 'http://localhost:5000',
    },
  },
})

import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

// Em dev, /api/* vai para a API local (sem CORS). Em produção o Caddy faz o mesmo.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  server: {
    proxy: {
      // imagens enviadas: a API serve a pasta uploads em dev (em produção é o Caddy)
      '/uploads': { target: process.env.API_URL ?? 'http://127.0.0.1:8000', changeOrigin: true },
      '/api': {
        target: process.env.API_URL ?? 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
  test: { environment: 'jsdom' },
})

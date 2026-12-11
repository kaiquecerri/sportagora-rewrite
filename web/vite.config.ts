import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

// Endereço público do site (canonical, Open Graph, dados estruturados). Troque ao ter domínio próprio:
//   SITE_URL=https://meusite.com.br npm run build
const SITE_URL = (process.env.SITE_URL ?? 'https://sportagora-cerri.duckdns.org').replace(/\/$/, '')

// Em dev, /api/* vai para a API local (sem CORS). Em produção o Caddy faz o mesmo.
export default defineConfig({
  plugins: [
    vue(),
    tailwindcss(),
    { name: 'site-url', transformIndexHtml: (html: string) => html.replaceAll('%SITE_URL%', SITE_URL) },
  ],
  // JavaScript moderno: navegadores atuais não precisam de transformações para código legado
  build: { target: 'es2022' },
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
  test: { environment: 'jsdom', include: ['src/**/*.test.ts'], setupFiles: ['src/test-setup.ts'] },
})

// Tira os prints do README (docs/screenshots). Uso: node shots.mjs
import { chromium } from '@playwright/test'
import { mkdirSync } from 'node:fs'

const PROD = 'https://sportagora-cerri.duckdns.org'
const LOCAL = 'http://localhost:5173'
const OUT = '../docs/screenshots'
const PASSWORD = 'E2e-Senha-123!'
mkdirSync(OUT, { recursive: true })

const browser = await chromium.launch()
const ctx = async (opts = {}) => browser.newContext({ locale: 'pt-BR', viewport: { width: 1440, height: 900 }, colorScheme: 'dark', ...opts })
const snap = async (page, name, full = false) => {
  await page.waitForTimeout(1200)
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: full })
  console.log('ok', name)
}

// ---- público (produção)
{
  const c = await ctx()
  const p = await c.newPage()
  await p.goto(PROD + '/')
  await p.waitForSelector('h1, h2')
  await snap(p, '01-home')
  await p.goto(PROD + '/events/20016')
  await snap(p, '02-evento')
  await p.goto(PROD + '/pratique')
  await p.waitForTimeout(2500)
  await snap(p, '03-pratique')
  await p.goto(PROD + '/planos')
  await snap(p, '04-planos')
  await c.close()

  const light = await ctx({ colorScheme: 'light' })
  const pl = await light.newPage()
  await pl.goto(PROD + '/')
  await snap(pl, '05-home-claro')
  await light.close()

  const en = await ctx({ locale: 'en-US' })
  const pe = await en.newPage()
  await pe.goto(PROD + '/')
  await snap(pe, '06-home-ingles')
  await en.close()

  const mob = await ctx({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true })
  const pm = await mob.newPage()
  await pm.goto(PROD + '/')
  await snap(pm, '07-mobile-home')
  await pm.goto(PROD + '/events/20016')
  await snap(pm, '08-mobile-evento')
  await mob.close()
}

// ---- logado (ambiente local com dados de demonstração)
async function login(page, email) {
  await page.goto(LOCAL + '/login')
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Senha').fill(PASSWORD)
  await page.getByRole('button', { name: 'Conectar-se' }).click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
}

{
  const c = await ctx()
  const p = await c.newPage()
  await login(p, 'e2e.org@teste.local')
  await p.goto(LOCAL + '/me/painel')
  await p.waitForTimeout(1500)
  await snap(p, '09-painel-organizador', true)
  await p.goto(LOCAL + '/me/events')
  await snap(p, '10-meus-eventos')
  await c.close()
}

{
  const c = await ctx()
  const p = await c.newPage()
  await login(p, 'e2e.a@teste.local')
  // inscreve em um evento futuro com ingresso grátis para mostrar o QR code
  await p.goto(LOCAL + '/')
  await p.getByPlaceholder('Nome do evento').fill('Basquete 3x3 no Ibirapuera')
  await p.getByRole('link', { name: /Basquete 3x3 no Ibirapuera/ }).first().click()
  await p.waitForTimeout(1500)
  const btn = p.getByRole('button', { name: /Inscrever-se|Reservar/ }).first()
  if (await btn.count()) { await btn.click(); await p.waitForTimeout(2000) }
  await p.goto(LOCAL + '/me/registrations')
  await p.getByRole('button', { name: 'Ver ingresso' }).first().click().catch(() => {})
  await p.waitForTimeout(800)
  await snap(p, '13-meus-ingressos', true)
  await p.goto(LOCAL + '/me')
  await snap(p, '14-meu-perfil', true)
  await p.goto(LOCAL + '/u/200519')
  await snap(p, '15-perfil-publico', true)
  await c.close()
}

await browser.close()

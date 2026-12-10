import { expect, test } from '@playwright/test'
import { login, openEvent } from './helpers'

test('a página inicial lista eventos e o SEO básico está no ar', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle(/Sport Agora/)
  await expect(page.getByRole('heading', { name: 'Próximos eventos' })).toBeVisible()
})

test('login errado mostra erro; login certo entra', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('E-mail').fill('e2e.a@teste.local')
  await page.getByLabel('Senha').fill('senha-errada')
  await page.getByRole('button', { name: 'Conectar-se' }).click()
  await expect(page.getByRole('alert')).toBeVisible()
  await login(page, 'e2e.a@teste.local')
})

test('inscrição grátis aparece em Meus ingressos e pode ser cancelada', async ({ page }) => {
  await login(page, 'e2e.a@teste.local')
  await openEvent(page, '[E2E] Pelada com vagas')
  await page.getByRole('button', { name: 'Inscrever-se' }).click()
  await page.goto('/me/registrations')
  await expect(page.getByText('[E2E] Pelada com vagas')).toBeVisible()
  await page.getByRole('button', { name: 'Cancelar', exact: true }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Cancelar inscrição' }).click()
  await expect(page.getByText('[E2E] Pelada com vagas')).toHaveCount(0)
})

test('evento lotado: entrar e sair da lista de espera', async ({ page }) => {
  await login(page, 'e2e.b@teste.local')
  await openEvent(page, '[E2E] Pelada lotada')
  await page.getByRole('button', { name: 'Entrar na lista de espera' }).click()
  await expect(page.getByText('Na fila: 1º')).toBeVisible()
  await page.getByRole('button', { name: 'Sair da fila' }).click()
  await expect(page.getByRole('button', { name: 'Entrar na lista de espera' })).toBeVisible()
})

test('favoritar um evento e vê-lo em Favoritos', async ({ page }) => {
  await login(page, 'e2e.b@teste.local')
  await openEvent(page, '[E2E] Pelada com vagas')
  await page.getByRole('button', { name: /Favoritar/ }).click()
  await expect(page.getByRole('button', { name: /Favorito$/ })).toBeVisible()
  await page.goto('/me/favorites')
  await expect(page.getByText('[E2E] Pelada com vagas')).toBeVisible()
  await page.getByRole('button', { name: 'Remover dos favoritos' }).first().click()
})

test('organizador vê o painel', async ({ page }) => {
  await login(page, 'e2e.org@teste.local')
  await page.goto('/me/painel')
  await expect(page.getByRole('heading', { name: 'Painel do organizador' })).toBeVisible()
  await expect(page.getByText('Inscrições confirmadas nos últimos 14 dias')).toBeVisible()
})

test('pegar a última vaga não oferece fila de espera e o ingresso aparece mesmo com fila em outro evento', async ({ page }) => {
  // regressão: ingresso sumia de "Meus ingressos" quando a pessoa estava em alguma fila
  await login(page, 'e2e.b@teste.local')
  await openEvent(page, '[E2E] Pelada lotada')
  await page.getByRole('button', { name: 'Entrar na lista de espera' }).click()
  await expect(page.getByText('Na fila: 1º')).toBeVisible()

  await openEvent(page, '[E2E] Pelada com vagas')
  await page.getByRole('button', { name: 'Inscrever-se' }).click()
  await expect(page.getByText('✓ Você está inscrito')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Entrar na lista de espera' })).toHaveCount(0)

  await page.goto('/me/registrations')
  await expect(page.getByRole('heading', { name: 'Lista de espera' })).toBeVisible()
  await expect(page.getByRole('link', { name: '[E2E] Pelada com vagas' })).toBeVisible() // o ingresso continua visível

  await page.getByRole('button', { name: 'Cancelar', exact: true }).click()
  await page.getByRole('alertdialog').getByRole('button', { name: 'Cancelar inscrição' }).click()
  await page.getByRole('button', { name: 'Sair da fila' }).click()
})

test('organizador cadastra a chave Pix no painel de repasses', async ({ page }) => {
  await login(page, 'e2e.org@teste.local')
  await page.goto('/me/painel')
  await expect(page.getByRole('heading', { name: 'Repasses' })).toBeVisible()
  await page.getByLabel(/Sua chave Pix/).fill('e2e.org@teste.local')
  await page.getByRole('button', { name: 'Salvar chave' }).click()
  await expect(page.getByText('Chave Pix salva.')).toBeVisible()
  await page.reload()
  await expect(page.getByLabel(/Sua chave Pix/)).toHaveValue('e2e.org@teste.local')
})

test('o site é instalável: manifesto válido e ícones', async ({ page, request }) => {
  await page.goto('/')
  await expect(page.locator('link[rel="manifest"]')).toHaveAttribute('href', '/manifest.webmanifest')
  const manifest = await (await request.get('/manifest.webmanifest')).json()
  expect(manifest.display).toBe('standalone')
  for (const icon of manifest.icons) expect((await request.get(icon.src)).ok()).toBeTruthy()
})

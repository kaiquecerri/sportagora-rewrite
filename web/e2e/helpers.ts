import { expect, type Page } from '@playwright/test'

export const PASSWORD = 'E2e-Senha-123!'

export async function login(page: Page, email: string) {
  await page.goto('/login')
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Senha').fill(PASSWORD)
  await page.getByRole('button', { name: 'Conectar-se' }).click()
  await expect(page).not.toHaveURL(/\/login/)
}

export async function openEvent(page: Page, title: string) {
  await page.goto('/')
  await page.getByPlaceholder('Nome do evento').fill(title)
  await page.getByRole('link', { name: new RegExp(title.replace(/[[\]]/g, '\\$&')) }).first().click()
  await expect(page.getByRole('heading', { level: 1, name: title })).toBeVisible()
}

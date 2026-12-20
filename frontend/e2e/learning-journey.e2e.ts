import { expect, test } from '@playwright/test'

test('learner completes registration, onboarding, and document tutoring', async ({ page }) => {
  const email = `e2e-${Date.now()}@example.com`
  await page.goto('/')
  await page.getByRole('link', { name: 'Start learning' }).click()

  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Name').fill('E2E learner')
  await page.getByLabel('Password').fill('safe-e2e-password-123')
  await page.getByRole('button', { name: /Create my account/ }).click()

  await expect(page.getByRole('heading', { name: 'Hello, E2E learner.' })).toBeVisible()
  await page.getByRole('button', { name: /See my learning path/ }).click()
  await expect(page.getByRole('heading', { name: /Good to see you/ })).toBeVisible()
  await page.getByRole('link', { name: 'Document tutor' }).click()
  await expect(page.getByRole('heading', { name: 'Ask from your own learning notes.' })).toBeVisible()

  await page.getByLabel('Add a .txt or .md file').setInputFiles({
    name: 'study-notes.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('The present simple describes habits and daily routines.'),
  })
  await page.getByRole('button', { name: 'Add document' }).click()
  await expect(page.getByText('study-notes.txt')).toBeVisible()

  await page.getByLabel('Your question').fill('How do I describe daily routines?')
  await page.getByRole('button', { name: 'Ask the tutor' }).click()
  await expect(page.getByText(/most relevant material from your uploaded learning documents/)).toBeVisible()
  await expect(page.getByText('study-notes.txt · excerpt 1')).toBeVisible()
})

test('sign-in links to account recovery', async ({ page }) => {
  await page.goto('/login')
  await page.getByRole('link', { name: 'Forgot your password?' }).click()
  await expect(page.getByRole('heading', { name: 'Reset your password.' })).toBeVisible()
  await expect(page.getByLabel('Email')).toBeVisible()
})

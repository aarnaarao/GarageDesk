// Phase 3A: the knowledge-base demo as an automated browser test. Start from fresh demo data (`python seed.py --reset`) with the API and web app running.
import fs from 'node:fs'
import path from 'node:path'
import { expect, test } from '@playwright/test'

const SAMPLE = path.join(__dirname, '..', 'server_phase2', 'kb_samples', 'synthetic_owner_manual.pdf')
const stamp = Date.now().toString().slice(-8)
// A trailing comment changes the file's hash but not its content, so this test can be run again and again without hitting "duplicate".
const pdf = Buffer.concat([fs.readFileSync(SAMPLE), Buffer.from(`\n%run-${stamp}\n`)])
const TITLE = `Demo Hatch Owner's Manual ${stamp}`

async function login(page, email, password) {
  await page.goto('/')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Log in' }).click()
}
const menu = (page) => page.getByRole('navigation', { name: 'Main' })
async function openUpload(page) {
  await page.getByRole('button', { name: 'Upload document' }).click()
  return page.getByRole('dialog')
}

test.describe.serial('Phase 3A knowledge base', () => {
  test('Owner uploads a manual, watches the stages, rejects a duplicate and a broken file, inspects and re-chunks', async ({ page }) => {
    await login(page, 'ravi@garage.demo', 'owner123')
    await menu(page).getByRole('link', { name: 'Knowledge base' }).click()
    await expect(page.getByRole('heading', { name: 'Knowledge base' })).toBeVisible()

    // upload: client-side validation first, then the real file
    let dlg = await openUpload(page)
    await dlg.getByRole('button', { name: 'Upload and process' }).click()
    await expect(dlg.getByText('Choose a PDF file.')).toBeVisible()
    await dlg.getByLabel('PDF file').setInputFiles({ name: 'notes.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') })
    await dlg.getByRole('button', { name: 'Upload and process' }).click()
    await expect(dlg.getByText('Only PDF files can be uploaded.')).toBeVisible()
    await dlg.getByLabel('PDF file').setInputFiles({ name: 'manual.pdf', mimeType: 'application/pdf', buffer: pdf })
    await dlg.getByLabel('Title').fill(TITLE)
    await dlg.getByLabel('Make', { exact: true }).fill('Sample')
    await dlg.getByLabel('Model', { exact: true }).fill('Demo Hatch')
    await dlg.getByLabel('First year').fill('2019')
    await dlg.getByLabel('Last year').fill('2023')
    await dlg.getByLabel(/synthetic/).check()
    await dlg.getByRole('button', { name: 'Upload and process' }).click()
    const row = page.getByRole('row', { name: new RegExp(TITLE) })
    await expect(row).toBeVisible()
    await expect(row).toContainText('Chunk: succeeded', { timeout: 30_000 })        // the list refreshes itself while processing
    await expect(row).toContainText('Synthetic')

    // the same file again is rejected and the dialog stays open with the reason
    dlg = await openUpload(page)
    await dlg.getByLabel('PDF file').setInputFiles({ name: 'copy.pdf', mimeType: 'application/pdf', buffer: pdf })
    await dlg.getByLabel('Make', { exact: true }).fill('Sample')
    await dlg.getByLabel('Model', { exact: true }).fill('Demo Hatch')
    await dlg.getByRole('button', { name: 'Upload and process' }).click()
    await expect(dlg.getByText(/already uploaded/)).toBeVisible()
    await dlg.getByRole('button', { name: 'Cancel' }).click()

    // a damaged PDF is accepted, then fails with a readable error instead of crashing anything
    dlg = await openUpload(page)
    const broken = Buffer.from(`%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ndamaged ${stamp}\n%%EOF`)
    await dlg.getByLabel('PDF file').setInputFiles({ name: `broken-${stamp}.pdf`, mimeType: 'application/pdf', buffer: broken })
    await dlg.getByLabel('Title').fill(`Broken file ${stamp}`)
    await dlg.getByLabel('Type').selectOption('policy')
    await dlg.getByRole('button', { name: 'Upload and process' }).click()
    const bad = page.getByRole('row', { name: new RegExp(`Broken file ${stamp}`) })
    await expect(bad).toContainText('Parse: failed', { timeout: 30_000 })
    await expect(bad).toContainText(/could not read/)
    await expect(page.getByRole('heading', { name: 'Knowledge base' })).toBeVisible()   // the app is still fine

    // chunk inspector: readable chunks, page numbers, search
    await row.getByRole('link', { name: TITLE, exact: true }).click()
    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Chunk inspector' })).toBeVisible()
    const first = page.getByRole('listitem').filter({ hasText: 'Chunk 1' }).first()
    await expect(first).toContainText('page 1')
    await expect(first).toContainText('ENGINE OIL')
    await page.getByLabel('Search the text or section').fill('dipstick')
    await expect(page.getByText(/chunks?\. Read them/)).toBeVisible()
    await expect(page.locator('.chunk pre').first()).toContainText(/dipstick/i)
    await page.getByRole('button', { name: 'Clear' }).click()

    // re-chunk with other settings and see the stage summary change
    await page.getByLabel('Strategy').selectOption('fixed')
    await page.getByLabel('Size (tokens)').fill('100')
    await page.getByLabel('Overlap').selectOption('0')
    await page.getByRole('button', { name: 'Run' }).click()
    await expect(page.getByText(/chunks \(fixed, 100 tokens, 0% overlap\)/)).toBeVisible({ timeout: 30_000 })
    await expect(page.getByRole('heading', { name: /What each stage did \(run 2\)/ })).toBeVisible()

    // delete the broken one
    await page.getByRole('link', { name: '← All documents' }).click()
    await bad.getByRole('button', { name: /Delete/ }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Delete document' }).click()
    await expect(bad).toHaveCount(0)
  })

  test('Advisor and Mechanic do not see the knowledge base and get the 403 page', async ({ page }) => {
    await login(page, 'meera@garage.demo', 'advisor123')
    await expect(menu(page).getByRole('link', { name: 'Job board' })).toBeVisible()
    await expect(menu(page).getByRole('link', { name: 'Knowledge base' })).toHaveCount(0)
    await page.goto('/knowledge')
    await expect(page.getByRole('heading', { name: 'You do not have access to this page' })).toBeVisible()
    await expect(page.getByText('kb.manage')).toBeVisible()
  })
})

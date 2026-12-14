// P15: the final demo script as one automated browser test. Start from fresh demo data: `python seed.py --reset`.
import { expect, test } from '@playwright/test'

const stamp = Date.now().toString().slice(-6)
const NEW_USER = { name: `Demo Mechanic ${stamp}`, email: `demo${stamp}@garage.demo`, password: 'temp12345', newPassword: 'brandnew99' }

async function login(page, email, password) {
  await page.goto('/')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Log in' }).click()
}
const menu = (page) => page.getByRole('navigation', { name: 'Main' })
const logout = async (page) => { await page.getByRole('button', { name: 'Log out' }).last().click(); await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible() }

test.describe.serial('GarageDesk demo script', () => {
  test('1. Owner: creates a user, receives stock, raises and receives a purchase order, changes a permission', async ({ page }) => {
    await login(page, 'ravi@garage.demo', 'owner123')
    await expect(menu(page).getByRole('link', { name: 'Users' })).toBeVisible()

    // create a user
    await menu(page).getByRole('link', { name: 'Users' }).click()
    await page.getByRole('button', { name: 'Add user' }).click()
    const dlg = page.getByRole('dialog')
    await dlg.getByLabel('Full name').fill(NEW_USER.name)
    await dlg.getByLabel('Email').fill(NEW_USER.email)
    await dlg.getByLabel('Role').selectOption('Mechanic')
    await dlg.getByLabel('First password').fill(NEW_USER.password)
    await dlg.getByRole('button', { name: 'Create user' }).click()
    await expect(page.getByRole('row', { name: new RegExp(NEW_USER.email) })).toBeVisible()
    // you cannot deactivate yourself
    await expect(page.getByRole('button', { name: 'Deactivate Ravi Menon' })).toBeDisabled()

    // receive stock
    await menu(page).getByRole('link', { name: 'Inventory' }).click()
    await page.getByRole('link', { name: 'Battery 55Ah' }).click()
    await page.getByRole('button', { name: 'Receive stock' }).click()
    await page.getByRole('dialog').getByLabel(/Quantity received/).fill('4')
    await page.getByRole('dialog').getByRole('button', { name: 'Receive stock' }).click()
    await expect(page.getByText('Stock is now 6')).toBeVisible()
    await expect(page.getByRole('row', { name: /Received.*\+4/ })).toBeVisible()

    // adjust needs a reason and a confirmation
    await page.getByRole('button', { name: 'Adjust stock' }).click()
    await page.getByRole('dialog').getByLabel(/Change/).fill('-1')
    await page.getByRole('dialog').getByRole('button', { name: 'Review adjustment' }).click()
    await expect(page.getByText('A reason is required.')).toBeVisible()
    await page.getByRole('dialog').getByLabel('Reason').fill('Cycle count')
    await page.getByRole('dialog').getByRole('button', { name: 'Review adjustment' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Adjust stock' }).last().click()
    await expect(page.getByText(/Stock adjusted −1/)).toBeVisible()

    // purchase order from the reorder list, received in two parts
    await menu(page).getByRole('link', { name: 'Inventory' }).click()
    await page.getByRole('tab', { name: 'Reorder list' }).click()
    await page.getByRole('button', { name: 'Create purchase order' }).first().click()
    await expect(page.getByRole('heading', { name: /PO-\d+/ })).toBeVisible()
    await page.getByRole('button', { name: 'Mark as ordered' }).click()
    await expect(page.getByText(/marked as ordered/)).toBeVisible()
    await page.getByRole('button', { name: 'Fill all outstanding' }).click()
    await page.getByRole('button', { name: 'Receive stock' }).click()
    await expect(page.getByText('Stock received')).toBeVisible()
    await expect(page.locator('.chip', { hasText: 'Received' }).first()).toBeVisible()

    // edit permissions: remove "Take payment" from Advisor, then put it back
    await menu(page).getByRole('link', { name: 'Roles' }).click()
    const box = page.getByRole('checkbox', { name: 'Advisor: Take payment and print invoices' })
    await box.uncheck()
    await page.getByRole('row', { name: /^Save/ }).getByRole('button').first().click()
    await expect(page.getByText('Advisor permissions saved')).toBeVisible()
    await box.check()
    await page.getByRole('row', { name: /^Save/ }).getByRole('button').first().click()
    await expect(page.getByText('Advisor permissions saved').last()).toBeVisible()

    // audit log shows it
    await menu(page).getByRole('link', { name: 'Audit log' }).click()
    await expect(page.getByRole('cell', { name: 'role.permissions_changed' }).first()).toBeVisible()
    await logout(page)
  })

  test('2. New user: temporary password forces a change, then sees only mechanic screens', async ({ page }) => {
    await login(page, NEW_USER.email, NEW_USER.password)
    await expect(page.getByRole('heading', { name: 'Choose a new password' })).toBeVisible()
    await page.getByLabel('Temporary password').fill(NEW_USER.password)
    await page.getByLabel('New password', { exact: true }).fill(NEW_USER.newPassword)
    await page.getByLabel('Confirm new password').fill(NEW_USER.newPassword)
    await page.getByRole('button', { name: 'Change password' }).click()
    await expect(menu(page).getByRole('link', { name: 'My jobs' })).toBeVisible()
    await expect(menu(page).getByRole('link', { name: 'Users' })).toHaveCount(0)
    await page.reload()                                         // the login survives a refresh
    await expect(menu(page).getByRole('link', { name: 'My jobs' })).toBeVisible()
  })

  test('3. Mechanic: 403 page, own jobs only, adds a part and cannot exceed stock', async ({ page }) => {
    await login(page, 'imran@garage.demo', 'mechanic123')
    await expect(menu(page).getByRole('link', { name: 'My jobs' })).toBeVisible()
    await expect(menu(page).getByRole('link', { name: 'Job board' })).toHaveCount(0)
    await page.goto('/users')
    await expect(page.getByRole('heading', { name: 'You do not have access to this page' })).toBeVisible()
    await expect(page.getByText('users.manage')).toBeVisible()

    await page.goto('/mine')
    await page.locator('article a').first().click()
    await expect(page.getByRole('heading', { name: 'Estimate' })).toBeVisible()
    const item = page.getByLabel('Add from catalogue')
    await expect(item.locator('option').first()).toContainText('Part:')           // mechanics are offered parts only
    await item.selectOption(await item.locator('option', { hasText: 'Tyre 185' }).getAttribute('value'))
    await page.getByLabel('Qty').fill('99')
    await page.getByRole('button', { name: 'Add line' }).click()
    await expect(page.locator('.toast', { hasText: /Only \d+ pcs in stock/ })).toBeVisible()   // 409
    await page.getByLabel('Qty').fill('1')
    await page.getByRole('button', { name: 'Add line' }).click()
    await expect(page.getByText('Line added')).toBeVisible()
    await logout(page)
  })

  test('4. Advisor: books an appointment, checks the car in, takes payment', async ({ page }) => {
    await login(page, 'meera@garage.demo', 'advisor123')
    await menu(page).getByRole('link', { name: 'Appointments' }).click()
    const tomorrow = new Date(Date.now() + 86_400_000)
    const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
    await page.getByLabel('Day').fill(iso(tomorrow))
    await page.getByRole('button', { name: 'Book appointment' }).click()
    const d = page.getByRole('dialog')
    await d.getByLabel('Customer name').fill(`Demo Customer ${stamp}`)
    await d.getByLabel('Mobile number').fill(`9${stamp.padStart(9, '0')}`)
    await d.getByLabel('Registration').fill(`KA 09 ZZ ${stamp.slice(-4)}`)
    await d.getByLabel('Make').fill('Maruti')
    await d.getByLabel('Model').fill('Baleno')
    await d.getByLabel('Year').fill('2021')
    await d.getByLabel('Date and time').fill(`${iso(tomorrow)}T11:00`)
    await d.getByLabel('What needs doing?').fill('Brake noise and service')
    await d.getByRole('button', { name: 'Book appointment' }).click()
    await expect(page.getByText('Appointment booked')).toBeVisible()
    await page.getByRole('button', { name: new RegExp(`Check in Demo Customer ${stamp}`) }).click()
    await expect(page.getByText(/Checked in. Job GD-\d+ created/)).toBeVisible()

    await page.getByRole('link', { name: /GD-\d+/ }).first().click()
    await expect(page.getByRole('heading', { name: 'Estimate' })).toBeVisible()
    await page.getByRole('button', { name: 'Add line' }).click()                    // first catalogue item (General service)
    await expect(page.getByText('Line added')).toBeVisible()
    await page.getByRole('button', { name: 'Record payment' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Record payment' }).click()
    await expect(page.getByText(/Payment of .* recorded/)).toBeVisible()
    await expect(page.getByText('Paid, so this job is read-only.')).toBeVisible()
    await menu(page).getByRole('link', { name: 'Reports' }).click()
    await expect(page.getByRole('heading', { name: 'Top items by revenue (before GST)' })).toBeVisible()
    await logout(page)
  })

  test('5. A bad token sends you to login with a message', async ({ page }) => {
    await login(page, 'meera@garage.demo', 'advisor123')
    await expect(menu(page)).toBeVisible()
    await page.evaluate(() => localStorage.setItem('garagedesk.token', 'tampered'))
    await page.goto('/board')
    await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible()
  })

  test('6. An expired session returns you to the page you were on after logging in again', async ({ page }) => {
    await login(page, 'ravi@garage.demo', 'owner123')
    await menu(page).getByRole('link', { name: 'Inventory' }).click()
    await expect(page.getByRole('heading', { name: 'Inventory' })).toBeVisible()
    await page.evaluate(() => localStorage.setItem('garagedesk.token', 'expired-or-tampered'))
    await page.getByLabel('Search').fill('brake')                     // the next request gets a 401
    await expect(page.getByText('Your session ended. Please log in again.')).toBeVisible()
    await page.getByLabel('Email').fill('ravi@garage.demo')
    await page.getByLabel('Password', { exact: true }).fill('owner123')
    await page.getByRole('button', { name: 'Log in' }).click()
    await expect(page).toHaveURL(/\/inventory$/)
    await expect(page.getByRole('heading', { name: 'Inventory' })).toBeVisible()
  })

  test('7. Phase 1 screens still work on PostgreSQL: New job, Job board, Customers', async ({ page }) => {
    await login(page, 'meera@garage.demo', 'advisor123')
    await menu(page).getByRole('link', { name: 'New job' }).click()
    await page.getByLabel('Customer name').fill(`Phase One ${stamp}`)
    await page.getByLabel('Mobile number').fill(`8${stamp.padStart(9, '0')}`)
    await page.getByLabel('Registration number').fill(`KA 05 PP ${stamp.slice(-4)}`)
    await page.getByLabel('Year').fill('2020')
    await page.getByLabel('Make').fill('Tata')
    await page.getByLabel('Model').fill('Punch')
    await page.getByLabel('Complaint').fill('Clutch feels heavy')
    const in3 = new Date(Date.now() + 3 * 86_400_000)
    await page.getByLabel('Promised date').fill(`${in3.getFullYear()}-${String(in3.getMonth() + 1).padStart(2, '0')}-${String(in3.getDate()).padStart(2, '0')}`)
    await page.getByRole('button', { name: 'Save job' }).click()
    await expect(page.getByText(/is on the board in Received/)).toBeVisible()
    await menu(page).getByRole('link', { name: 'Job board' }).click()
    await expect(page.getByRole('region', { name: 'Received' }).getByText('Clutch feels heavy')).toBeVisible()
    await menu(page).getByRole('link', { name: 'Customers' }).click()
    await page.getByLabel('Search customers').fill(`Phase One ${stamp}`)
    await expect(page.getByText(`Phase One ${stamp}`)).toBeVisible()
  })
})

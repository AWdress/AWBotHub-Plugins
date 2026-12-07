import assert from 'node:assert/strict'
import path from 'node:path'
import http from 'node:http'
import { readFile, mkdir } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'

const root = path.resolve('.')
const platform = process.env.AWBOTHUB_TEST_FRONTEND || path.resolve(root, '../AWBotNest_v2/frontend')
const { build } = await import(pathToFileURL(path.join(root, 'plugins_v2/auto_subscribe/frontend/node_modules/vite/dist/node/index.js')))
const vue = (await import(pathToFileURL(path.join(root, 'plugins_v2/auto_subscribe/frontend/node_modules/@vitejs/plugin-vue/dist/index.mjs')))).default
const { chromium } = await import(pathToFileURL(path.join(platform, 'node_modules/playwright/index.mjs')))
await build({
  configFile: false, root, base: '/tests_v2/nf_resubscribe_ui_dist/', plugins: [vue()],
  resolve: { alias: { vue: path.join(platform, 'node_modules/vue/dist/vue.esm-bundler.js'), '@platform': path.join(platform, 'src') } },
  build: { outDir: 'tests_v2/nf_resubscribe_ui_dist', emptyOutDir: true, rollupOptions: { input: path.join(root, 'tests_v2/nf_resubscribe_fixture.html') } },
  logLevel: 'error',
})
const server = http.createServer(async (req, res) => {
  try {
    const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
    const local = path.resolve(root, '.' + pathname)
    if (!local.startsWith(root + path.sep)) throw new Error('Outside fixture')
    const bytes = await readFile(local)
    const type = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.png': 'image/png' }[path.extname(local)] || 'application/octet-stream'
    res.writeHead(200, { 'Content-Type': type }); res.end(bytes)
  } catch { res.writeHead(404); res.end('Not found') }
})
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
const port = server.address().port
const browser = await chromium.launch({ headless: true, args: ['--no-proxy-server'] })
const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } })
const errors = []
page.on('pageerror', error => errors.push(error.message))
await page.route(/^https?:\/\//, route => {
  const url = new URL(route.request().url())
  if (url.hostname !== '127.0.0.1' || url.port !== String(port)) return route.abort()
  if (url.pathname.startsWith('/api/')) return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  return route.continue()
})
try {
  await page.goto(`http://127.0.0.1:${port}/tests_v2/nf_resubscribe_ui_dist/tests_v2/nf_resubscribe_fixture.html`)
  await page.waitForFunction(() => window.fixtureReady)
  const saved = { api_url: 'https://nextfind.invalid/api/openapi', api_key: 'offline-fake-key', notify: false, custom_probe: 'preserved' }
  await page.evaluate(saved => window.mountPlugin('auto_subscribe', 'Config', saved), saved)
  const toggle = page.getByRole('switch', { name: '已退订自动恢复', exact: true })
  await toggle.waitFor({ state: 'attached' })
  await assert.doesNotReject(() => toggle.isChecked())
  assert.equal(await toggle.isChecked(), false, 'Existing configs without the key must default off')
  await page.getByRole('button', { name: '保存配置', exact: true }).click()
  await page.waitForFunction(() => window.testSaved?.restore_cancelled_subscriptions === false)
  await page.locator('label').filter({ has: toggle }).click()
  assert.equal(await toggle.isChecked(), true)
  await page.getByRole('button', { name: '保存配置', exact: true }).click()
  await page.waitForFunction(() => window.testSaved?.restore_cancelled_subscriptions === true)
  assert.equal(await page.evaluate(() => window.testSaved.custom_probe), 'preserved')
  assert.equal(await page.evaluate(() => window.testSaved.notify), false)
  const reloaded = await page.evaluate(() => window.testSaved)
  await page.evaluate(saved => window.mountPlugin('auto_subscribe', 'Config', saved), reloaded)
  await page.waitForFunction(() => document.querySelector('input[aria-describedby="restore-cancelled-help"]')?.checked === true)
  await toggle.focus()
  await page.keyboard.press('Space')
  assert.equal(await toggle.isChecked(), false)
  await page.getByRole('button', { name: '保存配置', exact: true }).click()
  await page.waitForFunction(() => window.testSaved?.restore_cancelled_subscriptions === false)
  assert.ok((await page.locator('#restore-cancelled-help').innerText()).includes('默认关闭'))
  await mkdir(path.join(root, '.impeccable/review'), { recursive: true })
  for (const [theme, width] of [['light', 1280], ['transparent', 390]]) {
    await page.setViewportSize({ width, height: 1000 })
    await page.evaluate(theme => {
      const root = document.documentElement
      root.removeAttribute('style'); root.dataset.theme = theme
      if (theme === 'light') for (const [key, value] of Object.entries({ 'bg-canvas': '#f4f6fa', 'bg-base': '#f4f6fa', 'bg-card': '#fff', 'bg-elevated': '#fff', 'surface-inset': '#edf0f5', 'text-primary': '#1c1c1e', 'text-secondary': '#4e5563', 'text-muted': '#636b78', 'border': '#cbd1db', 'border-card': '#cbd1db', 'border-light': '#b9c2ce', 'accent-solid': '#215bd6' })) root.style.setProperty('--' + key, value)
    }, theme)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await toggle.scrollIntoViewIfNeeded()
    const section = page.locator('.as-ios-card').filter({ has: toggle })
    await section.screenshot({ path: path.join(root, `.impeccable/review/nf-resubscribe-${theme}.png`), animations: 'disabled' })
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2), false, `${theme} horizontal overflow`)
  }
  assert.deepEqual(errors, [])
  assert.deepEqual(await page.evaluate(() => window.testErrors), [])
  assert.equal(await page.evaluate(() => window.testCalls.some(call => call.method === 'POST')), false, 'UI test must not launch subscription business')
  console.log('PASS offline production Config: default off, save on/off, reload, unrelated config preservation, desktop/light and mobile/transparent rendering')
} finally {
  await page.evaluate(() => window.unmountPlugin()).catch(() => {})
  await browser.close()
  await new Promise(resolve => server.close(resolve))
}

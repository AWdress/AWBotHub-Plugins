// Actual distributed Vue configuration pages; mock host, localhost-only browser.
// From the repository root:
//   npm install --no-save --package-lock=false playwright vue
//   npx playwright install chromium
//   node tests_v2/test_poster_frontends.mjs
// Existing test runtimes may instead be selected explicitly with
// POSTER_PLAYWRIGHT_MODULE (Playwright package entry file) and POSTER_VUE_MODULE
// (the standalone vue/dist/vue.esm-browser.js file). Paths may be absolute or
// relative to the working directory; no sibling repositories are discovered.
import assert from 'node:assert/strict'
import path from 'node:path'
import http from 'node:http'
import { access, readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { fileURLToPath, pathToFileURL } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const require = createRequire(import.meta.url)
const installHelp = 'From the repository root run: npm install --no-save --package-lock=false playwright vue; '
  + 'then npx playwright install chromium.'
async function dependencyFile(specifier, variable, description) {
  try {
    const file = process.env[variable] ? path.resolve(process.env[variable]) : require.resolve(specifier)
    await access(file)
    return file
  } catch (cause) {
    throw new Error(`Missing ${description}. ${installHelp} Or set ${variable} to its module file.`, { cause })
  }
}
const playwrightFile = await dependencyFile('playwright', 'POSTER_PLAYWRIGHT_MODULE', 'Playwright test dependency')
const vueFile = await dependencyFile('vue/dist/vue.esm-browser.js', 'POSTER_VUE_MODULE', 'standalone Vue browser dependency')
let chromium
try {
  const module = await import(pathToFileURL(playwrightFile))
  chromium = module.chromium || module.default?.chromium
  if (!chromium?.launch) throw new TypeError('Selected module does not export chromium.launch')
} catch (cause) {
  throw new Error(`Unable to load Playwright. ${installHelp} Or set POSTER_PLAYWRIGHT_MODULE to its package entry file.`, { cause })
}
const names = ['bomb_game', 'human_lottery', 'keyword_auto_reply', 'hhan_lottery',
  'quiz_game', 'red_packet_send', 'transfer', 'zhuque_lottery']
const server = http.createServer(async (request, response) => {
  try {
    const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname)
    if (pathname === '/__poster_fixture_deps__/vue.mjs') {
      response.writeHead(200, { 'Content-Type': 'application/javascript; charset=utf-8', 'Cache-Control': 'no-store' })
      response.end(await readFile(vueFile))
      return
    }
    const published = pathname.match(/^\/api\/plugins\/([a-z0-9_]+)\/fe\/(.*)$/)
    if (published && !names.includes(published[1])) throw new Error('Unknown offline plugin')
    const assetPath = published ? `/plugins_v2/${published[1]}/frontend/dist/${published[2]}` : pathname
    const local = path.resolve(root, '.' + assetPath)
    if (!local.startsWith(root + path.sep)) throw new Error('Outside offline fixture')
    const bytes = await readFile(local)
    response.writeHead(200, {
      'Content-Type': { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
        '.css': 'text/css; charset=utf-8' }[path.extname(local)] || 'application/octet-stream',
      'Cache-Control': 'no-store',
    })
    response.end(bytes)
  } catch {
    response.writeHead(404)
    response.end('Offline fixture asset not found')
  }
})
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
const port = server.address().port
const origin = `http://127.0.0.1:${port}`
let browser
try {
  browser = await chromium.launch({ headless: true, args: ['--no-proxy-server'] })
} catch (cause) {
  await new Promise(resolve => server.close(resolve))
  throw new Error('Unable to launch test Chromium. Run npx playwright install chromium for the selected Playwright installation.', { cause })
}
const failures = []
const blocked = []

async function revealOutput(page, name) {
  await page.waitForFunction(() => window.fixtureReady, { timeout: 10000 })
  const errors = await page.evaluate(() => window.errors)
  assert.deepEqual(errors, [], `${name}: mounting distributed Config`)
  const section = { red_packet_send: ['.rp-send-side-item', '发放与文案'],
    transfer: ['.tf-side-item', '排行榜'], zhuque_lottery: ['.side-item', '通知'] }[name]
  if (section) await page.locator(section[0]).filter({ hasText: section[1] }).click()
  const isTransfer = name === 'transfer'
  const select = page.locator(isTransfer ? 'select:has(option[value="rich_table"])' : 'select:has(option[value="receipt"])')
  await select.waitFor({ state: 'visible', timeout: 10000 })
  assert.equal(await select.count(), 1, `${name}: one visible output control`)
  assert.deepEqual(await select.locator('option').evaluateAll(options => options.map(option => option.value)),
    isTransfer ? ['image', 'rich_table', 'text'] : ['poster', 'receipt'], `${name}: available output options`)
  if (isTransfer) assert.equal(await page.locator('select:has(option[value="receipt"])').count(), 0,
    'transfer: poster controls must not replace historical leaderboard output modes')
  return select
}

try {
  for (const name of names) {
    const context = await browser.newContext({ viewport: { width: 1100, height: 900 } })
    const page = await context.newPage()
    const errors = [], missing = []
    page.setDefaultTimeout(10000)
    page.on('pageerror', error => errors.push(error.message))
    page.on('response', response => { if (response.status() >= 400) missing.push(response.url()) })
    await page.route('**/*', route => {
      const url = route.request().url()
      if (url.startsWith(origin + '/') || url.startsWith('data:')) return route.continue()
      blocked.push({ name, url })
      return route.abort()
    })
    try {
      await page.goto(`${origin}/tests_v2/poster_frontend_fixture.html?plugin=${name}`)
      const transfer = name === 'transfer'
      const field = transfer ? 'rank_output' : 'message_style'
      const initial = transfer ? 'image' : 'poster'
      let select = await revealOutput(page, name)
      assert.equal(await select.inputValue(), initial, `${name}: historical default preserved`)
      // Transfer retains all three original modes, not compact poster/receipt;
      // every saved mode must survive a fresh distributed-module mount.
      for (const value of transfer ? ['rich_table', 'text', 'image'] : ['receipt', 'poster']) {
        await select.selectOption(value)
        await page.getByRole('button', { name: /^保存(?:配置|设置|并应用)?$/ }).click()
        await page.waitForFunction(() => window.saves.length === 1)
        const saved = await page.evaluate(() => window.saves[0])
        assert.equal(saved[field], value, `${name}: ${value} saved`)
        if (transfer) assert.equal(saved.message_style, undefined, 'transfer: do not add poster configuration')
        assert.deepEqual(saved.offline_preserved, { values: ['alpha', 'beta'], disabled: false },
          `${name}: existing unrelated nested configuration preserved`)
        await page.reload()
        select = await revealOutput(page, name)
        assert.equal(await select.inputValue(), value, `${name}: ${value} retained after browser reload`)
      }
      assert.deepEqual(await page.evaluate(() => window.errors), [], `${name}: Vue errors`)
      assert.deepEqual(await page.evaluate(() => window.toasts.filter(item => item.level === 'error')), [],
        `${name}: unexpected errors reported by production page`)
      assert.deepEqual(errors, [], `${name}: browser script errors`)
      assert.deepEqual(missing, [], `${name}: missing distributed assets`)
      console.log(`PASS ${name}: built Config, ${transfer ? 'original image/rich_table/text' : 'poster/receipt'} save and browser reload`)
    } catch (error) {
      failures.push({ name, error: error.stack || String(error),
        fixtureErrors: await page.evaluate(() => window.errors || []).catch(() => []),
        fixtureToasts: await page.evaluate(() => window.toasts || []).catch(() => []),
        browserErrors: errors, missingAssets: missing })
    } finally {
      await context.close()
    }
  }
  assert.deepEqual(blocked, [], 'Production configuration attempted external network requests')
  console.log(JSON.stringify({ checked: names.length, failures, blockedRequests: blocked.length }, null, 2))
  if (failures.length) process.exitCode = 1
} finally {
  await browser.close()
  await new Promise(resolve => server.close(resolve))
}

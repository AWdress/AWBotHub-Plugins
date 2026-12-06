// The offline runner serves the explicitly resolved standalone Vue module.
import * as Vue from '/__poster_fixture_deps__/vue.mjs'

const { createApp, h, markRaw, nextTick } = Vue
const allowed = new Set(['bomb_game', 'human_lottery', 'keyword_auto_reply', 'hhan_lottery',
  'quiz_game', 'red_packet_send', 'transfer', 'zhuque_lottery'])
const name = new URL(location.href).searchParams.get('plugin')
if (!allowed.has(name)) throw new Error('Unknown offline fixture plugin')
const storageKey = `poster-smoke:${name}`
window.errors = []
window.calls = []
window.saves = []
window.toasts = []
window.savedConfig = JSON.parse(sessionStorage.getItem(storageKey) || 'null') || {
  offline_preserved: { values: ['alpha', 'beta'], disabled: false },
}
const host = {
  pluginId: `${name}__offline`,
  token: 'offline-fixture-only',
  toast: Object.fromEntries(['success', 'error', 'warning', 'info'].map(level => [level,
    message => window.toasts.push({ level, message: String(message) })])),
  async getConfig() {
    window.calls.push({ operation: 'getConfig' })
    return structuredClone(window.savedConfig)
  },
  async saveConfig(config) {
    window.calls.push({ operation: 'saveConfig' })
    // The platform serializes submitted config as JSON. Vue may hand it nested
    // reactive proxies, which structuredClone (unlike JSON) cannot accept.
    window.savedConfig = JSON.parse(JSON.stringify(config))
    window.saves.push(JSON.parse(JSON.stringify(config)))
    sessionStorage.setItem(storageKey, JSON.stringify(config))
    return { ok: true }
  },
  async callApi(path, options = {}) {
    window.calls.push({ operation: 'callApi', path, options })
    if (options.method && options.method !== 'GET') throw new Error('Mutation forbidden in offline fixture')
    if (!['/chat_names', '/games', '/activities', '/history', '/sites', '/recent'].includes(path)) {
      throw new Error(`Unexpected offline API: ${path}`)
    }
    return { items: [], history: [], games: [], logs: [], ok: true }
  },
}

try {
  // Load exactly the distributed module federation entry, never source Vue.
  const entry = await import(`/api/plugins/${name}/fe/assets/remoteEntry.js`)
  entry.init({ vue: { [Vue.version]: { get: async () => () => Vue, scope: 'default' } } })
  const exported = (await entry.get('./Config'))()
  const component = markRaw(exported.default || exported)
  const app = createApp({ render: () => h(component, { pluginId: host.pluginId, host }) })
  app.config.errorHandler = error => window.errors.push(String(error.stack || error))
  app.mount('#app')
  await nextTick()
} catch (error) {
  window.errors.push(String(error.stack || error))
}
window.fixtureReady = true

// Real production federation module + local host UI, with all business calls mocked.
import * as Vue from 'vue'
import { createPluginHostUi } from '@platform/utils/pluginHostUi.js'
import PluginDialogHost from '@platform/components/ui/PluginDialogHost.vue'
import '@platform/styles/tokens.css'
import '@platform/styles/liquid-glass.css'
import '@platform/styles/dialogs.css'

const { createApp, h, ref, markRaw, nextTick } = Vue
const clone = value => JSON.parse(JSON.stringify(value))
const current = ref(null)
let host, hostUi
window.testErrors = []
window.testCalls = []
window.testSaved = null
window.confirm = () => { throw new Error('Unexpected native dialog') }
const app = createApp({ setup: () => () => [
  current.value && h(current.value, { pluginId: host.pluginId, host }), h(PluginDialogHost),
] })
app.config.errorHandler = error => window.testErrors.push(String(error.stack || error))
app.mount('#app')

window.mountPlugin = async (name, component = 'Config', saved = {}) => {
  if (name !== 'auto_subscribe' || component !== 'Config') throw new Error('Unexpected fixture target')
  current.value = null
  hostUi?.dispose()
  await nextTick()
  window.testCalls = []
  window.testSaved = null
  let disposed = false
  hostUi = createPluginHostUi({
    pluginId: 'auto_subscribe__test',
    requireCurrent: () => { if (disposed) throw new DOMException('Disposed', 'AbortError') },
  })
  const dispose = hostUi.dispose
  hostUi = { ...hostUi, dispose: () => { disposed = true; dispose() } }
  host = {
    pluginId: 'auto_subscribe__test', ui: hostUi.ui, confirm: hostUi.confirm, dialog: hostUi.dialog,
    toast: { success() {}, error() {}, warning() {}, info() {} },
    route: { path: '/', query: {} }, navigate: async () => {},
    async getConfig() { return clone(saved) },
    async saveConfig(value) { window.testSaved = clone(value); return { ok: true, values: clone(value) } },
    async revealSecret() { throw new Error('No real credentials in offline fixture') },
    async callApi(path, options = {}) {
      window.testCalls.push({ path, method: options.method || 'GET', body: options.body })
      if (options.method && options.method !== 'GET') throw new Error('Business writes forbidden')
      return { ok: true, items: [], countries: [], running: false, stats: {} }
    },
  }
  const entryPath = `/plugins_v2/${name}/frontend/dist/assets/remoteEntry.js`
  const entry = await import(/* @vite-ignore */ entryPath)
  entry.init({ vue: { [Vue.version]: { get: async () => () => Vue, scope: 'default' } } })
  const exported = (await entry.get('./Config'))()
  current.value = markRaw(exported.default || exported)
  await nextTick()
}
window.unmountPlugin = async () => { current.value = null; hostUi?.dispose(); await nextTick() }
window.fixtureReady = true

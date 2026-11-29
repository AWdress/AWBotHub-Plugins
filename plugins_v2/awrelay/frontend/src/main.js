import { createApp, h } from 'vue'
import Config from './Config.js'
const host = { getConfig: async () => ({}), saveConfig: async () => {}, callApi: async path => path === '/topics' ? { topics: [] } : {}, toast: { error: console.error, success: console.log } }
createApp({ render: () => h(Config, { pluginId: 'awrelay', host }) }).mount('#app')

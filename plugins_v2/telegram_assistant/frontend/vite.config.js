import relativeFederationEntry from '../../_frontend/federation-relative.js'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'

export default defineConfig({
  base: './',
  plugins: [relativeFederationEntry(),
    vue(),
    federation({
      name: 'awbotnest_telegram_assistant',
      filename: 'remoteEntry.js',
      exposes: {'./Config': './src/Config.vue', './Overview': './src/Overview.vue'},
      shared: {vue: {singleton: true, requiredVersion: false, generate: false}},
      format: 'esm',
    }),
  ],
  build: {target: 'esnext', minify: true, cssCodeSplit: true},
})

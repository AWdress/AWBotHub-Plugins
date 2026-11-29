import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import relativeFederationEntry from '../../_frontend/federation-relative.js'

export default defineConfig({
  base: './',
  plugins: [
    vue(),
    federation({
      name: 'awbotnest_remote_print',
      filename: 'remoteEntry.js',
      exposes: { './Config': './src/Config.vue', './Workspace': './src/Workspace.vue' },
      shared: { vue: { singleton: true, requiredVersion: false, generate: false } },
      format: 'esm',
    }),
    relativeFederationEntry(),
  ],
  build: { target: 'esnext', minify: true, cssCodeSplit: true },
})

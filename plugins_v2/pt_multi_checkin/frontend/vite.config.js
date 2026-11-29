import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import relativeFederationEntry from '../../_frontend/federation-relative.js'

export default defineConfig({
  base: './',
  plugins: [
    vue({ template: { compilerOptions: { comments: true } } }),
    federation({
      name: 'awbotnest_pt_multi_checkin',
      filename: 'remoteEntry.js',
      exposes: { './Config': './src/Config.vue', './Center': './src/Center.vue' },
      shared: { vue: { singleton: true, requiredVersion: false, generate: false } },
      format: 'esm',
    }),
    relativeFederationEntry(),
  ],
  build: { target: 'esnext', minify: false, cssCodeSplit: true, emptyOutDir: true },
  server: { port: 5014, cors: true },
})

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import relativeFederationEntry from '../../_frontend/federation-relative.js'

export default defineConfig({
  base: './',
  plugins: [
    vue({ template: { compilerOptions: { comments: true } } }),
    federation({
      name: 'awbothub_ai',
      filename: 'remoteEntry.js',
      exposes: { './Config': './src/Config.vue', './Overview': './src/Overview.vue' },
      shared: {
        vue: { singleton: true, requiredVersion: false, generate: false },
      },
      format: 'esm',
    }),
    relativeFederationEntry(),
  ],
  build: { target: 'esnext', minify: false, cssCodeSplit: true },
  server: { host: '127.0.0.1', port: 5017, cors: true },
})

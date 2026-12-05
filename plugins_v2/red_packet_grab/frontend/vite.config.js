import relativeFederationEntry from '../../_frontend/federation-relative.js'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'

export default defineConfig({
  base: './',
  plugins: [relativeFederationEntry(),
    vue(),
    federation({
      name: 'red_packet_grab_config',
      filename: 'remoteEntry.js',
      exposes: { './Config': './src/Config.vue' },
      shared: { vue: { singleton: true, requiredVersion: false, generate: false } },
      format: 'esm',
    }),
  ],
  build: { target: 'esnext', minify: true, cssCodeSplit: false },
})

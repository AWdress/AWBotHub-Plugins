import relativeFederationEntry from '../../_frontend/federation-relative.js'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'

// Resources resolve relative to the current plugin instance, including clones.
export default defineConfig({
  base: './',
  plugins: [relativeFederationEntry(),
    vue(),
    federation({
      name: 'awbotnest_awembypush',
      filename: 'remoteEntry.js',
      exposes: {
        './Config': './src/Config.vue',
      },
      shared: {
        vue: { singleton: true, requiredVersion: false, generate: false },
      },
      format: 'esm',
    }),
  ],
  build: {
    target: 'esnext',
    minify: false,
    cssCodeSplit: true,
  },
  server: { port: 5016, cors: true },
})

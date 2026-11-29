import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import relativeFederationEntry from '../../_frontend/federation-relative.js'

// 相对资源路径跟随宿主当前插件实例，主插件和命名分身共用同一份构建。
export default defineConfig({
  base: './',
  plugins: [
    vue({ template: { compilerOptions: { comments: true } } }),
    federation({
      name: 'awbotnest_red_packet_send',
      filename: 'remoteEntry.js',
      exposes: {
        './Config': './src/Config.vue',
        './Overview': './src/Overview.vue',
      },
      shared: {
        vue: { singleton: true, requiredVersion: false, generate: false },
      },
      format: 'esm',
    }),
    relativeFederationEntry(),
  ],
  build: {
    target: 'esnext',
    minify: false,
    cssCodeSplit: true,
  },
  server: { port: 5013, cors: true },
})

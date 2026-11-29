import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import federation from '@originjs/vite-plugin-federation'
import relativeFederationEntry from '../../_frontend/federation-relative.js'

// 插件前端 = 模块联邦「远程」。平台从 /api/plugins/auto_subscribe/fe/assets/remoteEntry.js
// 动态 import，取 exposes 的 './Config' 挂进配置弹窗。vue 声明 shared+generate:false，
// 复用平台那份 Vue，不重复打包。
// 资源跟随当前实例地址；构建兼容钩子修复 federation 的重复 assets 与 CSS 相对路径。
export default defineConfig({
  base: './',
  plugins: [
    vue(),
    federation({
      name: 'awbotnest_auto_subscribe',
      filename: 'remoteEntry.js',
      exposes: {
        './Config': './src/Config.vue',
        './Workspace': './src/Workspace.vue',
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
  server: { port: 5003, cors: true },
})

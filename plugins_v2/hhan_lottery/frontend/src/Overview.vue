<script setup>
import { computed } from 'vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
import LotteryPanel from './LotteryPanel.vue'
import ReadPanel from './ReadPanel.vue'

const props = defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
const views = [
  { path: '/', label: '消息管理', component: ReadPanel },
  { path: '/lottery', label: '幸运转盘', component: LotteryPanel },
]
const active = computed(() => views.find(item => item.path === (props.host.route?.path || '/')) || views[0])
async function navigate(path) {
  try { await props.host.navigate(path) }
  catch (error) { props.host.toast.error('切换页面失败：' + (error.message || error)) }
}
</script>

<template>
  <IosSettings>
    <section class="hhan-workspace">
      <!-- THESIS: task operations, not a settings-dialog wrapper. OWN-WORLD: existing iOS and host theme tokens. STORY: select a task, inspect progress, explicitly run or stop. FIRST VIEWPORT: title and two task tabs above the existing task panel. FORM: narrow Operate extension. FINISH: root batched visual review; no raster assets. -->
      <header><h1>憨憨小助手</h1><p>运行任务、查看进度与处理记录。登录凭据仍在插件配置中管理。</p></header>
      <nav aria-label="憨憨功能">
        <button v-for="item in views" :key="item.path" type="button" :aria-current="active.path === item.path ? 'page' : undefined" :class="{ active: active.path === item.path }" @click="navigate(item.path)">{{ item.label }}</button>
      </nav>
      <component :is="active.component" :key="active.path" :plugin-id="pluginId" :host="host" />
    </section>
  </IosSettings>
</template>

<style scoped>
.hhan-workspace { max-width: 1200px; min-width: 0; margin-inline: auto; padding: 8px 4px 28px; }
header { margin-bottom: 24px; }
h1 { margin: 0; font-size: 26px; line-height: 1.4; letter-spacing: -.025em; font-weight: 650; }
p { margin: 6px 0 0; max-width: 70ch; color: var(--ios-secondary); }
nav { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 24px; }
nav button { min-height: 44px; padding: 9px 16px; border: 1px solid var(--ios-line); border-radius: 12px; background: transparent; color: var(--ios-secondary); cursor: pointer; }
nav button.active { background: var(--ios-control); color: var(--ios-text); font-weight: 650; }
@media (max-width: 600px) { .hhan-workspace { padding-inline: 0; } h1 { font-size: 23px; } nav { display: grid; grid-template-columns: 1fr 1fr; } }
</style>


<script setup>
import Config from './Config.vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
</script>

<template>
  <IosSettings>
    <section class="operation-page">
      <!-- THESIS: existing business tools outside the settings dialog. OWN-WORLD: inherited iOS and host light/dark/transparent tokens. STORY: inspect records then explicitly act. FIRST VIEWPORT: title, concise context, existing full-width business panel. FORM: narrow code-led Operate extension; no new visual identity. FINISH: root batched visual review; no shipping raster assets. -->
      <header><h1>红包活动</h1><p>查看进行中活动、剩余份数和结算记录。创建红包仍在群里使用原命令。</p></header>
      <Config :plugin-id="pluginId" :host="host" operate />
    </section>
  </IosSettings>
</template>

<style scoped>
.operation-page { max-width: 1200px; min-width: 0; margin-inline: auto; padding: 8px 4px 28px; }
header { margin-bottom: 24px; }
h1 { margin: 0; font-size: 26px; line-height: 1.4; letter-spacing: -.025em; font-weight: 650; }
p { margin: 6px 0 0; max-width: 70ch; color: var(--ios-secondary); }
@media (max-width: 600px) { .operation-page { padding-inline: 0; } h1 { font-size: 23px; } }
</style>


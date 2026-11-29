<script setup>
import Config from './Config.vue'
defineProps({ pluginId: String, host: { type: Object, required: true } })
</script>
<template>
  <!-- THESIS: 论坛自动化的操作工作台，配置与日常操作分开。
  OWN-WORLD: 沿用 AWPulse 的 iOS 分组、系统字体与透明主题。
  STORY: 启动或停止任务，检查回复、帖子和运行日志。
  FIRST VIEWPORT: 工作台标题、操作分组和原生运行面板，执行按钮保持可见。
  FORM: 现有 Operate 面板的指定扩展，无新视觉世界。
  FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance -->
  <Config :plugin-id="pluginId" :host="host" workspace />
</template>

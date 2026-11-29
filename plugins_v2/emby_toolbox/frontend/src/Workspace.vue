<script setup>
// Operate extension: existing maintenance console, repair workflow and history.
// Preserves iOS controls, transparent host tokens and explicit write confirmation.
import Config from './Config.vue'
defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
</script>
<template><Config :plugin-id="pluginId" :host="host" workspace /></template>

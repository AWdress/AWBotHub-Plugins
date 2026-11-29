<script setup>
// Operate extension: start on file records/progress; account and rules stay separate.
// Reuses existing iOS lists, transparent theme and guarded task actions.
import Config from './Config.vue'
defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
</script>
<template><Config :plugin-id="pluginId" :host="host" workspace /></template>

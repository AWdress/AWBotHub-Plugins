<script setup>
// THESIS: Operate existing subscription results, not a settings-only landing.
// OWN-WORLD: Existing iOS grouped controls and host transparent theme tokens.
// STORY: Results first, subscriptions second, saved connection settings separate.
// FIRST VIEWPORT: Workbench heading, local navigation and existing history table.
// FORM: Narrow extension of the established configuration/operations surface.
import Config from './Config.vue'
defineProps({ pluginId: { type: String, required: true }, host: { type: Object, required: true } })
</script>
<template><Config :plugin-id="pluginId" :host="host" workspace /></template>

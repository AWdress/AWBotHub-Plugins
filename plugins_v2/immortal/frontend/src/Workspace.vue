<script setup>
// Operate extension: full-width built-in resource management, not an external page.
// Existing bridge permissions, iOS shell and host transparency remain unchanged.
import Config from './Config.vue'
defineProps({ host: { type: Object, required: true } })
</script>
<template><Config :host="host" workspace /></template>

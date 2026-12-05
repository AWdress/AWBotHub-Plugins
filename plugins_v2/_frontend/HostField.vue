<script setup>
import { computed } from 'vue'
const props = defineProps({
  host: { type: Object, required: true }, spec: { type: Object, required: true },
  name: { type: String, required: true }, value: { default: undefined },
  error: { type: String, default: '' },
})
defineEmits(['update'])
const control = computed(() => props.host.ui?.FieldInput)
</script>

<template>
  <component v-if="control" :is="control" :name="name" :spec="spec" :value="value" :error="error" @update="$emit('update', $event)" />
  <slot v-else />
</template>

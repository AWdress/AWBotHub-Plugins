<script setup>
import GuardCenter from './GuardCenter.vue'
import IosSettings from '../../../_frontend/IosSettings.vue'
defineProps({host: {type: Object, required: true}})
</script>

<template>
  <IosSettings>
    <GuardCenter :host="host" />
  </IosSettings>
</template>

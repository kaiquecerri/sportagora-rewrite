<script setup lang="ts">
defineProps<{ message: string }>()
</script>

<template>
  <p role="alert" class="rounded-xl border border-danger-line bg-danger-bg px-3 py-2 text-sm font-medium text-danger">
    {{ message }}
  </p>
</template>

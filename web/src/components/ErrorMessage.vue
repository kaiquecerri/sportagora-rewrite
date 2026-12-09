<script setup lang="ts">
defineProps<{ message: string }>()
</script>

<template>
  <p role="alert" class="rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-sm font-medium text-red-800">
    {{ message }}
  </p>
</template>

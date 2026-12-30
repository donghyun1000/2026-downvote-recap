<script setup>
// 엄지 표시. 추천은 위, 비추천은 아래
defineProps({ down: Boolean, big: Boolean })
</script>

<template>
  <span class="thumb" :class="{ down, big }" aria-hidden="true">
    <svg viewBox="0 0 24 24"><path d="M2 10.5h3.6v10H2zM7 20.2V10.6L11.2 2c1.5 0 2.6 1.1 2.6 2.6V9h5.7c1.4 0 2.4 1.2 2.2 2.6l-1.2 7.2c-.2 1-1 1.7-2.1 1.7H8.6c-.6 0-1.1-.1-1.6-.3z" /></svg>
  </span>
</template>

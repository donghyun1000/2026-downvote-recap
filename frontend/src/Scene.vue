<script setup>
// 메인 화면 뒤에 까는 그림. 유리 카드에 비치는 커다란 엄지 두 개
const PATH = 'M2 10.5h3.6v10H2zM7 20.2V10.6L11.2 2c1.5 0 2.6 1.1 2.6 2.6V9h5.7c1.4 0 2.4 1.2 2.2 2.6l-1.2 7.2c-.2 1-1 1.7-2.1 1.7H8.6c-.6 0-1.1-.1-1.6-.3z'
</script>

<template>
  <div class="scene" aria-hidden="true">
    <svg class="up" viewBox="0 0 24 24"><defs><linearGradient id="up" x2="0" y2="1"><stop stop-color="#66c0f4" /><stop offset="1" stop-color="#1f5f8f" /></linearGradient></defs><path :d="PATH" fill="url(#up)" /></svg>
    <svg class="down" viewBox="0 0 24 24"><defs><linearGradient id="down" x2="0" y2="1"><stop stop-color="#f08a5a" /><stop offset="1" stop-color="#8f3a1c" /></linearGradient></defs><path :d="PATH" fill="url(#down)" /></svg>
  </div>
</template>

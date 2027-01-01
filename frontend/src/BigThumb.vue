<script setup>
// 메인의 커다란 엄지. 추천 비율만큼 아래부터 파랗게 찬다
import { computed } from 'vue'
import Count from './Count.vue'
import { pct } from './format'

const props = defineProps({ value: Number })

const HAND = 'M2 10.5h3.6v10H2zM7 20.2V10.6L11.2 2c1.5 0 2.6 1.1 2.6 2.6V9h5.7c1.4 0 2.4 1.2 2.2 2.6l-1.2 7.2c-.2 1-1 1.7-2.1 1.7H8.6c-.6 0-1.1-.1-1.6-.3z'
// 엄지 넓이의 0, 5, 10 … 100%가 차는 높이. 위가 좁아서, 높이를 비율대로 자르면 실제보다 덜 찬 것처럼 보인다
const LEVELS = [20.5, 19.77, 19.12, 18.45, 17.8, 17.15, 16.5, 15.88, 15.22, 14.6, 13.97, 13.35, 12.72, 12.1, 11.47, 10.88, 10.2, 9.38, 7.9, 5.6, 2]
const level = computed(() => {
  const i = Math.min(19, Math.floor(props.value / 5))
  return LEVELS[i] + (LEVELS[i + 1] - LEVELS[i]) * (props.value / 5 - i)
})
</script>

<template>
  <p class="big-thumb">
    <svg viewBox="1.5 1.5 21 19.5" aria-hidden="true">
      <clipPath id="hand"><path :d="HAND" /></clipPath>
      <path class="empty-hand" :d="HAND" />
      <g clip-path="url(#hand)"><rect class="level" x="0" y="0" width="24" height="24" :style="{ transform: `translateY(${level}px)` }" /></g>
    </svg>
    <span><b><Count :value="value" :show="pct" /></b>추천</span>
  </p>
</template>

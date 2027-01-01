<script setup>
// 추천 비율을 동그란 고리로. 가운데에 엄지와 숫자를 넣는다
import Count from './Count.vue'
import { pct, whole } from './format'
import Thumb from './Thumb.vue'

defineProps({ value: Number, big: Boolean })
</script>

<template>
  <span class="ring" :class="{ big }">
    <svg viewBox="0 0 72 72" aria-hidden="true">
      <circle cx="36" cy="36" r="32" />
      <circle class="arc" cx="36" cy="36" r="32" pathLength="100" :stroke-dasharray="`${value} 100`" />
    </svg>
    <span class="hidden">추천 비율 </span><Thumb /><b><Count :value="value" :show="big ? pct : whole" /></b>
  </span>
</template>

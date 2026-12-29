<script setup>
// 이름, 막대, 비율, 건수를 한 줄로. .rates 목록 안에 넣는다
import { ci, num, pct } from './format'
import RateBar from './RateBar.vue'

defineProps({ stat: Object, count: Number, max: Number, bad: Boolean, mark: Number, few: Boolean })
</script>

<template>
  <li class="rate" :class="{ bad }">
    <span class="name"><slot /></span>
    <strong class="value">{{ pct(stat.rate) }}</strong>
    <RateBar :stat="stat" :max="max" :bad="bad" :mark="mark" />
    <small>{{ num(count) }}건, 95% 구간 {{ ci(stat) }} <span v-if="few" class="tag">참고만</span><slot name="more" /></small>
  </li>
</template>

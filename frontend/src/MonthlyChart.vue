<script setup>
import { computed } from 'vue'
import { ci, num, pct } from './format'
import PlotBox from './PlotBox.vue'

const props = defineProps({ months: Array, min: Number })

const H = 280
const M = { top: 14, bottom: 48, left: 46 }
const LABEL = 58 // 달 이름과 건수가 겹치지 않는 폭

const name = (m) => `${Number(m.month.slice(5))}월`
const step = (w) => (w - M.left) / props.months.length
const x = (i, w) => M.left + step(w) * (i + 0.5)
const pick = (px, w) => Math.floor((px - M.left) / step(w))
const y = (v) => M.top + (1 - v / 100) * (H - M.top - M.bottom)
const every = (w) => Math.ceil(LABEL / step(w))
const path = (w) => props.months.map((m, i) => (m.rate === null ? '' : `${i && props.months[i - 1].rate !== null ? 'L' : 'M'}${x(i, w)},${y(m.rate)}`)).join('')

const tips = computed(() => props.months.map((m) => ({
  title: name(m) + (m.small ? ' (참고만)' : ''),
  groups: [{ head: '추천', rows: [{ name: '추천 비율', color: 'var(--good-bar)', stat: m, count: `${num(m.total)}건` }] }],
})))
</script>

<template>
  <PlotBox v-slot="{ width: w, at }" label="월별 추천 비율" :height="H" :tips="tips" :x="x" :pick="pick" :gap="24" :tip-top="(w) => (w >= 640 ? 8 : H - 2)">
    <rect v-if="at !== null" class="hover" :x="x(at, w) - step(w) / 2" y="0" :width="step(w)" :height="H" />
    <g v-for="v in [0, 25, 50, 75, 100]" :key="v">
      <line class="grid" :x1="M.left" :x2="w" :y1="y(v)" :y2="y(v)" />
      <text class="axis" :x="M.left - 8" :y="y(v) + 4" text-anchor="end">{{ v }}%</text>
    </g>
    <path class="line" :d="path(w)" stroke="var(--good-bar)" stroke-width="2" />
    <g v-for="(m, i) in months" :key="m.month">
      <template v-if="m.rate !== null">
        <line :x1="x(i, w)" :x2="x(i, w)" :y1="y(m.low)" :y2="y(m.high)" stroke="var(--good-bar)" stroke-width="2" opacity="0.85" />
        <circle class="dot" :class="{ few: m.small }" :cx="x(i, w)" :cy="y(m.rate)" r="5" fill="var(--good-bar)" />
      </template>
      <template v-if="i % every(w) === 0">
        <text :x="x(i, w)" :y="H - 26" text-anchor="middle">{{ name(m) }}</text>
        <text class="axis" :x="x(i, w)" :y="H - 8" text-anchor="middle">{{ num(m.total) }}건</text>
      </template>
    </g>
  </PlotBox>
  <p class="note">세로선은 95% 신뢰구간이에요. 속이 빈 점은 리뷰가 {{ min }}건보다 적어 참고만 하는 달이에요.</p>

  <details>
    <summary>표로 보기</summary>
    <table class="data">
      <caption>월별 추천 비율, 95% 신뢰구간, 리뷰 수</caption>
      <thead><tr><th scope="col">달</th><th scope="col">추천 비율</th><th scope="col">95% 신뢰구간</th><th scope="col">리뷰 수</th></tr></thead>
      <tbody>
        <tr v-for="m in months" :key="m.month">
          <th scope="row">{{ name(m) }}</th><td>{{ pct(m.rate) }}</td><td>{{ ci(m) }}</td><td>{{ num(m.total) }}건</td>
        </tr>
      </tbody>
    </table>
  </details>
</template>

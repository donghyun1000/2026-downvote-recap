<script setup>
import { computed } from 'vue'
import { ci, pct, span } from './format'
import PlotBox from './PlotBox.vue'

const props = defineProps({ change: Object, periods: Array })

const H = 44
const GAP = 2
const TEXT = {
  more: { name: '두 불만을 쓴 리뷰가 늘어남', measure: '두 불만을 쓴 비율', color: 'var(--ko)', ink: '#fff' },
  without: { name: '두 불만이 없는 리뷰의 추천 비율이 떨어짐', measure: '추천 비율', color: 'var(--ko-2)', ink: 'var(--ink)' },
  within: { name: '두 불만을 쓴 리뷰의 추천 비율이 더 떨어짐', measure: '추천 비율', color: 'var(--ko-3)', ink: 'var(--ink)' },
}
const when = computed(() => ['from', 'to'].map((key) => span(props.periods.find((p) => p.name === props.change[key]))))
const parts = computed(() => props.change.parts.map((p) => ({ ...p, ...TEXT[p.code], size: Math.abs(p.points) })))
const sum = computed(() => parts.value.reduce((n, p) => n + p.size, 0))
const starts = computed(() => parts.value.map((_, i) => parts.value.slice(0, i).reduce((n, p) => n + p.size, 0)))

const left = (i, w) => (starts.value[i] / sum.value) * w
const size = (i, w) => (parts.value[i].size / sum.value) * w
const x = (i, w) => left(i, w) + size(i, w) / 2
const pick = (px, w) => starts.value.findLastIndex((s) => (s / sum.value) * w <= px)
const count = (s) => `${s.count}/${s.total}건`

const tips = computed(() => parts.value.map((p) => ({
  title: `${p.name}: ${p.size.toFixed(1)}%p`,
  groups: [{ head: p.measure, rows: [p.before, p.after].map((s, i) => ({ name: when.value[i], stat: s, count: count(s) })) }],
})))
</script>

<template>
  <ul class="parts">
    <li v-for="p in parts" :key="p.code">
      <i :style="{ background: p.color }"></i>
      <span>{{ p.name }}<small>{{ p.measure }} {{ pct(p.before.rate) }} → {{ pct(p.after.rate) }}</small></span>
      <b>{{ p.size.toFixed(1) }}%p<small>{{ Math.round(p.percent) }}%</small></b>
    </li>
  </ul>

  <PlotBox v-slot="{ width: w, at }" label="떨어진 추천 비율을 세 부분으로 나눈 막대" :height="H" :tips="tips" :x="x" :pick="pick" :tip-top="() => H + 8">
    <g v-for="(p, i) in parts" :key="p.code">
      <rect :x="left(i, w)" y="0" :width="Math.max(1, size(i, w) - (i < parts.length - 1 ? GAP : 0))" :height="H" rx="3" :fill="p.color" />
      <rect v-if="at === i" :x="left(i, w)" :y="H - 5" :width="Math.max(1, size(i, w) - (i < parts.length - 1 ? GAP : 0))" height="5" fill="var(--ink)" />
      <text v-if="size(i, w) > 70" class="inside" :x="left(i, w) + 12" :y="H / 2 + 5" :style="{ fill: p.ink }">{{ p.size.toFixed(1) }}%p</text>
    </g>
  </PlotBox>

  <details>
    <summary>표로 보기</summary>
    <table class="data">
      <caption>한국어 추천 비율이 떨어진 폭을 나눈 값 (작은 글자는 건수와 95% 신뢰구간)</caption>
      <thead>
        <tr><th scope="col">부분</th><th scope="col">몫</th><th v-for="t in when" :key="t" scope="col">{{ t }}</th></tr>
      </thead>
      <tbody>
        <tr v-for="p in parts" :key="p.code">
          <th scope="row">{{ p.name }}<small>오른쪽 두 칸은 {{ p.measure }}</small></th>
          <td>{{ p.size.toFixed(1) }}%p<small>{{ p.percent.toFixed(1) }}%</small></td>
          <td v-for="(s, i) in [p.before, p.after]" :key="i">{{ pct(s.rate) }}<small>{{ count(s) }}</small><small>{{ ci(s) }}</small></td>
        </tr>
      </tbody>
    </table>
  </details>
</template>

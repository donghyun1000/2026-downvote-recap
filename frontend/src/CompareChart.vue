<script setup>
import { computed } from 'vue'
import { LANGUAGES, ci, num, pct, span, whole } from './format'
import PlotBox from './PlotBox.vue'

const props = defineProps({ languages: Array, periods: Array, code: String })

const H = 340
const M = { top: 12, bottom: 50, left: 46 }
const SHIFT = 17

const stat = (language, i, key) => language.periods[i].attributes.find((a) => a.code === props.code)[key]
const all = computed(() => props.languages.map((l) => ({ ...l, ...LANGUAGES[l.language] })))
// 불만을 바꿔도 세로축은 그대로 둔다. 그래야 불만끼리 크기를 비교할 수 있다
const top = computed(() => Math.ceil(Math.max(...props.languages.flatMap((l) => l.periods.flatMap((p) => p.attributes.map((a) => a.mentioned.high)))) / 10) * 10)
const ticks = computed(() => Array.from({ length: top.value / 10 + 1 }, (_, i) => i * 10))

const step = (w) => (w - M.left) / props.periods.length
const x = (i, w) => M.left + step(w) * (i + 0.5)
const pick = (px, w) => Math.floor((px - M.left) / step(w))
const y = (v) => M.top + (1 - v / top.value) * (H - M.top - M.bottom)

const rows = (i, key) => all.value.map((l) => {
  const s = stat(l, i, key)
  return { name: l.name, color: l.color, stat: s, count: `${s.count}/${s.total}건` }
})
const tips = computed(() => props.periods.map((p, i) => ({
  title: `${p.name} (${span(p)})`,
  groups: [{ head: '이 불만을 씀', rows: rows(i, 'mentioned') }, { head: '그중 추천', rows: rows(i, 'recommended') }],
})))
</script>

<template>
  <ul class="legend">
    <li v-for="l in all" :key="l.language">
      <svg width="12" height="18" aria-hidden="true"><line x1="6" x2="6" y1="1" y2="17" :stroke="l.color" stroke-width="2" /><circle cx="6" cy="9" r="5" :fill="l.color" /></svg>
      {{ l.name }} {{ num(l.total) }}건{{ l.language === 'english' ? ' (표본)' : '' }}
    </li>
    <li>세로선은 95% 신뢰구간</li>
  </ul>

  <PlotBox v-slot="{ width: w, at }" label="기간별로 이 불만을 쓴 리뷰의 비율" :height="H" :tips="tips" :x="x" :pick="pick" :gap="SHIFT + 24" :tip-top="(w) => (w >= 640 ? 8 : H - 2)">
    <rect v-if="at !== null" class="hover" :x="x(at, w) - step(w) / 2" y="0" :width="step(w)" :height="H" />
    <g v-for="v in ticks" :key="v">
      <line class="grid" :x1="M.left" :x2="w" :y1="y(v)" :y2="y(v)" />
      <text class="axis" :x="M.left - 8" :y="y(v) + 4" text-anchor="end">{{ v }}%</text>
    </g>
    <g v-for="(p, i) in periods" :key="p.name">
      <text class="tick" :x="x(i, w)" :y="H - 28" text-anchor="middle">{{ p.name }}</text>
      <text class="axis" :x="x(i, w)" :y="H - 10" text-anchor="middle">{{ span(p) }}</text>
      <g v-for="(l, k) in all" :key="l.language" :transform="`translate(${x(i, w) + (k ? SHIFT : -SHIFT)} 0)`">
        <line :y1="y(stat(l, i, 'mentioned').low)" :y2="y(stat(l, i, 'mentioned').high)" :stroke="l.color" stroke-width="2" />
        <circle :cy="y(stat(l, i, 'mentioned').rate)" r="6" :fill="l.color" />
        <text class="value" :y="y(stat(l, i, 'mentioned').high) - 7" text-anchor="middle">{{ whole(stat(l, i, 'mentioned').rate) }}</text>
      </g>
    </g>
  </PlotBox>

  <details>
    <summary>표로 보기</summary>
    <table class="data">
      <caption>이 불만을 쓴 리뷰의 비율과, 그 리뷰의 추천 비율 (작은 글자는 건수와 95% 신뢰구간)</caption>
      <thead>
        <tr><th scope="col">기간</th><th scope="col">언어</th><th scope="col">이 불만을 씀</th><th scope="col">그중 추천</th></tr>
      </thead>
      <tbody v-for="(p, i) in periods" :key="p.name">
        <tr v-for="(l, k) in all" :key="l.language">
          <th v-if="!k" scope="rowgroup" :rowspan="all.length">{{ p.name }}<small>{{ span(p) }}</small></th>
          <th scope="row">{{ l.name }}</th>
          <td v-for="key in ['mentioned', 'recommended']" :key="key">
            {{ pct(stat(l, i, key).rate) }}<small>{{ stat(l, i, key).count }}/{{ stat(l, i, key).total }}건</small><small>{{ ci(stat(l, i, key)) }}</small>
          </td>
        </tr>
      </tbody>
    </table>
  </details>
</template>

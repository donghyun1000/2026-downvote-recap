<script setup>
import { computed, ref } from 'vue'
import { LANGUAGES, ci, day, num, pct, whole } from './format'
import PlotBox from './PlotBox.vue'

const props = defineProps({ daily: Array, events: Array })

const CHART_LAST = '2026-05-25' // 26일부터는 한국어가 하루 25건 이하라 크게 흔들려서 그리지 않는다
const TABLE_LAST = '2026-05-31'
const NAMES = { release: '출시', news: '첫 보도', notice: '사과문' } // 이 세 사건만 표시한다
const H = 380
const M = { top: 36, bottom: 30, left: 46 }
const ORDER = ['koreana', 'english', 'schinese', 'japanese']

const on = ref([...ORDER])
const lines = computed(() =>
  ORDER.map((code) => {
    const all = props.daily.find((d) => d.language === code).days.filter((d) => d.date <= TABLE_LAST)
    return { code, ...LANGUAGES[code], all, days: all.filter((d) => d.date <= CHART_LAST) }
  }),
)
const shown = computed(() => lines.value.filter((l) => on.value.includes(l.code)))
const dates = computed(() => lines.value[0].days.map((d) => d.date))
const korean = computed(() => lines.value[0].days)
const low = computed(() => korean.value.reduce((a, b) => (b.rate < a.rate ? b : a)))
const marks = computed(() => props.events.filter((e) => NAMES[e.kind]).map((e) => ({ name: NAMES[e.kind], date: e.date, i: dates.value.indexOf(e.date) })))

const wide = (w) => w >= 640
const right = (w) => (wide(w) ? 92 : 14)
const x = (i, w) => M.left + (i / (dates.value.length - 1)) * (w - M.left - right(w))
const pick = (px, w) => Math.round(((px - M.left) / (w - M.left - right(w))) * (dates.value.length - 1))
const y = (v) => M.top + (1 - v / 100) * (H - M.top - M.bottom)
const path = (days, w) => days.map((d, i) => (d.rate === null ? '' : `${i && days[i - 1].rate !== null ? 'L' : 'M'}${x(i, w)},${y(d.rate)}`)).join('')
const band = (days, w) => {
  const seen = days.map((d, i) => [d, i]).filter(([d]) => d.rate !== null)
  return `M${seen.map(([d, i]) => `${x(i, w)},${y(d.high)}`).join('L')}L${seen.reverse().map(([d, i]) => `${x(i, w)},${y(d.low)}`).join('L')}Z`
}
/** 선 끝의 언어 이름. 가까우면 17px씩 벌린다 */
const ends = computed(() => {
  const list = shown.value.map((l) => ({ ...l, y: y(l.days.at(-1).rate ?? 0) })).sort((a, b) => a.y - b.y)
  list.forEach((l, i) => { if (i) l.y = Math.max(l.y, list[i - 1].y + 17) })
  return list
})

const tips = computed(() =>
  dates.value.map((date, i) => {
    const event = marks.value.find((m) => m.date === date)
    return {
      title: day(date) + (event ? ` ${event.name}` : ''),
      groups: [{ head: '추천', rows: shown.value.map((l) => ({ name: l.name, color: l.color, dash: l.dash, stat: l.days[i], count: `${num(l.days[i].total)}건` })) }],
    }
  }),
)
</script>

<template>
  <fieldset class="choices">
    <legend class="hidden">표시할 언어</legend>
    <label v-for="l in lines" :key="l.code">
      <input v-model="on" type="checkbox" :value="l.code" />
      <svg width="22" height="10" aria-hidden="true"><line x1="2" x2="20" y1="5" y2="5" :stroke="l.color" stroke-width="3" stroke-linecap="round" :stroke-dasharray="l.dash" /></svg>
      {{ l.name }}
    </label>
  </fieldset>

  <PlotBox v-slot="{ width: w, at }" label="언어별 하루 추천 비율" :height="H" :tips="tips" :x="x" :pick="pick" :tip-top="() => y(21)">
    <g v-for="v in [0, 25, 50, 75, 100]" :key="v">
      <line class="grid" :x1="M.left" :x2="w - right(w)" :y1="y(v)" :y2="y(v)" />
      <text class="axis" :x="M.left - 8" :y="y(v) + 4" text-anchor="end">{{ v }}%</text>
    </g>
    <template v-for="(d, i) in dates" :key="d">
      <text v-if="i % (wide(w) ? 1 : 2) === 0" class="axis" :x="x(i, w)" :y="H - 8" text-anchor="middle">{{ day(d) }}</text>
    </template>
    <g v-for="m in marks" :key="m.name">
      <line class="event" :x1="x(m.i, w)" :x2="x(m.i, w)" :y1="24" :y2="y(0)" />
      <text class="event-name" :x="x(m.i, w)" y="17" text-anchor="middle">{{ m.name }}</text>
    </g>

    <path v-if="on.includes('koreana')" class="band" :d="band(korean, w)" />
    <path v-for="l in [...shown].reverse()" :key="l.code" class="line" :d="path(l.days, w)" :stroke="l.color" :stroke-width="l.code === 'koreana' ? 3 : 2" :stroke-dasharray="l.dash" />
    <template v-if="on.includes('koreana')">
      <text class="value" :x="x(0, w) + 8" :y="y(korean[0].rate) + 20">{{ whole(korean[0].rate) }}</text>
      <circle class="dot" :cx="x(dates.indexOf(low.date), w)" :cy="y(low.rate)" r="5" fill="var(--ko)" />
      <circle class="dot" :cx="x(0, w)" :cy="y(korean[0].rate)" r="5" fill="var(--ko)" />
      <text class="value" :x="x(dates.indexOf(low.date), w) - 10" :y="y(low.rate) + 18" text-anchor="end">{{ whole(low.rate) }}</text>
    </template>
    <template v-if="wide(w)">
      <text v-for="l in ends" :key="l.code" class="end" :class="{ strong: l.code === 'koreana' }" :x="w - right(w) + 10" :y="l.y + 5">{{ l.name }}</text>
    </template>

    <g v-if="at !== null">
      <line class="cursor" :x1="x(at, w)" :x2="x(at, w)" :y1="M.top" :y2="y(0)" />
      <template v-for="l in shown" :key="l.code">
        <circle v-if="l.days[at].rate !== null" class="dot" :cx="x(at, w)" :cy="y(l.days[at].rate)" r="5" :fill="l.color" />
      </template>
    </g>
  </PlotBox>

  <details>
    <summary>표로 보기</summary>
    <table class="data">
      <caption>하루 추천 비율, 95% 신뢰구간, 리뷰 수</caption>
      <thead>
        <tr><th scope="col">날짜</th><th v-for="l in lines" :key="l.code" scope="col">{{ l.name }}</th></tr>
      </thead>
      <tbody>
        <tr v-for="(d, i) in lines[0].all" :key="d.date">
          <th scope="row">{{ day(d.date) }}</th>
          <td v-for="l in lines" :key="l.code">{{ pct(l.all[i].rate) }}<small>{{ ci(l.all[i]) }}</small><small>{{ num(l.all[i].total) }}건</small></td>
        </tr>
      </tbody>
    </table>
  </details>
</template>

<script setup>
// 세 그래프가 함께 쓰는 틀. 마우스, 터치, 화살표 키로 칸을 고르면 값 상자를 보여 준다
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ci, pct } from './format'

const props = defineProps({
  label: String,
  height: Number,
  tips: Array, // 칸마다 { title, groups: [{ head, rows: [{ name, color, dash, stat, count }] }] }
  x: Function, // (칸, 폭) → 값 상자를 붙일 가로 위치
  pick: Function, // (가로 위치, 폭) → 칸
  tipTop: Function, // (폭) → 값 상자의 세로 위치
  gap: { type: Number, default: 14 }, // 고른 칸과 값 상자 사이
})
const TIP = 300
const box = ref(null)
const width = ref(0) // 실제 폭으로 그린다. SVG를 줄이면 휴대폰에서 글자도 작아진다
const scale = ref(1) // 큰 모니터에서는 글자 크기만큼 그래프도 키운다
const at = ref(null)
let observer

onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    scale.value = parseFloat(getComputedStyle(document.documentElement).fontSize) / 16
    width.value = entry.contentRect.width / scale.value
  })
  observer.observe(box.value)
})
onUnmounted(() => observer.disconnect())

const clamp = (i) => Math.min(props.tips.length - 1, Math.max(0, i))
const tip = computed(() => props.tips[at.value])
const place = computed(() => {
  const w = Math.min(TIP, width.value)
  const x = props.x(at.value, width.value)
  const left = x + props.gap + w <= width.value ? x + props.gap : x - props.gap - w >= 0 ? x - props.gap - w : Math.min(width.value - w, Math.max(0, x - w / 2))
  return { left: `${left * scale.value}px`, top: `${props.tipTop(width.value) * scale.value}px`, width: `${w * scale.value}px` }
})
const spoken = computed(() => {
  const t = props.tips[at.value ?? 0]
  const rows = t.groups.flatMap((g) => [g.head, ...g.rows.map((r) => `${r.name} ${pct(r.stat.rate)}, ${r.count}, 95% 신뢰구간 ${ci(r.stat)}`)])
  return [t.title, ...rows].join('. ')
})

function point(e) {
  at.value = clamp(props.pick((e.clientX - box.value.getBoundingClientRect().left) / scale.value, width.value))
}
function leave(e) {
  if (e.pointerType === 'mouse') at.value = null // 손가락을 떼도 값은 남긴다
}
function press(e) {
  const last = props.tips.length - 1
  const from = at.value
  const to = { ArrowRight: from === null ? 0 : from + 1, ArrowUp: from === null ? 0 : from + 1, ArrowLeft: from === null ? last : from - 1, ArrowDown: from === null ? last : from - 1, Home: 0, End: last }[e.key]
  if (e.key === 'Escape') at.value = null
  if (to === undefined) return
  e.preventDefault()
  at.value = clamp(to)
}
</script>

<template>
  <div
    ref="box" class="plot" tabindex="0" role="slider" :aria-label="`${label}. 화살표 키로 값 보기`" aria-valuemin="1"
    :aria-valuemax="tips.length" :aria-valuenow="(at ?? 0) + 1" :aria-valuetext="spoken" :style="{ height: `${height * scale}px` }"
    @pointermove="point" @pointerdown="point" @pointerleave="leave" @keydown="press" @focus="at ??= 0" @blur="at = null"
  >
    <svg v-if="width" :width="width * scale" :height="height * scale" :viewBox="`0 0 ${width} ${height}`" aria-hidden="true"><slot :width="width" :at="at" /></svg>
    <div v-if="tip" class="tip" :style="place" aria-hidden="true">
      <p class="tip-title">{{ tip.title }}</p>
      <table v-for="g in tip.groups" :key="g.head">
        <thead>
          <tr><th>{{ g.head }}</th><th>비율</th><th>건수</th><th>95% 구간</th></tr>
        </thead>
        <tbody>
          <tr v-for="r in g.rows" :key="r.name">
            <th>
              <svg v-if="r.color" width="14" height="10"><line x1="1" x2="13" y1="5" y2="5" :stroke="r.color" stroke-width="3" stroke-linecap="round" :stroke-dasharray="r.dash" /></svg>
              {{ r.name }}
            </th>
            <td><strong>{{ pct(r.stat.rate) }}</strong></td>
            <td>{{ r.count }}</td>
            <td>{{ ci(r.stat) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

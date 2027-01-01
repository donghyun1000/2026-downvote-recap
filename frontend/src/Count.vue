<script setup>
// 0에서 차오르는 숫자. 화면 읽기 프로그램에는 처음부터 마지막 값을 알려 준다
import { onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps({ value: Number, show: Function })
const TIME = 700
const now = ref(props.value)
let frame, timer

function run(from) {
  cancelAnimationFrame(frame)
  clearTimeout(timer)
  if (document.hidden || matchMedia('(prefers-reduced-motion: reduce)').matches) return (now.value = props.value)
  const start = performance.now()
  const step = (t) => {
    const p = Math.min(1, Math.max(0, (t - start) / TIME))
    now.value = from + (props.value - from) * (1 - (1 - p) ** 3)
    if (p < 1) frame = requestAnimationFrame(step)
  }
  now.value = from
  frame = requestAnimationFrame(step)
  timer = setTimeout(() => (now.value = props.value), TIME + 300) // 화면이 가려져 멈춰도 마지막 값은 맞게
}
run(0)
watch(() => props.value, () => run(now.value))
onBeforeUnmount(() => { cancelAnimationFrame(frame); clearTimeout(timer) })
</script>

<template><span aria-hidden="true">{{ show(now) }}</span><span class="hidden">{{ show(value) }}</span></template>

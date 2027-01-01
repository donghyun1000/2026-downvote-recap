<script setup>
// 비율 막대와 95% 신뢰구간. 값은 옆에 글자로도 적으므로 화면 읽기 프로그램에는 숨긴다
const props = defineProps({
  stat: Object,
  max: { type: Number, default: 100 }, // 막대 오른쪽 끝의 비율. 100보다 작으면 홈을 그리지 않는다. 홈이 있으면 끝이 100%로 보인다
  bad: Boolean, // 불만이면 주황, 아니면 추천이라 파랑
  plain: Boolean, // 신뢰구간을 그리지 않는다
  mark: Number, // 비교할 비율. 세로선으로 그린다
})
const at = (v) => `${(v / props.max) * 100}%`
</script>

<template>
  <span class="bar" :class="{ bad, free: max < 100 }" aria-hidden="true">
    <template v-if="stat.rate !== null">
      <span v-if="stat.rate > 0" class="fill" :style="{ width: at(stat.rate) }"></span>
      <span v-if="!plain" class="range" :style="{ left: at(stat.low), width: at(stat.high - stat.low) }"></span>
    </template>
    <span v-if="mark !== undefined" class="mark" :style="{ left: at(mark) }"></span>
  </span>
</template>

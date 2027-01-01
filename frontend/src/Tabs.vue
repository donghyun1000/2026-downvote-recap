<script setup>
// 고른 칸 표시가 옆으로 미끄러지는 단추 묶음
defineProps({ modelValue: String, options: Array, label: String })
defineEmits(['update:modelValue'])
</script>

<template>
  <div class="views" role="group" :aria-label="label" :style="{ '--n': options.length, '--at': options.indexOf(modelValue) }">
    <button v-for="v in options" :key="v" type="button" :aria-pressed="v === modelValue" @click="$emit('update:modelValue', v)">{{ v }}</button>
  </div>
</template>

<script setup>
// 이름을 쳐서 게임 하나를 고르는 칸. 게임이 수백 개라서 선택창 대신 쓴다
import { ref, useId, watch } from 'vue'

const props = defineProps({ modelValue: String, games: Object, label: String }) // games: { appid: 이름 }
const emit = defineEmits(['update:modelValue'])

const id = useId()
const text = ref('')
watch(() => props.modelValue, (appid) => (text.value = props.games[appid] ?? ''), { immediate: true })
function change() {
  const found = Object.entries(props.games).find(([, name]) => name === text.value)
  if (found || !text.value) emit('update:modelValue', found?.[0] ?? '')
}
</script>

<template>
  <input v-model="text" type="search" :list="id" :placeholder="label" :aria-label="label" autocomplete="off" @input="change" @blur="text = games[modelValue] ?? ''" />
  <datalist :id="id"><option v-for="(name, appid) in games" :key="appid" :value="name" /></datalist>
</template>

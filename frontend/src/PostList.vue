<script setup>
import { ref, watch } from 'vue'
import { user } from './auth'
import { remove } from './posts'
import Thumb from './Thumb.vue'

const props = defineProps({ list: Array, games: Object, step: { type: Number, default: 12 } }) // games가 있으면 게임 이름도 보여 준다
const shown = ref(props.step)
watch(() => props.games && props.list.length, () => (shown.value = Math.max(props.step, Math.min(shown.value, props.list.length))))
const when = (at) => new Date(at).toLocaleString('ko-KR', { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' })
</script>

<template>
  <TransitionGroup tag="ul" name="move" class="posts">
    <li v-for="(p, i) in list.slice(0, shown)" :key="p.id" class="post rise" :style="{ '--i': i % step }">
      <Thumb :down="!p.up" big />
      <div class="card bubble">
        <p class="post-head">
          <span class="hidden">{{ p.up ? '추천' : '비추천' }}</span>
          <RouterLink v-if="games" :to="`/games/${p.appid}`">{{ games[p.appid] }}</RouterLink>
          <span v-if="p.reason" class="tag">{{ p.reason }}</span>
          <span v-if="p.sample" class="tag quiet">예시</span>
        </p>
        <p class="post-text">{{ p.text }}</p>
        <small>{{ p.name }}, {{ when(p.at) }}</small>
      </div>
      <button v-if="!p.sample && user?.name === p.name" type="button" class="button" aria-label="내 글 지우기" @click="remove(p.id)">지우기</button>
    </li>
  </TransitionGroup>
  <button v-if="list.length > shown" type="button" class="button more" @click="shown += step">더 보기</button>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { compared, negatives, num, pct, weakNames } from '../format'
import Pick from '../Pick.vue'
import Ring from '../Ring.vue'
import Thumb from '../Thumb.vue'

const { genre } = defineProps({ genre: Object })
const STEP = 24 // 한 번에 보여 줄 게임 수

const SORTS = {
  '': ['리뷰 많은 순', (a, b) => b.total - a.total],
  few: ['리뷰 적은 순', (a, b) => a.total - b.total],
  high: ['추천 비율 높은 순', (a, b) => b.rate - a.rate],
  low: ['추천 비율 낮은 순', (a, b) => a.rate - b.rate],
}
const FILTERS = [
  { key: 'kind', name: '모든 종류', of: (g) => g.kind, options: genre.kinds.map((k) => k.name) },
  { key: 'early', name: '앞서 해보기 전체', of: (g) => (g.early_access ? '예' : '아니요'), options: ['예', '아니요'], label: (o) => (o === '예' ? '앞서 해보기' : '정식 출시') },
]

// 고른 값은 주소에 둔다. 상세 화면에서 뒤로 와도 그대로다
const route = useRoute()
const router = useRouter()
const query = computed(() => route.query)
const set = (key, value) => router.replace({ query: { ...route.query, [key]: value || undefined } })

const plain = (text) => text.toLowerCase().replace(/[\s:,.'’®™-]/g, '') // 띄어쓰기와 기호가 달라도 찾는다
const found = computed(() => genre.games
  .filter((g) => plain(g.name).includes(plain(query.value.q ?? '')) && FILTERS.every((f) => !query.value[f.key] || f.of(g) === query.value[f.key]))
  .sort((a, b) => (SORTS[query.value.sort] ?? SORTS[''])[1](a.recommended, b.recommended)))
const shown = ref(STEP)
watch(found, () => (shown.value = STEP))
const weak = weakNames(genre)
const kinds = Object.fromEntries(genre.kinds.map((k) => [k.name, k]))
// 같은 종류보다 유독 많은 불만. 없으면 가장 많은 불만
const cards = computed(() => found.value.slice(0, shown.value).map((g) => {
  const list = compared(g, kinds[g.kind], weak)
  return { ...g, main: list.find((c) => c.odd) ?? list[0] }
}))
</script>

<template>
  <div class="page-head">
    <h1>게임 <small role="status">{{ num(found.length) }}개</small></h1>
    <form class="filters" aria-label="찾기와 정렬" @submit.prevent>
      <input type="search" :value="query.q" placeholder="게임 이름" aria-label="게임 이름으로 찾기" @input="set('q', $event.target.value)" />
      <Pick v-for="f in FILTERS" :key="f.key" :model-value="query[f.key] ?? ''" :label="f.name" :options="[['', f.name], ...f.options.map((o) => [o, f.label ? f.label(o) : o])]" @update:model-value="set(f.key, $event)" />
      <Pick :model-value="query.sort ?? ''" label="정렬" :options="Object.entries(SORTS).map(([key, [label]]) => [key, label])" @update:model-value="set('sort', $event)" />
    </form>
  </div>
  <p class="note">주황 칸은 같은 종류보다 유독 많은 불만, 회색 칸은 가장 많은 불만</p>

  <TransitionGroup v-if="found.length" tag="ul" name="move" class="games">
    <li v-for="(g, i) in cards" :key="g.appid" class="card game" :style="{ '--i': i % STEP % 10 }">
      <h2><RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink><small>{{ g.kind }}</small><small>리뷰 {{ num(g.recommended.total) }}건</small></h2>
      <Ring :value="g.recommended.rate" />
      <p v-if="g.few" class="most"><Thumb down class="dim" /><span>비추천 {{ num(negatives(g)) }}건</span></p>
      <p v-else class="most" :class="{ hot: g.main.odd }"><Thumb down /><span><span class="hidden">{{ g.main.odd ? '유독 많은 불만' : '가장 많은 불만' }}</span>{{ g.main.name }}</span><b>{{ pct(g.main.against.rate) }}</b></p>
    </li>
  </TransitionGroup>
  <div v-else class="empty" style="margin-top: 1rem">
    <p>조건에 맞는 게임이 없어요.</p>
    <button type="button" class="button" @click="router.replace({ query: {} })">조건 지우기</button>
  </div>
  <button v-if="found.length > shown" type="button" class="button more" @click="shown += STEP">더 보기</button>
</template>

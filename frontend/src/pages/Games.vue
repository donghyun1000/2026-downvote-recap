<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ci, fewGames, num, pct } from '../format'
import RateBar from '../RateBar.vue'

const { genre } = defineProps({ genre: Object })

const SORTS = {
  '': ['리뷰 많은 순', (a, b) => b.total - a.total],
  few: ['리뷰 적은 순', (a, b) => a.total - b.total],
  high: ['추천 비율 높은 순', (a, b) => b.rate - a.rate],
  low: ['추천 비율 낮은 순', (a, b) => a.rate - b.rate],
}
const FILTERS = [
  { key: 'kind', name: '종류', of: (g) => g.kind, options: genre.kinds.map((k) => k.name) },
  { key: 'early', name: '앞서 해보기', of: (g) => (g.early_access ? '예' : '아니요'), options: ['예', '아니요'] },
  { key: 'korean', name: '한국어 지원', of: (g) => g.korean, options: [...new Set(genre.games.map((g) => g.korean))].sort() },
]

// 고른 값은 주소에 둔다. 상세 화면에서 뒤로 와도 그대로다
const route = useRoute()
const router = useRouter()
const query = computed(() => route.query)
const set = (key, value) => router.replace({ query: { ...route.query, [key]: value || undefined } })

const found = computed(() => genre.games
  .filter((g) => FILTERS.every((f) => !query.value[f.key] || f.of(g) === query.value[f.key]))
  .sort((a, b) => (SORTS[query.value.sort] ?? SORTS[''])[1](a.recommended, b.recommended)))
const kind = computed(() => genre.kinds.find((k) => k.name === query.value.kind))
</script>

<template>
  <h1>게임 목록</h1>
  <p class="lead">2026년에 처음 나온 생존 게임 {{ genre.games.length }}개예요. 게임 이름을 누르면 월별 흐름과 불만 순위를 볼 수 있어요.</p>

  <div class="stack">
    <form class="card filters" aria-label="거르기와 정렬" @submit.prevent>
      <label v-for="f in FILTERS" :key="f.key">{{ f.name }}
        <select :value="query[f.key] ?? ''" @change="set(f.key, $event.target.value)">
          <option value="">전체</option>
          <option v-for="o in f.options" :key="o">{{ o }}</option>
        </select>
      </label>
      <label>정렬
        <select :value="query.sort ?? ''" @change="set('sort', $event.target.value)">
          <option v-for="([label], key) in SORTS" :key="key" :value="key">{{ label }}</option>
        </select>
      </label>
    </form>

    <section>
      <div class="found">
        <h2 role="status">게임 {{ found.length }}개</h2>
        <p v-if="kind" class="note">{{ kind.name }} 전체 {{ kind.games }}개의 평균 추천 비율 {{ pct(kind.recommended.rate) }}, 95% 구간 {{ ci(kind.recommended) }}<template v-if="fewGames(kind)">. 게임 수가 적어서 게임 하나에 따라 값이 크게 달라져요.</template> <span v-if="kind.small" class="tag">참고만</span></p>
      </div>
      <template v-if="found.length">
        <div class="game head" aria-hidden="true"><span>게임</span><span>리뷰 수</span><span>추천 비율</span></div>
        <ul class="games">
          <li v-for="g in found" :key="g.appid" class="game">
            <div class="who">
              <RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink>
              <div class="tags">
                <span class="tag">{{ g.kind }}</span><span class="tag">{{ g.early_access ? '앞서 해보기' : '정식 출시' }}</span><span class="tag">한국어 {{ g.korean }}</span>
                <small class="desk">처음 나온 날 {{ g.released }}</small>
              </div>
            </div>
            <span><span class="hidden">리뷰 수 </span>{{ num(g.recommended.total) }}건</span>
            <div class="rate-of"><span class="hidden">추천 비율 </span><span v-if="g.recommended.small" class="tag">참고만</span> <b>{{ pct(g.recommended.rate) }}</b><RateBar :stat="g.recommended" /></div>
          </li>
        </ul>
      </template>
      <div v-else style="margin-top: 16px">
        <p>조건에 맞는 게임이 없어요.</p>
        <button type="button" class="button" style="margin-top: 16px" @click="router.replace({ query: {} })">조건 지우기</button>
      </div>
    </section>
  </div>
</template>

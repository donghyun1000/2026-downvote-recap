<script setup>
// 메인: 왼쪽에 결론, 오른쪽에 근거(게임마다 다른 불만)
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { compared, num, pct, times, weakNames } from '../format'
import Pick from '../Pick.vue'
import '../home.css'

const { genre } = defineProps({ genre: Object })
const SHOWN = 6 // 보여 줄 게임 수. home.css의 목록 높이와 같이 바꾼다

const { overall } = genre
const weak = weakNames(genre)
const kinds = Object.fromEntries(genre.kinds.map((k) => [k.name, k]))
// 같은 종류보다 유독 많은 불만이 있는 게임만, 리뷰가 많은 순
const all = genre.games.map((g) => ({ ...g, odd: compared(g, kinds[g.kind], weak).find((c) => c.odd) })).filter((g) => g.odd)
  .sort((a, b) => b.recommended.total - a.recommended.total)
const options = [['', '모든 종류'], ...genre.kinds.filter((k) => all.some((g) => g.kind === k.name)).map((k) => [k.name, k.name])]

// 고른 종류는 주소에 둔다. 상세 화면에서 뒤로 와도 그대로다
const route = useRoute()
const router = useRouter()
const kind = computed(() => (options.some(([value]) => value === route.query.kind) ? route.query.kind : ''))
const games = computed(() => all.filter((g) => !kind.value || g.kind === kind.value).slice(0, SHOWN))
</script>

<template>
  <div class="home">
    <section class="say">
      <h1>고쳐야 할 것은 <br />게임마다 다릅니다</h1>
      <p>2026년에 나온 Steam 게임 {{ num(overall.games) }}개의 한국어 리뷰 {{ num(overall.recommended.total) }}건에서, 같은 종류의 게임보다 유독 많은 불만을 찾았습니다.</p>
      <RouterLink class="button strong" to="/dashboard">종류별로 비교하기</RouterLink>
    </section>

    <section class="proof">
      <div class="list-head">
        <h2>같은 종류보다 유독 많은 불만</h2>
        <Pick :model-value="kind" label="게임 종류" :options="options" @update:model-value="router.replace({ query: { kind: $event || undefined } })" />
      </div>
      <ul class="key">
        <li><i class="this"></i>이 게임</li>
        <li><i class="mean"></i>같은 종류 평균</li>
      </ul>
      <ol :key="kind">
        <li v-for="(g, i) in games" :key="g.appid" class="rise" :style="{ '--i': i }">
          <RouterLink :to="`/games/${g.appid}`">
            <span class="title"><span translate="no">{{ g.name }}</span><small v-if="!kind">{{ g.kind }}</small></span>
            <b>{{ g.odd.name }}</b>
            <span class="share"><strong>{{ pct(g.odd.against.rate) }}</strong><small>평균 {{ pct(g.odd.average) }}의 {{ times(g.odd.against.rate, g.odd.average) }}</small></span>
            <span class="line-bar" :style="{ '--rate': `${g.odd.against.rate}%`, '--average': `${g.odd.average}%` }" aria-hidden="true"></span>
          </RouterLink>
        </li>
      </ol>
      <p class="note">비율은 그 게임의 전체 리뷰 중 그 불만을 쓰고 비추천한 리뷰의 비율이에요. 불만은 AI 모델로 나눴어요. <RouterLink to="/method">계산 방법과 정확도</RouterLink> <RouterLink to="/games">게임 {{ num(genre.games.length) }}개 모두 보기</RouterLink></p>
    </section>
  </div>
</template>

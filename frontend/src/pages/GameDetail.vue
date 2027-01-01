<script setup>
import { computed } from 'vue'
import { ci, compared, negatives, num, pct, weakNames } from '../format'
import MonthlyChart from '../MonthlyChart.vue'
import PostList from '../PostList.vue'
import { posts } from '../posts'
import RateBar from '../RateBar.vue'
import Ring from '../Ring.vue'
import NotFound from './NotFound.vue'

const props = defineProps({ genre: Object, appid: String })

const CASE = 1962700 // 사례 분석을 한 서브노티카 2
const game = computed(() => props.genre.games.find((g) => String(g.appid) === props.appid))
const kind = computed(() => props.genre.kinds.find((k) => k.name === game.value.kind))
const weak = weakNames(props.genre)
const complaints = computed(() => compared(game.value, kind.value, weak))
const odd = computed(() => complaints.value.find((c) => c.odd))
const shown = computed(() => complaints.value.filter((c) => !weak.includes(c.name)))
const max = computed(() => Math.max(10, ...shown.value.flatMap((c) => [c.against.rate, c.average])))
const talk = computed(() => posts.value.filter((p) => String(p.appid) === props.appid))
</script>

<template>
  <NotFound v-if="!game" />
  <template v-else>
    <RouterLink class="back" to="/games">게임 목록</RouterLink>
    <div class="page-head">
      <h1>{{ game.name }}</h1>
      <p class="tags">
        <span class="tag">{{ game.kind }}</span><span class="tag">{{ game.early_access ? '앞서 해보기' : '정식 출시' }}</span>
      </p>
      <a class="button" :href="`https://store.steampowered.com/app/${game.appid}/`">Steam에서 보기</a>
    </div>

    <div class="detail">
      <section class="card score">
        <h2 class="hidden">추천 비율</h2>
        <Ring :value="game.recommended.rate" big />
        <p>리뷰 {{ num(game.recommended.total) }}건<small>{{ kind.name }}</small><small>평균 {{ pct(kind.recommended.rate) }}</small></p>
        <RouterLink v-if="game.appid === CASE" class="button" to="/case">5월 논란 사례 분석</RouterLink>
      </section>

      <div class="main">
        <section class="card">
          <h2>비추천 리뷰에 적힌 불만 <span v-if="game.few" class="tag">참고만</span></h2>
          <ol class="likes bad">
            <li v-for="(c, i) in shown" :key="c.name" class="rise" :style="{ '--i': i }">
              <span class="name">{{ c.name }} <span v-if="c.odd" class="tag hot">유독 많음</span></span>
              <RateBar :stat="c.against" :max="max" bad plain :mark="c.average" /><b>{{ pct(c.against.rate) }}</b>
            </li>
          </ol>
          <p class="note">
            전체 리뷰 중 그 불만을 쓰고 비추천한 비율. 세로선은 {{ kind.name }} {{ kind.games }}개 평균.
            <template v-if="!odd && !game.few && !kind.small">평균보다 유독 많은 불만은 없어요.</template>
            <template v-if="game.few">분류한 비추천이 {{ game.read }}건뿐이라 순위가 쉽게 바뀌어요.</template>
            <template v-else-if="game.read >= genre.per_game && negatives(game) > game.read">비추천 {{ num(negatives(game)) }}건 중 {{ game.read }}건을 무작위로 골라 어림했어요.</template>
          </p>
          <details>
            <summary>건수와 95% 구간</summary>
            <table class="data">
              <thead><tr><th scope="col">불만</th><th scope="col">비율</th><th scope="col">95% 구간</th><th scope="col">분류한 비추천</th></tr></thead>
              <tbody>
                <tr v-for="c in complaints" :key="c.name">
                  <th scope="row">{{ c.name }} <span v-if="weak.includes(c.name)" class="tag">참고만</span></th><td>{{ pct(c.against.rate) }}</td><td>{{ ci(c.against) }}</td><td>{{ game.read }}건 중 {{ c.against.found }}건</td>
                </tr>
              </tbody>
            </table>
          </details>
        </section>
        <section class="card">
          <h2>월별 추천 비율</h2>
          <MonthlyChart :months="game.months" :min="genre.min_reviews" />
        </section>
      </div>

      <section class="talk">
        <div class="list-head"><h2>의견 {{ talk.length }}개</h2><RouterLink class="button" :to="{ path: '/community', query: { game: game.appid } }">의견 쓰기</RouterLink></div>
        <PostList v-if="talk.length" :list="talk" :step="3" />
        <p v-else class="empty">첫 의견을 남겨 보세요.</p>
      </section>
    </div>
  </template>
</template>

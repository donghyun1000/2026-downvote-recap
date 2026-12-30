<script setup>
import { computed } from 'vue'
import { ci, fewGames, num, pct, ranked, weakNames } from '../format'
import MonthlyChart from '../MonthlyChart.vue'
import RateRow from '../RateRow.vue'
import NotFound from './NotFound.vue'

const props = defineProps({ genre: Object, appid: String })

const CASE = 1962700 // 사례 분석을 한 서브노티카 2
const game = computed(() => props.genre.games.find((g) => String(g.appid) === props.appid))
const kind = computed(() => props.genre.kinds.find((k) => k.name === game.value.kind))
const weak = weakNames(props.genre)
const complaints = computed(() => ranked(game.value.complaints, 'against', weak)
  .map((c) => ({ ...c, average: kind.value.complaints.find((k) => k.name === c.name).against.rate })))
const max = computed(() => Math.ceil(Math.max(...complaints.value.flatMap((c) => [c.against.high, c.average])) / 10) * 10)
</script>

<template>
  <NotFound v-if="!game" />
  <template v-else>
    <RouterLink class="back" to="/games">게임 목록으로</RouterLink>
    <h1>{{ game.name }}</h1>

    <div class="detail">
      <section class="card info">
        <dl class="facts">
          <dt>종류</dt><dd>{{ game.kind }}</dd>
          <dt>처음 나온 날</dt><dd>{{ game.released }}</dd>
          <dt>앞서 해보기</dt><dd>{{ game.early_access ? '예' : '아니요' }}</dd>
          <dt>한국어 지원</dt><dd>{{ game.korean }}</dd>
          <dt>추천 비율</dt>
          <dd>
            <span class="big">{{ pct(game.recommended.rate) }}</span> <span v-if="game.recommended.small" class="tag">참고만</span>
            <small>한국어 리뷰 {{ num(game.recommended.total) }}건, 95% 구간 {{ ci(game.recommended) }}</small>
          </dd>
        </dl>
        <ul class="rates">
          <RateRow :stat="kind.recommended" :count="kind.recommended.total" :few="kind.small">{{ kind.name }} {{ kind.games }}개 평균</RateRow>
          <RateRow :stat="genre.overall.recommended" :count="genre.overall.recommended.total">전체 {{ genre.overall.games }}개 평균</RateRow>
        </ul>
        <p v-if="game.appid === CASE" style="margin-top: 16px"><RouterLink to="/case">5월 논란을 다룬 사례 분석 보기</RouterLink></p>
        <a class="button" :href="`https://store.steampowered.com/app/${game.appid}/`">Steam에서 보기</a>
      </section>

      <div class="main">
        <section class="card">
          <h2>월별 추천 비율</h2>
          <MonthlyChart :months="game.months" :min="genre.min_reviews" />
        </section>
        <section class="card">
          <h2>불만 순위 <span v-if="genre.sample" class="tag">예시</span></h2>
          <p class="note">
            전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율이에요. 세로선은 {{ kind.name }} {{ kind.games }}개의 평균이고, 이 게임도 들어 있어요. <template v-if="fewGames(kind)">게임 수가 적어서 평균이 크게 흔들릴 수 있어요. </template><span v-if="kind.small" class="tag">평균은 참고만</span>
          </p>
          <p v-if="weak.length" class="note" style="margin-top: 8px">분류 정확도가 낮은 불만({{ weak.join(', ') }})은 '참고만'을 붙여 맨 아래에 뒀어요.</p>
          <ol class="rates wide">
            <RateRow v-for="c in complaints" :key="c.name" :stat="c.against" :count="c.against.count" :max="max" bad :mark="c.average" :few="c.against.small">
              {{ c.name }} <span v-if="weak.includes(c.name)" class="tag">참고만</span>
              <template #more><br />같은 종류 평균 {{ pct(c.average) }}</template>
            </RateRow>
          </ol>
        </section>
      </div>

      <div class="slots">
        <section class="empty">
          <h2>주요 불만 요약</h2>
          <p>아직 비어 있어요. 이 게임에서 많이 나온 불만을 짧게 정리할게요.</p>
        </section>
        <section class="empty">
          <h2>의견</h2>
          <p>아직 비어 있어요. 사이트를 공개한 뒤 이 게임에 대한 의견을 남길 수 있어요.</p>
        </section>
      </div>
    </div>
  </template>
</template>

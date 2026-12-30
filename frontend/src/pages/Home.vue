<script setup>
import { ci, fewGames, num, pct, ranked, weakNames, whole } from '../format'
import RateBar from '../RateBar.vue'
import RateRow from '../RateRow.vue'

const { genre } = defineProps({ genre: Object })

const { overall } = genre
const total = overall.recommended.total
const weak = weakNames(genre)
const top = ranked(overall.complaints, 'against', weak).slice(0, 5)
const most = Object.fromEntries(genre.kinds.map((k) => [k.name, ranked(k.complaints, 'against', weak)[0]]))
const max = Math.ceil(Math.max(...top.map((c) => c.against.high)) / 5) * 5
const biggest = genre.games.reduce((a, b) => (b.recommended.total > a.recommended.total ? b : a))
const definition = Object.fromEntries(genre.categories.map((c) => [c.name, c.definition]))
</script>

<template>
  <h1>2026년 생존 게임에서 한국 유저가 비추천하는 이유는 무엇이고, 게임 종류마다 어떻게 다를까?</h1>
  <p class="lead">2026년에 Steam에 나온 생존 게임의 한국어 리뷰를 모아, 리뷰에 적힌 불만을 {{ genre.categories.length }}가지로 나눠 비교해요.</p>

  <div class="stack">
    <section class="card">
      <h2 class="hidden">모은 데이터</h2>
      <dl class="totals">
        <div><dt>게임</dt><dd>{{ overall.games }}개</dd></div>
        <div><dt>한국어 리뷰</dt><dd>{{ num(total) }}건</dd></div>
        <div class="last"><dt>추천 비율</dt><dd class="good">{{ pct(overall.recommended.rate) }}</dd><small>게임별 비율의 평균, 95% 구간 {{ ci(overall.recommended) }}</small></div>
      </dl>
      <p class="note" style="margin-top: 16px">{{ biggest.name }}가 전체 리뷰의 {{ whole((biggest.recommended.total / total) * 100) }}라서, 리뷰를 합치지 않고 게임별 비율을 평균 냈어요.</p>
    </section>

    <section class="card">
      <h2>먼저 고칠 불만 Top 5 <span v-if="genre.sample" class="tag">예시</span></h2>
      <p class="note">비추천 리뷰에 많이 나온 순서예요. 비율은 전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율이에요. <template v-if="weak.length">분류 정확도가 낮은 불만({{ weak.join(', ') }})은 뺐어요.</template><template v-else>'기타'는 뺐어요.</template></p>
      <ol class="rates wide long">
        <RateRow v-for="c in top" :key="c.name" :stat="c.against" :count="c.against.count" :max="max" bad :few="c.against.count < genre.min_reviews">
          {{ c.name }}<small>{{ definition[c.name] }}</small>
        </RateRow>
      </ol>
      <p style="margin-top: 32px"><RouterLink to="/dashboard">대시보드에서 모든 불만 보기</RouterLink></p>
    </section>

    <section style="margin-top: 16px">
      <h2>게임 종류별로 보기</h2>
      <ul class="kinds">
        <li v-for="k in genre.kinds" :key="k.name">
          <RouterLink class="card" :to="{ path: '/games', query: { kind: k.name } }">
            <h3>{{ k.name }} <span v-if="k.small" class="tag">참고만</span></h3>
            <small>게임 {{ k.games }}개, 리뷰 {{ num(k.recommended.total) }}건</small>
            <span>추천 비율 <b class="good">{{ pct(k.recommended.rate) }}</b></span>
            <RateBar :stat="k.recommended" />
            <span>많이 나온 불만 <span v-if="genre.sample" class="tag">예시</span><br /><b>{{ most[k.name].name }}</b> <b class="bad">{{ pct(most[k.name].against.rate) }}</b></span>
            <small v-if="fewGames(k)">게임 수가 적어서 게임 하나에 따라 값이 크게 달라져요.</small>
            <span class="go">게임 {{ k.games }}개 보기</span>
          </RouterLink>
        </li>
      </ul>
      <p class="note" style="margin-top: 16px">'많이 나온 불만'의 비율도 그 불만을 쓰고 비추천한 리뷰의 비율이에요. '참고만'은 게임이 2개뿐이거나 리뷰가 {{ genre.min_reviews }}건보다 적어서 값이 크게 흔들릴 수 있다는 뜻이에요.</p>
    </section>
  </div>
</template>

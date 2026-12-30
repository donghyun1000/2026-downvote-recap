<script setup>
import { num, pct, ranked, weakNames } from '../format'
import Count from '../Count.vue'
import RateBar from '../RateBar.vue'
import Ring from '../Ring.vue'
import Thumb from '../Thumb.vue'

const { genre } = defineProps({ genre: Object })

const { overall } = genre
const weak = weakNames(genre)
const top = ranked(overall.complaints, 'against', weak).slice(0, 5)
const kinds = genre.kinds.map((k) => {
  const tops = ranked(k.complaints, 'against', weak).slice(0, 3)
  const [most] = tops
  // 평균의 절반 넘게 게임 하나에서 나왔으면 그 게임 이름을 같이 적는다
  const rates = genre.games.filter((g) => g.kind === k.name).map((g) => ({ name: g.name, rate: g.complaints.find((c) => c.name === most.name).against.rate }))
  const first = rates.reduce((a, b) => (b.rate > a.rate ? b : a))
  return { ...k, tops, one: rates.length > 2 && first.rate > rates.reduce((sum, r) => sum + r.rate, 0) / 2 ? first.name : '' }
})
</script>

<template>
  <div class="stage">
    <section class="hero glass">
    <div>
      <h1>더 나은 게임은<br />비추천에서 시작됩니다</h1>
      <p>2026년 생존 게임, 한국 유저는 왜 비추천했을까?</p>
    </div>
    <dl class="totals">
      <div><dt>게임</dt><dd><Count :value="overall.games" :show="(v) => `${Math.round(v)}개`" /></dd></div>
      <div><dt>한국어 리뷰</dt><dd><Count :value="overall.recommended.total" :show="(v) => `${num(Math.round(v))}건`" /></dd></div>
    </dl>
    <Ring :value="overall.recommended.rate" big />
  </section>

    <section class="card glass first">
      <h2>먼저 고칠 불만 Top 5 <span v-if="genre.sample" class="tag">예시</span></h2>
      <ol class="top5">
        <li v-for="(c, i) in top" :key="c.name" class="rise" :style="{ '--i': i }">
          <RouterLink :to="{ path: '/dashboard', query: { name: c.name } }">
            <Thumb down big />
            <span class="name">{{ c.name }}</span>
            <strong>{{ pct(c.against.rate) }}</strong>
            <RateBar :stat="c.against" :max="top[0].against.rate" bad plain />
          </RouterLink>
        </li>
      </ol>
      <p class="note">전체 리뷰 중 그 불만을 쓰고 비추천한 비율</p>
    </section>

    <section>
      <h2 class="hidden">게임 종류별로 보기</h2>
      <ul class="kinds">
        <li v-for="(k, i) in kinds" :key="k.name" class="rise" :style="{ '--i': i + 2 }">
          <RouterLink class="card glass" :to="{ path: '/games', query: { kind: k.name } }">
            <h3>{{ k.name }}<small>게임 {{ k.games }}개<template v-if="k.small">, 참고만</template></small><small v-if="k.one">대부분 {{ k.one }}</small></h3>
            <Ring :value="k.recommended.rate" />
            <div class="tops">
              <p v-for="c in k.tops" :key="c.name" class="most"><Thumb down /><span>{{ c.name }}</span><b>{{ pct(c.against.rate) }}</b></p>
            </div>
          </RouterLink>
        </li>
      </ul>
    </section>
  </div>
</template>

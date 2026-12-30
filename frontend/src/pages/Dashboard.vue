<script setup>
import { computed, ref, shallowRef } from 'vue'
import { fewGames, num, pct, ranked, soft, weakNames } from '../format'
import RateRow from '../RateRow.vue'

const { genre } = defineProps({ genre: Object })

const of = (group, name) => group.complaints.find((c) => c.name === name)
const weak = weakNames(genre)
const few = genre.kinds.filter(fewGames).map((k) => k.name)
const rows = ranked(genre.overall.complaints, 'against', weak)
const worst = ranked(genre.overall.complaints, 'recommended', [], true)
const top = Math.max(...genre.kinds.flatMap((k) => k.complaints.map((c) => c.against.rate)))
// 칸을 바꿔도 막대의 기준은 그대로 둔다. 그래야 칸끼리 비교할 수 있다
const max = Math.ceil(Math.max(...genre.games.flatMap((g) => g.complaints.map((c) => c.against.high))) / 10) * 10
/** 색은 최대 60%까지만 진하게. 글자를 늘 희게 둘 수 있다 */
const shade = (rate) => ({ background: `color-mix(in srgb, var(--bad) ${((rate / top) * 60).toFixed(1)}%, var(--card))` })

// 처음에는 가장 많이 나온 불만에서 비율이 가장 높은 종류를 보여 준다
const name = ref(rows[0].name)
const kind = shallowRef(genre.kinds.reduce((a, b) => (of(b, name.value).against.rate > of(a, name.value).against.rate ? b : a)))
const picked = computed(() => of(kind.value, name.value).against)
const games = computed(() => genre.games.filter((g) => g.kind === kind.value.name)
  .map((g) => ({ ...g, stat: of(g, name.value).against })).sort((a, b) => b.stat.rate - a.stat.rate))

const panel = ref(null)
function choose(k, n) {
  kind.value = k
  name.value = n
  const box = panel.value.getBoundingClientRect()
  if (box.top > window.innerHeight - 160) panel.value.scrollIntoView({ block: 'start' }) // 좁은 화면에서는 결과가 표 아래에 있다
}
</script>

<template>
  <h1>불만 대시보드</h1>
  <p class="lead">게임 종류마다 어떤 불만이 많은지, 그 불만을 쓴 사람은 게임을 추천했는지 보여 줘요.</p>

  <div class="stack">
    <div class="split">
      <section class="card">
        <h2>게임 종류별 불만 비율 <span v-if="genre.sample" class="tag">예시</span></h2>
        <p class="note">칸을 누르면 게임별 비율이 나와요. 비율은 전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율이고, 게임별 비율을 평균 냈어요. 건수는 그런 리뷰의 합계예요.</p>
        <table class="heat">
          <caption class="hidden">불만 범주와 게임 종류별로 그 불만을 쓰고 비추천한 리뷰의 비율과 건수</caption>
          <colgroup><col /><col v-for="k in genre.kinds" :key="k.name" /></colgroup>
          <thead>
            <tr>
              <th scope="col"><span class="hidden">불만</span></th>
              <th v-for="k in genre.kinds" :key="k.name" scope="col">{{ soft(k.name) }}<small>게임 {{ k.games }}개</small><span v-if="k.small" class="tag">참고만</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rows" :key="r.name">
              <th scope="row">{{ soft(r.name) }} <span v-if="weak.includes(r.name)" class="tag">참고만</span><small>전체 {{ pct(r.against.rate) }}</small></th>
              <td v-for="k in genre.kinds" :key="k.name">
                <button
                  type="button" :style="shade(of(k, r.name).against.rate)" :aria-pressed="k === kind && r.name === name"
                  :aria-label="`${r.name}, ${k.name} ${pct(of(k, r.name).against.rate)}, ${num(of(k, r.name).against.count)}건`" @click="choose(k, r.name)"
                >{{ pct(of(k, r.name).against.rate) }}<small>{{ num(of(k, r.name).against.count) }}건</small></button>
              </td>
            </tr>
          </tbody>
        </table>
        <p class="scale" aria-hidden="true">0%<i v-for="n in 5" :key="n" :style="shade((top * n) / 5)"></i>{{ pct(top) }}</p>
        <p v-if="weak.length" class="note" style="margin-top: 16px">맨 아래에 '참고만'을 붙인 불만은 분류 정확도가 낮아서 순위에 넣지 않았어요. <RouterLink to="/method">분류 정확도 보기</RouterLink></p>
        <p v-if="few.length" class="note" style="margin-top: 8px">게임이 적은 종류({{ few.join(', ') }})는 게임 하나에 따라 값이 크게 달라져요.</p>
      </section>

      <section ref="panel" class="card side">
        <h2 aria-live="polite">{{ kind.name }}의 {{ name }} 불만 <span v-if="genre.sample" class="tag">예시</span></h2>
        <p class="note">게임 {{ kind.games }}개 평균 {{ pct(picked.rate) }}. 세로선이 평균이에요. <span v-if="kind.small || weak.includes(name)" class="tag">참고만</span></p>
        <ul class="rates">
          <RateRow v-for="g in games" :key="g.appid" :stat="g.stat" :count="g.stat.count" :max="max" bad :mark="picked.rate" :few="g.stat.small">
            <RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink>
          </RateRow>
        </ul>
      </section>
    </div>

    <section class="card">
      <h2>불만별로 그 불만을 쓴 리뷰의 추천 비율 <span v-if="genre.sample" class="tag">예시</span></h2>
      <p class="note">
        추천 비율이 낮은 순서예요. 낮을수록 그 불만을 쓴 사람이 게임을 덜 추천했다는 뜻이고, 불만이 비추천의 원인이라는 뜻은 아니에요.
        흰&nbsp;선은 95% 신뢰구간, 세로선은 전체 추천 비율 {{ pct(genre.overall.recommended.rate) }}예요. 게임별 비율의 평균이며, 그 불만이 없는 게임은 뺐어요.
      </p>
      <ul class="rates wide">
        <RateRow v-for="c in worst" :key="c.name" :stat="c.recommended" :count="c.recommended.total" :mark="genre.overall.recommended.rate" :few="c.recommended.small">{{ c.name }}</RateRow>
      </ul>
    </section>
  </div>
</template>

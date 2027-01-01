<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { num, pct, ranked, soft, weakNames } from '../format'
import Count from '../Count.vue'
import RateBar from '../RateBar.vue'
import Thumb from '../Thumb.vue'

const { genre } = defineProps({ genre: Object })
const SHOWN = 8 // 오른쪽에 보여 줄 게임 수

const of = (group, name) => group.complaints.find((c) => c.name === name).against
const weak = weakNames(genre)
const groups = [{ name: '전체', ...genre.overall }, ...genre.kinds]
const more = ref(false) // 분류 정확도가 낮은 불만도 볼지
const columns = computed(() => ranked(genre.overall.complaints, weak).map((c) => c.name).filter((n) => more.value || !weak.includes(n)))
const most = Object.fromEntries(groups.map((g) => [g.name, ranked(g.complaints, weak)[0].name]))
// 게임이 적은 종류는 값이 튀어서 색의 기준으로 쓰지 않는다
const top = Math.max(...groups.filter((g) => !g.small).flatMap((g) => g.complaints.map((c) => c.against.rate)))
/** 색은 최대 76%까지만 진하게. 글자를 늘 희게 둘 수 있다 */
const shade = (rate) => ({ background: `color-mix(in srgb, var(--bad-bar) ${(Math.min(1, rate / top) * 76).toFixed(1)}%, var(--tint))` })

const asked = useRoute().query.name
const name = ref(columns.value.includes(asked) ? asked : columns.value[0])
// 처음에는 그 불만이 가장 많은 종류
const kind = ref(genre.kinds.filter((k) => !k.small).reduce((a, b) => (of(b, name.value).rate > of(a, name.value).rate ? b : a)).name)
const picked = computed(() => of(groups.find((g) => g.name === kind.value), name.value))
// 비추천이 적은 게임은 한두 건에 순위가 바뀌어서 뺀다
const games = computed(() => genre.games.filter((g) => !g.few && (kind.value === '전체' || g.kind === kind.value))
  .map((g) => ({ ...g, stat: of(g, name.value) })).sort((a, b) => b.stat.rate - a.stat.rate))
const max = computed(() => Math.max(10, ...games.value.map((g) => g.stat.rate)))

const panel = ref(null)
function choose(k, n) {
  kind.value = k
  name.value = n
  const box = panel.value.getBoundingClientRect()
  if (box.top > window.innerHeight - 160) panel.value.scrollIntoView({ block: 'start' }) // 좁은 화면에서는 결과가 표 아래에 있다
}
</script>

<template>
  <div class="page-head">
    <h1>대시보드</h1>
    <label class="check"><input v-model="more" type="checkbox" />정확도 낮은 불만도 보기</label>
  </div>

  <div class="split board">
    <section class="card">
      <h2 class="hidden">게임 종류별 불만 비율</h2>
      <div class="scroll" tabindex="0" role="region" aria-label="게임 종류별 불만 비율 표">
        <table class="heat" :style="{ '--rows': groups.length }">
          <caption class="hidden">전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율</caption>
          <thead>
            <tr>
              <th scope="col"><span class="hidden">종류</span></th>
              <th v-for="n in columns" :key="n" scope="col">{{ soft(n) }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(g, y) in groups" :key="g.name">
              <th scope="row">{{ g.name }} <small>{{ g.small ? '참고만' : g.games }}</small></th>
              <td v-for="(n, x) in columns" :key="n" class="wave" :style="{ '--i': x + y }">
                <button
                  type="button" :style="shade(of(g, n).rate)" :aria-pressed="g.name === kind && n === name"
                  :aria-label="`${g.name}, ${n} ${pct(of(g, n).rate)}${most[g.name] === n ? ', 가장 많음' : ''}`" @click="choose(g.name, n)"
                ><Thumb v-if="most[g.name] === n" down />{{ pct(of(g, n).rate) }}</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="note">전체 리뷰 중 그 불만을 쓰고 비추천한 비율. 엄지는 종류별 1위, 이름 옆 숫자는 게임 수</p>
    </section>

    <section ref="panel" class="card side" aria-live="polite">
      <div :key="kind + name" class="enter">
        <small>{{ kind }}</small>
        <h2>{{ name }}</h2>
      </div>
      <p class="figure"><Thumb down big /><Count :value="picked.rate" :show="pct" /></p>
      <ul v-if="games.length" :key="kind + name" class="mini">
        <li v-for="(g, i) in games.slice(0, SHOWN)" :key="g.appid" class="rise" :style="{ '--i': i }">
          <RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink><b>{{ pct(g.stat.rate) }}</b>
          <RateBar :stat="g.stat" :max="max" bad plain />
        </li>
      </ul>
      <p class="note">분류한 비추천이 {{ genre.min_negatives }}건 이상인 게임 {{ num(games.length) }}개 중에서</p>
    </section>
  </div>
</template>

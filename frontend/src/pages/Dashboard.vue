<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { num, pct, ranked, weakNames } from '../format'
import Count from '../Count.vue'
import RateBar from '../RateBar.vue'

const { genre } = defineProps({ genre: Object })
const SHOWN = 7 // 오른쪽에 보여 줄 게임 수
const STEPS = [1, 3, 6] // 전체 평균보다 이만큼(%p) 많으면 칸을 점점 진하게 칠한다

const of = (group, name) => group.complaints.find((c) => c.name === name).against
const weak = weakNames(genre)
const groups = [{ name: '전체 평균', ...genre.overall }, ...genre.kinds]
const more = ref(false) // 분류 정확도가 낮은 불만도 볼지
const columns = computed(() => ranked(genre.overall.complaints, weak).map((c) => c.name).filter((n) => more.value || !weak.includes(n)))
/** 전체 평균보다 몇 %p 많은지. 게임이 적은 종류는 값이 튀어서 비교하지 않는다 */
const over = (g, n) => (g.small ? 0 : Math.round((of(g, n).rate - of(genre.overall, n).rate) * 10) / 10)
const step = (g, n) => STEPS.filter((s) => over(g, n) >= s).length
/** 칸이 좁아서 불만 이름을 두세 줄로 나눈다 */
const lines = (n) => n.replace('멀티플레이', '멀티 플레이').split(/[· ]/)

const asked = useRoute().query.name
// 처음에는 전체 평균과 차이가 가장 큰 칸
const [first] = genre.kinds.flatMap((k) => (columns.value.includes(asked) ? [asked] : columns.value).map((n) => ({ k: k.name, n, v: over(k, n) }))).sort((a, b) => b.v - a.v)
const name = ref(first.n)
const kind = ref(first.k)
const group = computed(() => groups.find((g) => g.name === kind.value))
// 비추천이 적은 게임은 한두 건에 순위가 바뀌어서 뺀다
const games = computed(() => genre.games.filter((g) => !g.few && (group.value === groups[0] || g.kind === kind.value))
  .map((g) => ({ ...g, stat: of(g, name.value) })).sort((a, b) => b.stat.rate - a.stat.rate))

/** 고른 칸을 글로 풀어 쓴다 */
const finding = computed(() => {
  const mean = of(genre.overall, name.value).rate
  if (group.value === groups[0]) {
    const top = genre.kinds.filter((k) => !k.small).reduce((a, b) => (of(b, name.value).rate > of(a, name.value).rate ? b : a))
    return `가장 많은 종류는 ${top.name}(${pct(of(top, name.value).rate)})예요.`
  }
  const gap = Math.round((of(group.value, name.value).rate - mean) * 10) / 10
  const text = [gap ? `전체 평균 ${pct(mean)}보다 ${Math.abs(gap).toFixed(1)}%p ${gap > 0 ? '많아요' : '적어요'}.` : `전체 평균과 같아요.`]
  if (group.value.small) text.push(`게임이 ${group.value.games}개뿐이라 참고만 해 주세요.`)
  const [top] = games.value
  if (top?.stat.rate) {
    text.push(`가장 많은 게임은 ${top.name}(${pct(top.stat.rate)})예요.`)
    const sum = genre.games.filter((g) => g.kind === kind.value).reduce((n, g) => n + of(g, name.value).rate, 0)
    if (gap > 0 && top.stat.rate > sum / 2) text.push('이 게임 하나가 평균을 크게 올렸어요.')
  }
  return text.join(' ')
})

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
    <h1>게임 종류마다 다른 불만</h1>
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
              <th v-for="n in columns" :key="n" scope="col"><span class="hidden">{{ n }}</span><span v-for="l in lines(n)" :key="l" aria-hidden="true">{{ l }}</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(g, y) in groups" :key="g.name">
              <th scope="row">{{ g.name }} <small>{{ g.games }}<span class="hidden">개</span>{{ g.small ? ', 참고만' : '' }}</small></th>
              <td v-for="(n, x) in columns" :key="n" class="wave" :style="{ '--i': x + y }">
                <button
                  type="button" :class="step(g, n) && `over over-${step(g, n)}`" :aria-pressed="g.name === kind && n === name"
                  :aria-label="`${g.name}, ${n} ${pct(of(g, n).rate)}${step(g, n) ? `, 전체 평균보다 ${over(g, n)}%p 많음` : ''}`" @click="choose(g.name, n)"
                >{{ of(g, n).rate.toFixed(1) }}</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="reading">
        <ul class="steps">
          <li>전체 평균보다</li>
          <li v-for="(s, i) in STEPS" :key="s"><i :class="`over-${i + 1}`"></i>{{ s }}%p 이상 많음</li>
        </ul>
        <p class="note">숫자는 전체 리뷰 중 그 불만을 쓰고 비추천한 리뷰의 비율(%). 종류 옆은 게임 수예요.</p>
      </div>
    </section>

    <section ref="panel" class="card side" aria-live="polite">
      <div :key="kind + name" class="enter">
        <small>{{ kind }}, 게임 {{ num(group.games) }}개</small>
        <h2>{{ name }}</h2>
      </div>
      <p class="figure"><Count :value="of(group, name).rate" :show="pct" /></p>
      <p class="finding">{{ finding }}</p>
      <ul v-if="games.length" :key="kind + name" class="mini">
        <li v-for="(g, i) in games.slice(0, SHOWN)" :key="g.appid" class="rise" :style="{ '--i': i }">
          <RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink><b>{{ pct(g.stat.rate) }}</b>
          <RateBar :stat="g.stat" bad plain />
        </li>
      </ul>
      <p class="note">분류한 비추천이 {{ genre.min_negatives }}건 이상인 게임 {{ num(games.length) }}개 중에서</p>
    </section>
  </div>
</template>

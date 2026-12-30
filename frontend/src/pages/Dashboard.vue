<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { num, pct, ranked, soft, weakNames } from '../format'
import Count from '../Count.vue'
import RateBar from '../RateBar.vue'
import Ring from '../Ring.vue'
import Tabs from '../Tabs.vue'
import Thumb from '../Thumb.vue'

const { genre } = defineProps({ genre: Object })
const SHOWN = 8 // 오른쪽에 보여 줄 게임 수

const of = (group, name) => group.complaints.find((c) => c.name === name)
const weak = weakNames(genre)
const groups = [{ name: '전체', ...genre.overall }, ...genre.kinds]
const more = ref(false) // 분류 정확도가 낮은 불만도 볼지
const shown = (list) => list.filter((c) => more.value || !weak.includes(c.name))
const rows = computed(() => shown(ranked(genre.overall.complaints, 'against', weak)))
const worst = computed(() => shown(ranked(genre.overall.complaints, 'recommended', weak, true)))
const top = Math.max(...groups.flatMap((g) => g.complaints.map((c) => c.against.rate)))
const most = Object.fromEntries(groups.map((g) => [g.name, ranked(g.complaints, 'against', weak)[0].name]))
/** 색은 최대 76%까지만 진하게. 글자를 늘 희게 둘 수 있다 */
const shade = (rate) => ({ background: `color-mix(in srgb, var(--bad-bar) ${((rate / top) * 76).toFixed(1)}%, var(--tint))` })

const VIEWS = ['종류별 비교', '추천 비율']
const view = ref(VIEWS[0])
const asked = useRoute().query.name
// 처음에는 주소로 받은 불만, 없으면 표에서 가장 진한 칸
const peak = genre.kinds.flatMap((k) => k.complaints.filter((c) => !weak.includes(c.name))).reduce((a, b) => (b.against.rate > a.against.rate ? b : a))
const name = ref(genre.overall.complaints.some((c) => c.name === asked) ? asked : peak.name)
const best = (n) => genre.kinds.reduce((a, b) => (of(b, n).against.rate > of(a, n).against.rate ? b : a)).name
const kind = ref(best(name.value)) // 처음에는 그 불만이 가장 많은 종류
const group = computed(() => groups.find((g) => g.name === kind.value))
const picked = computed(() => of(group.value, name.value).against)
const liked = computed(() => of(group.value, name.value).recommended)
const games = computed(() => genre.games.filter((g) => kind.value === '전체' || g.kind === kind.value)
  .map((g) => ({ ...g, stat: of(g, name.value).against })).sort((a, b) => b.stat.rate - a.stat.rate))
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
    <h1>대시보드 <span v-if="genre.sample" class="tag">예시</span></h1>
    <Tabs v-model="view" :options="VIEWS" label="보기" />
    <label class="check"><input v-model="more" type="checkbox" />정확도 낮은 불만도 보기</label>
  </div>

  <div v-if="view === VIEWS[0]" class="split enter">
    <section class="card">
      <h2 class="hidden">게임 종류별 불만 비율</h2>
      <table class="heat" :style="{ '--rows': rows.length }">
        <caption class="hidden">전체 리뷰 가운데 그 불만을 쓰고 비추천한 리뷰의 비율</caption>
        <colgroup><col /><col v-for="g in groups" :key="g.name" /></colgroup>
        <thead>
          <tr>
            <th scope="col"><span class="hidden">불만</span></th>
            <th v-for="g in groups" :key="g.name" scope="col">{{ soft(g.name) }}<small>{{ g.games }}개<template v-if="g.small">, 참고만</template></small></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(r, y) in rows" :key="r.name">
            <th scope="row">{{ soft(r.name) }}</th>
            <td v-for="(g, x) in groups" :key="g.name" class="wave" :style="{ '--i': x + y }">
              <button
                type="button" :style="shade(of(g, r.name).against.rate)" :aria-pressed="g.name === kind && r.name === name"
                :aria-label="`${r.name}, ${g.name} ${pct(of(g, r.name).against.rate)}${most[g.name] === r.name ? ', 가장 많음' : ''}`" @click="choose(g.name, r.name)"
              ><Thumb v-if="most[g.name] === r.name" down />{{ pct(of(g, r.name).against.rate) }}</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="note">전체 리뷰 중 그 불만을 쓰고 비추천한 비율. 엄지는 종류별 1위</p>
    </section>

    <section ref="panel" class="card side" aria-live="polite">
      <div :key="kind + name" class="enter">
        <small>{{ kind }}</small>
        <h2>{{ name }}</h2>
      </div>
      <p class="figure"><Thumb down big /><Count :value="picked.rate" :show="pct" /><small>{{ num(picked.count) }}건</small></p>
      <ul :key="kind + name" class="mini">
        <li v-for="(g, i) in games.slice(0, SHOWN)" :key="g.appid" class="rise" :style="{ '--i': i }">
          <RouterLink :to="`/games/${g.appid}`">{{ g.name }}</RouterLink><b>{{ pct(g.stat.rate) }}</b>
          <RateBar :stat="g.stat" :max="max" bad plain />
        </li>
      </ul>
      <p v-if="liked.rate !== null" class="liked"><Ring :value="liked.rate" /><span>이 불만을 쓴 사람의 추천 비율<small>{{ num(liked.total) }}건<template v-if="liked.small">, 참고만</template></small></span></p>
    </section>
  </div>

  <section v-else class="card enter" style="margin-top: 1rem">
    <h2>이 불만을 쓴 사람은 게임을 추천했을까?</h2>
    <ul class="likes">
      <li v-for="(c, i) in worst" :key="c.name" class="rise" :style="{ '--i': i }">
        <Thumb :down="c.recommended.rate < 50" /><span class="name">{{ c.name }}</span>
        <RateBar :stat="c.recommended" :mark="genre.overall.recommended.rate" plain /><b>{{ pct(c.recommended.rate) }}</b>
      </li>
    </ul>
    <p class="note">세로선은 전체 추천 비율 {{ pct(genre.overall.recommended.rate) }}. 왼쪽으로 멀수록 덜 추천했어요.</p>
  </section>
</template>

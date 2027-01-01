<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BigThumb from '../BigThumb.vue'
import Count from '../Count.vue'
import { compared, num, pct, ranked, weakNames, whole } from '../format'
import RateBar from '../RateBar.vue'
import Thumb from '../Thumb.vue'
import '../home.css'

const { genre } = defineProps({ genre: Object, about: String })
const NAMES = 4 // 이름을 바로 누를 수 있는 게임 수. 리뷰가 많은 순

const { overall } = genre
const weak = weakNames(genre)
// 리뷰가 많은 순. 비추천이 적어 불만 순위가 흔들리는 게임은 크게 보여 주지 않는다
const games = (kind) => {
  const all = genre.games.filter((g) => g.kind === kind)
  return all.some((g) => !g.few) ? all.filter((g) => !g.few) : all
}
const kinds = genre.kinds.map((k) => {
  const list = games(k.name)
  const [most] = ranked(k.complaints, weak)
  // 평균의 절반 넘게 게임 하나에서 나왔으면 그 게임 이름을 같이 적는다
  const rates = genre.games.filter((g) => g.kind === k.name).map((g) => ({ name: g.name, rate: g.complaints.find((c) => c.name === most.name).against.rate }))
  const first = rates.reduce((a, b) => (b.rate > a.rate ? b : a))
  return { ...k, list, most, one: rates.length > 2 && first.rate > rates.reduce((sum, r) => sum + r.rate, 0) / 2 ? first.name : '' }
})

// 크게 보여 줄 게임은 주소에 둔다. 처음에는 리뷰가 가장 많은 게임, 종류를 고르면 그 종류에서 가장 많은 게임
const route = useRoute()
const router = useRouter()
const game = computed(() => genre.games.find((g) => String(g.appid) === route.query.game) ?? kinds.map((k) => k.list[0]).reduce((a, b) => (b.recommended.total > a.recommended.total ? b : a)))
const kind = computed(() => kinds.find((k) => k.name === game.value.kind))
const show = (g) => router.replace({ query: { game: g.appid } })

// 고른 종류가 선반 밖에 있으면 보이게 넘긴다
const shelf = ref(null)
watch([kind, shelf], () => {
  const box = shelf.value?.getBoundingClientRect()
  const tile = shelf.value?.children[kinds.indexOf(kind.value)].getBoundingClientRect()
  if (box && (tile.left < box.left || tile.right > box.right)) shelf.value.scrollLeft += tile.left - box.left - 48
}, { flush: 'post' })

// 같은 종류보다 유독 많은 불만을 크게 보여 준다. 없으면 가장 많은 불만
const why = computed(() => {
  const list = compared(game.value, kind.value, weak)
  const first = list.find((c) => c.odd) ?? list[0]
  return [[first], list.filter((c) => c !== first).slice(0, 2)]
})
const odd = computed(() => why.value[0][0].odd)
const max = computed(() => Math.max(10, ...why.value.flat().flatMap((c) => [c.against.rate, c.average])))
</script>

<template>
  <div class="home">
    <div class="intro">
      <h1>더 나은 게임은 비추천에서 시작됩니다</h1>
      <p>{{ about }}<span>게임 {{ overall.games }}개, 리뷰 {{ num(overall.recommended.total) }}건</span></p>
    </div>

    <section class="spot">
      <div class="who" aria-live="polite">
        <h2 :class="{ long: game.name.length > 16 }"><RouterLink :to="`/games/${game.appid}`" translate="no">{{ game.name }}</RouterLink></h2>
        <p>{{ game.kind }}<span>리뷰 {{ num(game.recommended.total) }}건</span></p>
      </div>
      <BigThumb :value="game.recommended.rate" />
      <div class="why">
        <div v-for="(list, i) in why" :key="i">
          <h3>{{ i ? '그 밖의 불만' : odd ? '같은 종류보다 유독 많은 불만' : '가장 많은 불만' }} <span v-if="!i && game.few" class="tag">참고만</span></h3>
          <ul>
            <li v-for="c in list" :key="c.name">
              <span class="name">{{ c.name }}</span>
              <strong><Count :value="c.against.rate" :show="pct" /></strong>
              <RateBar :stat="c.against" :max="max" bad plain :mark="c.average" />
              <small v-if="!i" :style="{ '--at': `${(c.average / max) * 100}%` }">{{ kind.name }} 평균 {{ pct(c.average) }}</small>
            </li>
          </ul>
        </div>
        <p class="note">전체 리뷰 중 그 불만을 쓰고 비추천한 비율. 세로선은 같은 종류 평균<template v-if="!odd && !game.few && !kind.small">. 이 게임은 유독 많은 불만이 없어요</template></p>
      </div>
      <div class="names">
        <button v-for="g in kind.list.slice(0, NAMES)" :key="g.appid" type="button" :aria-pressed="g === game" translate="no" @click="show(g)">{{ g.name }}</button>
        <RouterLink :to="{ path: '/games', query: { kind: kind.name } }">{{ kind.games }}개 모두 보기</RouterLink>
      </div>
    </section>

    <section class="shelf">
      <h2 class="hidden">게임 종류 고르기</h2>
      <ul ref="shelf">
        <li v-for="k in kinds" :key="k.name">
          <button type="button" :aria-pressed="k === kind" @click="show(k.list[0])">
            <b>{{ k.name }}</b>
            <span class="liked-by"><Thumb />{{ whole(k.recommended.rate) }}</span>
            <small>게임 {{ k.games }}개<template v-if="k.small">, 참고만</template></small>
            <span class="most"><Thumb down />{{ k.most.name }}<small v-if="k.one">대부분 {{ k.one }}</small></span>
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>

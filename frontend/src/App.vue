<script setup>
// 모든 화면이 함께 쓰는 틀
import { onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { logout, user } from './auth'
import { GITHUB } from './format'
import Scene from './Scene.vue'

defineProps({ genre: Object, site: String })

const MENU = [['/dashboard', '대시보드'], ['/games', '게임'], ['/case', '사례 분석'], ['/community', '커뮤니티'], ['/method', '분석 방법']]
const route = useRoute()
const main = ref(null)
// 화면이 바뀌면 키보드와 화면 읽기 프로그램도 새 본문에서 시작한다
watch(() => route.path, () => {
  main.value.focus({ preventScroll: true })
  slide()
}, { flush: 'post' })

// 메뉴 밑줄은 고른 메뉴로 미끄러진다
const menu = ref(null)
const ink = reactive({ left: 0, width: 0 })
function slide() {
  const on = menu.value.querySelector('.on')
  if (on) ink.left = on.offsetLeft
  ink.width = on?.offsetWidth ?? 0
}
let resize
onMounted(() => { resize = new ResizeObserver(slide); resize.observe(menu.value) })
onBeforeUnmount(() => resize.disconnect())
</script>

<template>
  <a class="skip" href="#main" @click.prevent="main.focus()">본문으로 건너뛰기</a>
  <Transition name="fade"><Scene v-if="route.path === '/'" /></Transition>
  <header class="bar-top">
    <div class="wrap">
      <RouterLink class="brand" to="/">{{ site }}</RouterLink>
      <nav aria-label="주요 메뉴">
        <ul ref="menu" class="menu" :style="{ '--left': `${ink.left}px`, '--width': ink.width }">
          <li v-for="[to, name] in MENU" :key="to"><RouterLink :to="to" :class="{ on: route.path.startsWith(to) }">{{ name }}</RouterLink></li>
        </ul>
      </nav>
      <p class="account">
        <template v-if="user"><b>{{ user.name }}</b><button type="button" @click="logout">로그아웃</button></template>
        <RouterLink v-else class="button" :to="{ path: '/login', query: route.path === '/login' ? route.query : { next: route.fullPath } }">로그인</RouterLink>
      </p>
    </div>
  </header>
  <div v-if="genre.sample" class="sample" role="note">
    <p class="wrap"><b>불만 숫자는 예시입니다.</b> {{ route.meta.real ? '단, 이 사례 분석의 숫자는 실제 값입니다.' : '게임 정보, 리뷰 수, 추천 비율은 실제 값입니다.' }}</p>
  </div>

  <main ref="main" class="wrap" tabindex="-1"><div :key="route.path" class="enter"><RouterView /></div></main>

  <footer class="foot">
    <p class="wrap note">
      Valve, Steam과 관련 없는 개인 분석이에요.
      <RouterLink to="/method">분석 방법</RouterLink>, <a :href="GITHUB">GitHub</a>
    </p>
  </footer>
</template>

<script setup>
// 모든 화면이 함께 쓰는 틀
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { GITHUB } from './format'

defineProps({ genre: Object, site: String })

const MENU = [['/dashboard', '대시보드'], ['/games', '게임'], ['/case', '사례 분석'], ['/community', '커뮤니티'], ['/method', '분석 방법']]
const route = useRoute()
const main = ref(null)
// 화면이 바뀌면 키보드와 화면 읽기 프로그램도 새 본문에서 시작한다
watch(() => route.path, () => main.value.focus({ preventScroll: true }), { flush: 'post' })
</script>

<template>
  <a class="skip" href="#main" @click.prevent="main.focus()">본문으로 건너뛰기</a>
  <header class="bar-top">
    <div class="wrap">
      <RouterLink class="brand" to="/">{{ site }}</RouterLink>
      <nav aria-label="주요 메뉴">
        <ul class="menu">
          <li v-for="[to, name] in MENU" :key="to"><RouterLink :to="to" :class="{ on: route.path.startsWith(to) }">{{ name }}</RouterLink></li>
        </ul>
      </nav>
    </div>
  </header>
  <div v-if="genre.sample" class="sample" role="note">
    <p class="wrap"><b>불만 숫자는 예시입니다.</b> {{ route.meta.real ? '단, 이 사례 분석의 숫자는 실제 값입니다.' : '게임 정보, 리뷰 수, 추천 비율은 실제 값입니다.' }}</p>
  </div>

  <main ref="main" class="wrap" tabindex="-1"><RouterView /></main>

  <footer class="foot">
    <p class="wrap note">
      Steam Web API로 모은 데이터를 쓴 개인 분석이에요. Valve, Steam, 게임 개발사와 관련이 없어요.
      <RouterLink to="/method">분석 방법</RouterLink>, <a :href="GITHUB">GitHub</a>
    </p>
  </footer>
</template>

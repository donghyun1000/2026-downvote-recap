import '@fontsource-variable/noto-sans-kr'
import './style.css'
import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import App from './App.vue'
import CaseStudy from './pages/CaseStudy.vue'
import Community from './pages/Community.vue'
import Dashboard from './pages/Dashboard.vue'
import GameDetail from './pages/GameDetail.vue'
import Games from './pages/Games.vue'
import Home from './pages/Home.vue'
import Login from './pages/Login.vue'
import Method from './pages/Method.vue'
import NotFound from './pages/NotFound.vue'

const SITE = '2026 비추천 리캡'
const ABOUT = 'Steam 한국어 리뷰로 돌아본 한 해'

async function load(name) {
  const response = await fetch(import.meta.env.BASE_URL + name)
  if (!response.ok) throw new Error(`${name}: ${response.status}`)
  return response.json()
}

try {
  // genre.json은 장르 분석, data.json은 사례 분석(서브노티카 2)
  const [genre, data] = await Promise.all(['genre.json', 'data.json'].map(load))
  const props = { genre }
  const router = createRouter({
    history: createWebHashHistory(), // GitHub Pages에는 index.html만 있어서, 주소의 # 뒤로 화면을 나눈다
    scrollBehavior: (to, from, saved) => saved ?? (to.path === from.path ? false : { top: 0 }),
    routes: [
      { path: '/', component: Home, props: { genre, about: ABOUT } },
      { path: '/dashboard', component: Dashboard, props, meta: { title: '대시보드' } },
      { path: '/games', component: Games, props, meta: { title: '게임 목록' } },
      { path: '/games/:appid', component: GameDetail, props: (route) => ({ genre, appid: route.params.appid }) },
      { path: '/case', component: CaseStudy, props: { data }, meta: { title: '사례 분석: 서브노티카 2', real: true } },
      { path: '/community', component: Community, props, meta: { title: '커뮤니티' } },
      { path: '/login', component: Login, meta: { title: '로그인' } },
      { path: '/method', component: Method, props, meta: { title: '분석 방법' } },
      { path: '/:rest(.*)*', component: NotFound, meta: { title: '없는 주소' } },
    ],
  })
  router.afterEach((to) => {
    const title = to.params.appid ? (genre.games.find((g) => String(g.appid) === to.params.appid)?.name ?? '없는 주소') : to.meta.title
    document.title = title ? `${title} | ${SITE}` : `${SITE}: ${ABOUT}`
  })
  const app = createApp(App, { genre, site: SITE }).use(router)
  await router.isReady()
  app.mount('#app')
} catch (e) {
  console.error(e)
  document.querySelector('#app').textContent = '데이터를 불러오지 못했습니다. 잠시 뒤 새로 고쳐 주세요.'
}

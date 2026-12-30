<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { user } from '../auth'
import Pick from '../Pick.vue'
import PostList from '../PostList.vue'
import { add, posts } from '../posts'
import Thumb from '../Thumb.vue'

const { genre } = defineProps({ genre: Object })
const MAX = 200

const route = useRoute()
const router = useRouter()
const games = Object.fromEntries(genre.games.map((g) => [g.appid, g.name]))
const picked = computed(() => (games[route.query.game] ? String(route.query.game) : ''))
const pick = (appid) => router.replace({ query: appid ? { game: appid } : {} })
const list = computed(() => posts.value.filter((p) => !picked.value || String(p.appid) === picked.value))

const form = reactive({ appid: picked.value, up: false, reason: '', text: '' })
const message = ref('')
const GAMES = genre.games.map((g) => [String(g.appid), g.name])
const REASONS = genre.categories.map((c) => [c.name, c.name])
function submit() {
  const text = form.text.trim()
  if (!form.appid || !text) return (message.value = form.appid ? '내용을 적어 주세요.' : '게임을 골라 주세요.')
  const saved = add({ appid: Number(form.appid), up: form.up, reason: form.up ? '' : form.reason, name: user.value.name, text })
  form.text = ''
  message.value = saved ? '올렸어요.' : '이 브라우저에는 저장할 수 없어서, 새로 고치면 사라져요.'
}
</script>

<template>
  <h1>커뮤니티</h1>

  <div class="stack community">
    <section v-if="!user" class="card write">
      <h2>의견을 남겨 보세요</h2>
      <RouterLink class="button strong" :to="{ path: '/login', query: { next: route.fullPath } }">로그인하고 쓰기</RouterLink>
    </section>
    <form v-else class="card write" @submit.prevent="submit">
      <h2>내 의견 쓰기</h2>
      <div class="vote" role="group" aria-label="추천 여부">
        <button type="button" :aria-pressed="form.up" @click="form.up = true"><Thumb />추천</button>
        <button type="button" class="no" :aria-pressed="!form.up" @click="form.up = false"><Thumb down />비추천</button>
      </div>
      <Pick v-model="form.appid" label="게임" :options="[['', '게임 고르기'], ...GAMES]" />
      <Transition name="grow"><Pick v-if="!form.up" v-model="form.reason" label="아쉬운 점" :options="[['', '어떤 점이 아쉬웠나요?'], ...REASONS]" /></Transition>
      <label><span class="hidden">내용</span><textarea v-model="form.text" :maxlength="MAX" rows="4" placeholder="한 줄이면 충분해요"></textarea></label>
      <div class="send"><small>{{ form.text.length }} / {{ MAX }}</small><button class="button strong">올리기</button></div>
      <p class="note" role="status">{{ message || '내 글은 이 브라우저에만 저장돼요.' }}</p>
    </form>

    <section>
      <div class="list-head">
        <h2>글 {{ list.length }}개</h2>
        <Pick :model-value="picked" label="게임별로 보기" :options="[['', '모든 게임'], ...GAMES]" @update:model-value="pick" />
      </div>
      <PostList v-if="list.length" :key="picked" :list="list" :games="games" />
      <div v-else class="empty"><Thumb big /><p>첫 글을 남겨 보세요.</p></div>
    </section>
  </div>
</template>

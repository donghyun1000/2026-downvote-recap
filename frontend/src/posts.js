// 커뮤니티 글. 지금은 이 브라우저에만 저장한다. DB를 붙일 때 이 파일만 서버 요청으로 바꾼다
import { computed, ref } from 'vue'
import { samples } from './samples'

const KEY = 'posts'
const read = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) ?? [] } catch { return [] }
}

const mine = ref(read())

/** [{ id, appid, up, reason, text, name, at }] 최신 글이 앞. 지어낸 예시 글에는 sample이 있다 */
export const posts = computed(() => [...mine.value, ...samples])

function keep(next) {
  mine.value = next
  try { localStorage.setItem(KEY, JSON.stringify(next)); return true } catch { return false }
}

export const add = (post) => keep([{ id: `${Date.now()}`, at: new Date().toISOString(), ...post }, ...mine.value])
export const remove = (id) => keep(mine.value.filter((p) => p.id !== id))

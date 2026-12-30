// 로그인한 사람. 아직 서버가 없어서 이름만 이 브라우저에 기억하고, 비밀번호는 확인하지도 저장하지도 않는다
// 서버를 붙일 때 이 파일만 바꾼다
import { ref } from 'vue'

const KEY = 'user'
const read = () => {
  try { return JSON.parse(localStorage.getItem(KEY)) } catch { return null }
}

/** { name } 또는 null */
export const user = ref(read())

function keep(value) {
  user.value = value
  try { value ? localStorage.setItem(KEY, JSON.stringify(value)) : localStorage.removeItem(KEY) } catch { /* 저장이 막혀도 이번에는 쓸 수 있다 */ }
}

export const login = (name) => keep({ name })
export const logout = () => keep(null)

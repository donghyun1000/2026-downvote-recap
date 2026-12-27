import 'pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css'
import './style.css'
import { createApp } from 'vue'
import App from './App.vue'

try {
  const response = await fetch(`${import.meta.env.BASE_URL}data.json`)
  if (!response.ok) throw new Error(response.status)
  createApp(App, { data: await response.json() }).mount('#app')
} catch (e) {
  console.error(e)
  document.querySelector('#app').textContent = '데이터를 불러오지 못했습니다. 잠시 뒤 새로 고쳐 주세요.'
}

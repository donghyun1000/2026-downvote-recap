<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login } from '../auth'
import Tabs from '../Tabs.vue'

const MODES = ['로그인', '회원가입']
const route = useRoute()
const router = useRouter()
const mode = ref(MODES[0])
const joining = computed(() => mode.value === MODES[1])
const form = reactive({ name: '', password: '', again: '' })
const message = ref('')
watch(mode, () => (message.value = ''))

function submit() {
  const name = form.name.trim()
  if (!/^[\p{L}\p{N}_]{2,12}$/u.test(name)) return (message.value = '아이디는 글자와 숫자로 2~12자예요.')
  if (form.password.length < 8) return (message.value = '비밀번호는 8자 이상이에요.')
  if (joining.value && form.password !== form.again) return (message.value = '비밀번호가 서로 달라요.')
  form.password = form.again = ''
  login(name)
  const next = String(route.query.next ?? '')
  router.replace(/^\/(?!\/)/.test(next) ? next : '/community')
}
</script>

<template>
  <section class="card login">
    <h1>{{ mode }}</h1>
    <Tabs v-model="mode" :options="MODES" label="로그인 또는 회원가입" />
    <form @submit.prevent="submit">
      <label>아이디<input v-model="form.name" maxlength="12" autocomplete="off" /></label>
      <label>비밀번호<input v-model="form.password" type="password" maxlength="64" autocomplete="off" /></label>
      <Transition name="grow"><label v-if="joining">비밀번호 확인<input v-model="form.again" type="password" maxlength="64" autocomplete="off" /></label></Transition>
      <p v-if="message" class="wrong" role="alert">{{ message }}</p>
      <button class="button strong">{{ mode }}</button>
    </form>
    <p class="note">미리보기예요. 쓰던 비밀번호 말고 아무 8자나 넣어 보세요. 확인하거나 저장하지 않아요.</p>
  </section>
</template>

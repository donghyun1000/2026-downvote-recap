import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// base를 './'로 두면 어느 주소 아래에 올려도 파일을 찾는다
export default defineConfig({ base: './', plugins: [vue()] })

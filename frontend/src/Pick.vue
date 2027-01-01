<script setup>
// 부드럽게 펼쳐지는 선택창. 키보드로도 고를 수 있다
import { computed, nextTick, ref, useId } from 'vue'

const props = defineProps({ modelValue: String, options: Array, label: String }) // options: [[값, 이름]]
const emit = defineEmits(['update:modelValue'])

const id = useId()
const open = ref(false)
const at = ref(0) // 키보드로 가리키는 줄
const list = ref(null)
const chosen = computed(() => Math.max(0, props.options.findIndex(([value]) => value === props.modelValue)))

function show() {
  open.value = true
  move(chosen.value)
}
async function move(i) {
  at.value = Math.max(0, Math.min(props.options.length - 1, i))
  await nextTick()
  const row = list.value?.children[at.value]
  if (row) list.value.scrollTop = Math.min(row.offsetTop, Math.max(list.value.scrollTop, row.offsetTop + row.offsetHeight - list.value.clientHeight))
}
function choose(i) {
  emit('update:modelValue', props.options[i][0])
  open.value = false
}
function key(e) {
  const keys = { ArrowDown: () => move(at.value + 1), ArrowUp: () => move(at.value - 1), Home: () => move(0), End: () => move(props.options.length - 1), Enter: () => choose(at.value), ' ': () => choose(at.value) }
  if (!open.value && ['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) show()
  else if (open.value && keys[e.key]) keys[e.key]()
  else {
    if (e.key === 'Escape') open.value = false
    return
  }
  e.preventDefault()
}
</script>

<template>
  <div class="pick" :class="{ open }">
    <button
      type="button" role="combobox" :aria-label="label" aria-haspopup="listbox" :aria-expanded="open" :aria-controls="id" :aria-activedescendant="open ? `${id}-${at}` : undefined"
      @click="open ? (open = false) : show()" @keydown="key" @blur="open = false"
    ><span>{{ options[chosen][1] }}</span><svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg></button>
    <Transition name="drop">
      <ul v-if="open" :id="id" ref="list" role="listbox" :aria-label="label">
        <li
          v-for="([value, name], i) in options" :id="`${id}-${i}`" :key="value" role="option" :aria-selected="i === chosen" :class="{ at: i === at }"
          :style="{ '--i': Math.min(i, 10) }" @mousemove="at = i" @mousedown.prevent @click="choose(i)"
        >{{ name }}</li>
      </ul>
    </Transition>
  </div>
</template>

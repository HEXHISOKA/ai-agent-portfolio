import { ref, computed } from 'vue'
import { HOME_LAYOUTS } from '@/composables/homeLayouts'

export { HOME_LAYOUTS }

const STORAGE_KEY = 'ecom_home_layout'
const VALID = HOME_LAYOUTS.map(item => item.key)

function readSaved() {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return VALID.includes(value) ? value : 'tide'
  } catch {
    return 'tide'
  }
}

const layout = ref(readSaved())

export function setHomeLayout(key) {
  const next = VALID.includes(key) ? key : 'tide'
  layout.value = next
  try {
    localStorage.setItem(STORAGE_KEY, next)
  } catch {
    /* 无法写入存储时仍保留本次会话的选择 */
  }
  return next
}

export function useHomeLayout() {
  return {
    layout,
    layouts: HOME_LAYOUTS,
    activeLayout: computed(() => HOME_LAYOUTS.find(item => item.key === layout.value) || HOME_LAYOUTS[0]),
    setLayout: setHomeLayout
  }
}

import { computed, ref } from 'vue'
import { getHealth } from '@/api'

const health = ref(null)
const loading = ref(false)
const error = ref('')

export async function refreshHealth() {
  loading.value = true
  error.value = ''
  try {
    health.value = await getHealth()
  } catch (err) {
    health.value = null
    error.value = err.message
  } finally {
    loading.value = false
  }
}

export function useHealth() {
  const state = computed(() => {
    if (error.value) return 'error'
    if (!health.value) return 'idle'
    if (!health.value.model_loaded) return 'warn'
    return 'ok'
  })

  const modelReady = computed(() => Boolean(health.value?.model_loaded))

  const stateText = computed(() => {
    if (loading.value) return '检测中'
    if (error.value) return '未连接'
    if (!health.value) return '未知'
    if (!health.value.model_loaded) return '模型未就绪'
    return '在线'
  })

  return { health, loading, error, state, stateText, modelReady, refreshHealth }
}

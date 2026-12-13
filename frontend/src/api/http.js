import axios from 'axios'

/** 后端服务地址：留空则使用同源地址（开发时由 Vite 代理转发） */
export const BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')

/** 演示模式：后端未启动时使用内置数据预览界面 */
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

const http = axios.create({
  baseURL: BASE_URL,
  timeout: 120000
})

const FALLBACK_NETWORK_MESSAGE = `无法连接后端服务，请确认 FastAPI 已启动（${BASE_URL || 'http://127.0.0.1:8000'}）`

/** 统一把后端 { code, message, timestamp } 错误结构转换成带 code/status 的 Error */
http.interceptors.response.use(
  (response) => response,
  async (error) => {
    const response = error.response
    let data = response?.data

    // 下载 PDF 等 blob 请求出错时，响应体是 Blob，需要先解析成 JSON
    if (data instanceof Blob) {
      try {
        data = JSON.parse(await data.text())
      } catch {
        data = null
      }
    }

    let message = ''
    if (data && typeof data === 'object' && data.message) {
      message = data.message
    } else if (error.code === 'ECONNABORTED') {
      message = '请求超时，请稍后重试'
    } else if (!response || typeof data === 'string') {
      // 开发代理转发失败时返回的是 HTML 错误页，按“后端未启动”提示更准确
      message = FALLBACK_NETWORK_MESSAGE
    } else if (response.status === 404) {
      message = '请求的资源不存在'
    } else if (response.status === 413) {
      message = '图片大小不能超过 10MB'
    } else if (response.status >= 500) {
      message = '服务端处理失败，请稍后重试'
    } else {
      message = `请求失败（HTTP ${response.status}）`
    }

    const normalized = new Error(message)
    normalized.code = data?.code || ''
    normalized.status = response?.status || 0
    normalized.timestamp = data?.timestamp || ''
    return Promise.reject(normalized)
  }
)

export default http

import http, { USE_MOCK } from './http'
import * as mock from './mock'

/** 健康检查：判断模型权重是否就绪 */
export function getHealth() {
  if (USE_MOCK) return mock.getHealth()
  return http.get('/api/health').then((res) => res.data)
}

/**
 * 图片检测
 * @param {File} file 图片文件
 * @param {(percent:number)=>void} onUploadProgress 上传进度回调
 */
export function detectImage(file, onUploadProgress) {
  if (USE_MOCK) return mock.detectImage(file)

  const form = new FormData()
  form.append('file', file)
  return http
    .post('/api/detect/image', form, {
      // 不手动设置 Content-Type，浏览器会自动带上 multipart boundary
      onUploadProgress: (event) => {
        if (event.total) onUploadProgress?.(Math.round((event.loaded / event.total) * 100))
      }
    })
    .then((res) => res.data)
}

/**
 * 检测历史（分页 + 可选筛选）
 * @param {{page:number,page_size:number,class_code?:string,start_date?:string,end_date?:string}} params
 */
export function getHistory(params) {
  if (USE_MOCK) return mock.getHistory(params)

  const query = { page: params.page, page_size: params.page_size }
  if (params.class_code) query.class_code = params.class_code
  if (params.start_date) query.start_date = params.start_date
  if (params.end_date) query.end_date = params.end_date

  return http.get('/api/history', { params: query }).then((res) => res.data)
}

/** 单次检测详情（结构与检测响应一致） */
export function getHistoryDetail(recordId) {
  if (USE_MOCK) return mock.getHistoryDetail(recordId)
  return http.get(`/api/history/${encodeURIComponent(recordId)}`).then((res) => res.data)
}

/** 统计汇总：class_counts 用于饼图，daily 用于趋势图 */
export function getStats(params = {}) {
  if (USE_MOCK) return mock.getStats(params)

  const query = {}
  if (params.start_date) query.start_date = params.start_date
  if (params.end_date) query.end_date = params.end_date

  return http.get('/api/stats/summary', { params: query }).then((res) => res.data)
}

/** PDF 报告（Blob），失败时统一抛错由调用方提示 */
export function downloadReport(recordId) {
  if (USE_MOCK) return mock.downloadReport(recordId)
  return http.get(`/api/report/${encodeURIComponent(recordId)}`, { responseType: 'blob' }).then((res) => res.data)
}

export { USE_MOCK }

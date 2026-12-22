import roadImage from '@/assets/demo-road.svg'
import roadResultImage from '@/assets/demo-road-result.svg'

const origin = typeof window !== 'undefined' ? window.location.origin : ''
// Vite 会把小体积 SVG 内联成 data URI，只有站点相对路径才需要补全 origin
const abs = (url) =>
  /^(https?:|data:|blob:)/i.test(url) ? url : `${origin}${url.startsWith('/') ? '' : '/'}${url}`
const originalUrl = abs(roadImage)
const resultUrl = abs(roadResultImage)

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const iso = (date) => {
  const pad = (n) => String(n).padStart(2, '0')
  const offset = -date.getTimezoneOffset()
  const sign = offset >= 0 ? '+' : '-'
  const absOffset = Math.abs(offset)
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}` +
    `${sign}${pad(Math.floor(absOffset / 60))}:${pad(absOffset % 60)}`
  )
}

const DETECTION_POOL = [
  { class_id: 0, class_code: 'D00', class_name: '纵向裂缝', confidence: 0.9123, bbox: [150, 120, 300, 480] },
  { class_id: 1, class_code: 'D10', class_name: '横向裂缝', confidence: 0.8742, bbox: [340, 200, 640, 258] },
  { class_id: 2, class_code: 'D20', class_name: '龟裂', confidence: 0.8065, bbox: [180, 380, 380, 540] },
  { class_id: 3, class_code: 'D40', class_name: '坑槽', confidence: 0.9318, bbox: [520, 400, 640, 500] }
]

const EMPTY_COUNTS = { D00: 0, D10: 0, D20: 0, D40: 0 }

function makeRecord(index, size = (index % 4) + 1) {
  const created = new Date()
  created.setDate(created.getDate() - Math.floor(index / 3))
  created.setHours(9 + (index % 9), 12 + (index % 40), 8, 0)

  const detections = DETECTION_POOL.slice(0, size).map((item) => ({
    ...item,
    bbox: [...item.bbox],
    confidence: Math.max(0.62, item.confidence - index * 0.012)
  }))
  const counts = { ...EMPTY_COUNTS }
  detections.forEach((item) => {
    counts[item.class_code] += 1
  })

  return {
    record_id: `${(0x8f1c2d3a + index * 977).toString(16)}4b5c6d7e8f9012345678ab${index}`,
    original_image_url: originalUrl,
    result_image_url: resultUrl,
    detections,
    counts,
    total_detections: detections.length,
    detection_total: detections.length,
    inference_time_ms: Number((28 + index * 3.7).toFixed(1)),
    model_version: 'best.pt',
    created_at: iso(created)
  }
}

const RECORDS = Array.from({ length: 14 }, (_, index) => makeRecord(index))

export async function getHealth() {
  await delay(180)
  return { status: 'ok', model_loaded: true, model_version: 'best.pt', database: 'ok' }
}

export async function detectImage() {
  await delay(1200)
  return { ...makeRecord(0, 4), record_id: `mock${Date.now().toString(16)}`, created_at: iso(new Date()) }
}

export async function getHistory(params = {}) {
  await delay(240)
  const page = Math.max(1, Number(params.page) || 1)
  const pageSize = Math.min(100, Math.max(1, Number(params.page_size) || 20))
  const filtered = params.class_code ? RECORDS.filter((item) => item.counts[params.class_code] > 0) : RECORDS
  const start = (page - 1) * pageSize
  return {
    total: filtered.length,
    page,
    page_size: pageSize,
    items: filtered.slice(start, start + pageSize).map((item) => ({
      record_id: item.record_id,
      original_image_url: item.original_image_url,
      result_image_url: item.result_image_url,
      counts: item.counts,
      detection_total: item.detection_total,
      inference_time_ms: item.inference_time_ms,
      model_version: item.model_version,
      created_at: item.created_at
    }))
  }
}

export async function getHistoryDetail(recordId) {
  await delay(200)
  const found = RECORDS.find((item) => item.record_id === recordId)
  if (!found) throw new Error('检测记录不存在')
  return found
}

export async function getStats() {
  await delay(260)
  const classCounts = { ...EMPTY_COUNTS }
  const dailyMap = new Map()

  RECORDS.forEach((item) => {
    Object.keys(classCounts).forEach((code) => {
      classCounts[code] += item.counts[code] || 0
    })
    const date = item.created_at.slice(0, 10)
    const current = dailyMap.get(date) || { date, records: 0, detections: 0 }
    current.records += 1
    current.detections += item.detection_total
    dailyMap.set(date, current)
  })

  const daily = [...dailyMap.values()].sort((a, b) => a.date.localeCompare(b.date))
  return {
    total_records: RECORDS.length,
    total_detections: RECORDS.reduce((sum, item) => sum + item.detection_total, 0),
    class_counts: classCounts,
    daily
  }
}

export async function downloadReport() {
  await delay(200)
  throw new Error('演示模式未接入 PDF 报告，请连接后端后下载')
}

import { BASE_URL } from '@/api/http'

/** 相对路径图片拼接 BASE_URL；已是绝对地址 / data URI 则原样返回 */
export function resolveImageUrl(path) {
  if (!path) return ''
  if (/^(https?:)?\/\//i.test(path) || path.startsWith('data:') || path.startsWith('blob:')) return path
  const base = BASE_URL || ''
  return `${base}${path.startsWith('/') ? '' : '/'}${path}`
}

/** 2026-12-08T10:31:45+08:00 → 2026-12-08 10:31:45 */
export function formatDateTime(value) {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

/** 检测耗时：35.6 → 35.6 ms */
export function formatMs(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '-'
  const num = Number(value)
  return `${num >= 100 ? num.toFixed(0) : num.toFixed(1)} ms`
}

/** 0.9123 → 91.2% */
export function formatPercent(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '-'
  return `${(Number(value) * 100).toFixed(digits)}%`
}

/** 08f1c2d3...abcd → 8f1c2d3a…abcd */
export function shortId(id) {
  if (!id) return '-'
  const text = String(id)
  return text.length > 14 ? `${text.slice(0, 8)}…${text.slice(-4)}` : text
}

/** 字节数 → 1.2 MB */
export function formatBytes(bytes) {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let value = Number(bytes)
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${value.toFixed(index === 0 ? 0 : 1)} ${units[index]}`
}

/** Date → YYYY-MM-DD */
export function toDateString(date) {
  if (!date) return ''
  const d = date instanceof Date ? date : new Date(date)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

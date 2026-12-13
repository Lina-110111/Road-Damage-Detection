/**
 * 四类病害的统一映射（与后端 class_id / class_code 严格对应，禁止改动顺序）
 */
export const CLASSES = [
  { id: 0, code: 'D00', name: '纵向裂缝', en: 'Longitudinal Crack', color: '#3b82f6', soft: '#e8f0ff' },
  { id: 1, code: 'D10', name: '横向裂缝', en: 'Transverse Crack', color: '#10b981', soft: '#e4f8f1' },
  { id: 2, code: 'D20', name: '龟裂', en: 'Alligator Crack', color: '#f59e0b', soft: '#fdf2df' },
  { id: 3, code: 'D40', name: '坑槽', en: 'Pothole', color: '#ef4444', soft: '#fdeaea' }
]

export const CLASS_CODES = CLASSES.map((item) => item.code)

const byCode = new Map(CLASSES.map((item) => [item.code, item]))
const byName = new Map(CLASSES.map((item) => [item.name, item]))
const byId = new Map(CLASSES.map((item) => [item.id, item]))

export function getClass(code) {
  return byCode.get(code) || byName.get(code) || byId.get(Number(code)) || null
}

/** counts 对象按 D00/D10/D20/D40 顺序展开，缺失键补 0 */
export function expandCounts(counts) {
  return CLASSES.map((item) => ({
    ...item,
    count: Number(counts?.[item.code] ?? 0)
  }))
}

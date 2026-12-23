<template>
  <div class="result">
    <div class="result-meta">
      <div class="meta-item">记录编号<b>{{ shortId(result.record_id) }}</b></div>
      <div class="meta-item">检测时间<b>{{ formatDateTime(result.created_at) }}</b></div>
      <div class="meta-item">推理耗时<b>{{ formatMs(result.inference_time_ms) }}</b></div>
      <div class="meta-item">模型版本<b>{{ result.model_version || '-' }}</b></div>
      <div class="meta-item">病害目标<b>{{ detectionTotal }} 个</b></div>
    </div>

    <div class="count-grid">
      <div
        v-for="item in counts"
        :key="item.code"
        class="count-card"
        :style="{ '--c': item.color, '--cs': item.soft }"
      >
        <div class="count-head">
          <span class="count-code">{{ item.code }}</span>
          <span class="count-name">{{ item.name }}</span>
        </div>
        <div class="count-value">
          {{ item.count }}<small>个</small>
        </div>
      </div>
    </div>

    <div v-if="!detections.length" class="empty-detect">
      <el-icon :size="22"><CircleCheck /></el-icon>
      <div>
        <h4>未检测到病害</h4>
        <p>该图片未识别出四类道路病害，属于正常检测结果。</p>
      </div>
    </div>

    <div class="image-pair">
      <div class="image-frame">
        <span class="frame-tag">原始图片</span>
        <img v-if="originalSrc" :src="originalSrc" alt="原始上传图片" />
        <div v-else class="image-empty">暂无原图</div>
      </div>
      <div class="image-frame">
        <span class="frame-tag">检测结果</span>
        <img v-if="resultSrc" :src="resultSrc" alt="检测结果图片" />
        <div v-else class="image-empty">暂无结果图</div>
      </div>
    </div>

    <el-table v-if="detections.length" :data="detections" class="detect-table" stripe>
      <el-table-column type="index" label="#" width="56" />
      <el-table-column label="病害类别" min-width="150">
        <template #default="{ row }">
          <span
            class="class-badge"
            :style="{ '--badge-color': row.color, '--badge-soft': row.soft }"
          >
            <i></i>{{ row.class_code }} {{ row.class_name }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="置信度" min-width="180">
        <template #default="{ row }">
          <div class="conf">
            <div class="conf-bar">
              <span :style="{ width: `${row.confidence * 100}%`, background: row.color }"></span>
            </div>
            <span class="conf-num">{{ formatPercent(row.confidence) }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="边界框 [x1, y1, x2, y2]" min-width="210">
        <template #default="{ row }">
          <code class="bbox">[{{ row.bbox.join(', ') }}]</code>
        </template>
      </el-table-column>
      <el-table-column label="类别编号" width="100" align="center">
        <template #default="{ row }">
          <span class="muted">class_id={{ row.class_id }}</span>
        </template>
      </el-table-column>
    </el-table>

    <div class="result-actions">
      <el-button type="primary" :loading="downloading" :disabled="!result.record_id" @click="handleDownload">
        <el-icon><Download /></el-icon>下载 PDF 报告
      </el-button>
      <el-button @click="copyId">
        <el-icon><DocumentCopy /></el-icon>{{ copied ? '已复制记录编号' : '复制记录编号' }}
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { CircleCheck, DocumentCopy, Download } from '@element-plus/icons-vue'
import { downloadReport } from '@/api'
import { expandCounts, getClass } from '@/constants/classes'
import { formatDateTime, formatMs, formatPercent, resolveImageUrl, shortId } from '@/utils/format'

const props = defineProps({
  result: { type: Object, required: true }
})

const downloading = ref(false)
const copied = ref(false)

const counts = computed(() => expandCounts(props.result?.counts))
const originalSrc = computed(() => resolveImageUrl(props.result?.original_image_url))
const resultSrc = computed(() => resolveImageUrl(props.result?.result_image_url))

const detections = computed(() =>
  (props.result?.detections || []).map((item) => {
    const meta = getClass(item.class_code) || getClass(item.class_name) || {}
    return {
      ...item,
      color: meta.color || '#2563eb',
      soft: meta.soft || '#eef2ff',
      class_name: item.class_name || meta.name || '-'
    }
  })
)

const detectionTotal = computed(() =>
  Number(props.result?.total_detections ?? props.result?.detection_total ?? detections.value.length)
)

async function handleDownload() {
  downloading.value = true
  try {
    const blob = await downloadReport(props.result.record_id)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `道路病害检测报告_${props.result.record_id}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success('报告已开始下载')
  } catch (error) {
    ElMessage.error(error.message || '报告下载失败')
  } finally {
    downloading.value = false
  }
}

async function copyId() {
  try {
    await navigator.clipboard.writeText(props.result.record_id)
    copied.value = true
    ElMessage.success('记录编号已复制')
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    ElMessage.warning('复制失败，请手动选择记录编号')
  }
}
</script>

<style scoped>
.result-meta {
  margin-bottom: 16px;
}

.count-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}

.count-card {
  padding: 14px 16px;
  border-radius: 12px;
  background: var(--cs);
  border: 1px solid color-mix(in srgb, var(--c) 18%, transparent);
}

.count-head {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--c);
}

.count-code {
  padding: 1px 6px;
  border-radius: 5px;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  background: color-mix(in srgb, var(--c) 16%, #fff);
}

.count-name {
  color: var(--ink-700);
}

.count-value {
  margin-top: 8px;
  font-size: 24px;
  font-weight: 700;
  color: var(--c);
}

.count-value small {
  margin-left: 3px;
  font-size: 11px;
  font-weight: 500;
  color: var(--ink-400);
}

.image-pair {
  margin-bottom: 18px;
}

.empty-detect {
  margin-bottom: 18px;
}

.detect-table {
  border-radius: 10px;
  overflow: hidden;
}

.conf {
  display: flex;
  align-items: center;
  gap: 10px;
}

.conf-bar {
  flex: 1;
  height: 6px;
  border-radius: 999px;
  background: #eef2f8;
  overflow: hidden;
}

.conf-bar span {
  display: block;
  height: 100%;
  border-radius: 999px;
}

.conf-num {
  width: 46px;
  font-size: 12px;
  color: var(--ink-700);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.bbox {
  font-size: 12px;
  color: #475569;
  background: #f4f6fb;
  padding: 2px 8px;
  border-radius: 6px;
}

.muted {
  font-size: 12px;
  color: var(--ink-400);
}

.result-actions {
  display: flex;
  gap: 10px;
  margin-top: 18px;
}

@media (max-width: 1180px) {
  .count-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>

<template>
  <div class="history-view">
    <section class="panel">
      <div class="panel-head">
        <h3 class="panel-title">筛选条件</h3>
        <span class="panel-hint">筛选条件变化后自动回到第 1 页</span>
      </div>
      <div class="filters">
        <div class="filter-item">
          <label>病害类别</label>
          <el-select v-model="filters.classCode" placeholder="全部类别" clearable style="width: 168px">
            <el-option v-for="item in CLASSES" :key="item.code" :label="`${item.code} ${item.name}`" :value="item.code" />
          </el-select>
        </div>
        <div class="filter-item">
          <label>检测日期</label>
          <el-date-picker
            v-model="filters.range"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 280px"
          />
        </div>
        <div class="filter-actions">
          <el-button type="primary" :loading="loading" @click="handleSearch">
            <el-icon><Search /></el-icon>查询
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h3 class="panel-title">检测记录</h3>
        <span class="panel-hint">共 {{ total }} 条记录</span>
      </div>

      <el-table
        v-loading="loading"
        :data="rows"
        row-key="record_id"
        class="history-table"
        empty-text="暂无检测记录"
        @row-click="openDetail"
      >
        <el-table-column label="预览" width="88">
          <template #default="{ row }">
            <div class="thumb">
              <img v-if="row.thumb" :src="row.thumb" alt="检测缩略图" />
              <span v-else class="thumb-empty">无图</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="记录编号" width="140">
          <template #default="{ row }">
            <code class="record-id">{{ shortId(row.record_id) }}</code>
          </template>
        </el-table-column>
        <el-table-column label="检测时间" width="168">
          <template #default="{ row }">
            <span class="time">{{ formatDateTime(row.created_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="病害分布" min-width="250">
          <template #default="{ row }">
            <div class="chips">
              <span
                v-for="item in row.counts"
                :key="item.code"
                class="count-chip"
                :style="{ '--chip-color': item.color, '--chip-soft': item.soft }"
              >
                {{ item.code }} {{ item.count }}
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="目标数" width="82" align="center">
          <template #default="{ row }">
            <b class="total-num">{{ row.detection_total }}</b>
          </template>
        </el-table-column>
        <el-table-column label="推理耗时" width="96">
          <template #default="{ row }">
            <span class="muted">{{ formatMs(row.inference_time_ms) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="152" align="right">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click.stop="openDetail(row)">查看详情</el-button>
            <el-button text type="primary" size="small" @click.stop="downloadPdf(row)">PDF</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @current-change="loadHistory"
          @size-change="handleSizeChange"
        />
      </div>
    </section>

    <el-dialog
      v-model="dialogVisible"
      title="检测详情"
      width="1060px"
      top="6vh"
      destroy-on-close
    >
      <div v-loading="detailLoading" class="detail-wrap">
        <DetectionResult v-if="detail" :result="detail" />
        <el-empty v-else-if="!detailLoading" description="未能加载检测详情" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import DetectionResult from '@/components/DetectionResult.vue'
import { downloadReport, getHistory, getHistoryDetail } from '@/api'
import { CLASSES, expandCounts } from '@/constants/classes'
import { formatDateTime, formatMs, resolveImageUrl, shortId } from '@/utils/format'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const filters = reactive({ classCode: '', range: [] })

const dialogVisible = ref(false)
const detailLoading = ref(false)
const detail = ref(null)

async function loadHistory() {
  loading.value = true
  try {
    const data = await getHistory({
      page: page.value,
      page_size: pageSize.value,
      class_code: filters.classCode || undefined,
      start_date: filters.range?.[0],
      end_date: filters.range?.[1]
    })
    total.value = data.total || 0
    rows.value = (data.items || []).map((item) => ({
      ...item,
      detection_total: item.detection_total ?? item.total_detections ?? 0,
      counts: expandCounts(item.counts),
      thumb: resolveImageUrl(item.result_image_url || item.original_image_url)
    }))
  } catch (error) {
    rows.value = []
    total.value = 0
    ElMessage.error(error.message || '历史记录加载失败')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadHistory()
}

function handleReset() {
  filters.classCode = ''
  filters.range = []
  page.value = 1
  loadHistory()
}

function handleSizeChange() {
  page.value = 1
  loadHistory()
}

async function openDetail(row) {
  dialogVisible.value = true
  detailLoading.value = true
  detail.value = null
  try {
    detail.value = await getHistoryDetail(row.record_id)
  } catch (error) {
    ElMessage.error(error.message || '详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

async function downloadPdf(row) {
  try {
    const blob = await downloadReport(row.record_id)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `道路病害检测报告_${row.record_id}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success('报告已开始下载')
  } catch (error) {
    ElMessage.error(error.message || '报告下载失败')
  }
}

onMounted(loadHistory)
</script>

<style scoped>
.filters {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 16px;
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.filter-item label {
  font-size: 12px;
  color: var(--ink-500);
}

.filter-actions {
  display: flex;
  gap: 8px;
  margin-left: auto;
}

.history-table {
  cursor: pointer;
}

.thumb {
  width: 68px;
  height: 50px;
  border-radius: 8px;
  overflow: hidden;
  background: #eef2f8;
  display: grid;
  place-items: center;
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.thumb-empty {
  font-size: 11px;
  color: var(--ink-400);
}

.record-id {
  font-size: 12px;
  color: #475569;
  background: #f4f6fb;
  padding: 2px 7px;
  border-radius: 6px;
}

.time {
  font-size: 12.5px;
  color: var(--ink-700);
}

.chips {
  display: flex;
  flex-wrap: nowrap;
  gap: 5px;
}

.total-num {
  font-size: 13.5px;
  color: var(--ink-900);
}

.muted {
  font-size: 12.5px;
  color: var(--ink-500);
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.detail-wrap {
  min-height: 220px;
}
</style>

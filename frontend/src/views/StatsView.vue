<template>
  <div class="stats-view">
    <section class="panel">
      <div class="panel-head">
        <h3 class="panel-title">统计概览</h3>
        <div class="filter-actions">
          <el-date-picker
            v-model="range"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 260px"
            @change="loadStats"
          />
          <el-button :loading="loading" @click="loadStats">
            <el-icon><Refresh /></el-icon>刷新
          </el-button>
        </div>
      </div>

      <div v-loading="loading" class="grid-4">
        <div class="kpi" style="--kpi-color: #2563eb; --kpi-soft: #e8f0ff">
          <div class="kpi-top">
            <span class="kpi-icon"><el-icon><Tickets /></el-icon></span>
            检测记录总数
          </div>
          <div class="kpi-value">{{ summary.total_records }}<small>条</small></div>
          <p class="kpi-sub">统计区间内已完成检测的次数</p>
        </div>

        <div class="kpi" style="--kpi-color: #7c3aed; --kpi-soft: #f2ecff">
          <div class="kpi-top">
            <span class="kpi-icon"><el-icon><Aim /></el-icon></span>
            病害目标总数
          </div>
          <div class="kpi-value">{{ summary.total_detections }}<small>个</small></div>
          <p class="kpi-sub">四类病害检测目标累计数量</p>
        </div>

        <div class="kpi" style="--kpi-color: #0ea5a5; --kpi-soft: #e2f7f7">
          <div class="kpi-top">
            <span class="kpi-icon"><el-icon><DataLine /></el-icon></span>
            平均每张目标数
          </div>
          <div class="kpi-value">{{ avgPerRecord }}<small>个/张</small></div>
          <p class="kpi-sub">总目标数 / 检测记录数</p>
        </div>

        <div class="kpi" :style="{ '--kpi-color': topClass.color, '--kpi-soft': topClass.soft }">
          <div class="kpi-top">
            <span class="kpi-icon"><el-icon><Warning /></el-icon></span>
            最高发病害
          </div>
          <div class="kpi-value is-text">{{ topClass.name }}</div>
          <p class="kpi-sub">共 {{ topClass.count }} 个 · 占比 {{ topClass.percent.toFixed(1) }}%</p>
        </div>
      </div>
    </section>

    <div class="chart-grid">
      <section class="panel">
        <div class="panel-head">
          <h3 class="panel-title">四类病害占比</h3>
          <span class="panel-hint">class_counts</span>
        </div>
        <EChart v-if="hasData" :option="pieOption" height="336px" />
        <el-empty v-else description="暂无统计数据" :image-size="80" />
      </section>

      <section class="panel">
        <div class="panel-head">
          <h3 class="panel-title">按日检测趋势</h3>
          <span class="panel-hint">daily · 记录数 / 目标数</span>
        </div>
        <EChart v-if="hasDaily" :option="trendOption" height="336px" />
        <el-empty v-else description="暂无按日统计数据" :image-size="80" />
      </section>
    </div>

    <section class="panel">
      <div class="panel-head">
        <h3 class="panel-title">类别明细</h3>
        <span class="panel-hint">class_counts 固定四项，缺省补 0</span>
      </div>
      <div class="rank-list">
        <div v-for="item in classRows" :key="item.code" class="rank-item">
          <span class="class-badge" :style="{ '--badge-color': item.color, '--badge-soft': item.soft }">
            <i></i>{{ item.code }} {{ item.name }}
          </span>
          <div class="rank-bar">
            <span :style="{ width: `${item.percent}%`, background: item.color }"></span>
          </div>
          <span class="rank-value">{{ item.count }} 个 · {{ item.percent.toFixed(1) }}%</span>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Aim, DataLine, Refresh, Tickets, Warning } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import EChart from '@/components/EChart.vue'
import { getStats } from '@/api'
import { expandCounts } from '@/constants/classes'

const loading = ref(false)
const range = ref([])
const summary = ref({
  total_records: 0,
  total_detections: 0,
  class_counts: { D00: 0, D10: 0, D20: 0, D40: 0 },
  daily: []
})

const classRows = computed(() => {
  const rows = expandCounts(summary.value.class_counts)
  const total = rows.reduce((sum, item) => sum + item.count, 0)
  return rows.map((item) => ({
    ...item,
    percent: total ? (item.count / total) * 100 : 0
  }))
})

const hasData = computed(() => classRows.value.some((item) => item.count > 0))
const hasDaily = computed(() => (summary.value.daily?.length || 0) > 0)

const avgPerRecord = computed(() => {
  const total = summary.value.total_records || 0
  if (!total) return '0.0'
  return (summary.value.total_detections / total).toFixed(1)
})

const topClass = computed(() => {
  const sorted = [...classRows.value].sort((a, b) => b.count - a.count)
  const first = sorted[0]
  if (!first || first.count === 0) {
    return { name: '暂无数据', count: 0, percent: 0, color: '#64748b', soft: '#eef2f8' }
  }
  return first
})

const pieOption = computed(() => ({
  title: {
    text: String(summary.value.total_detections),
    subtext: '病害目标总数',
    left: 'center',
    top: '35%',
    textStyle: { fontSize: 26, fontWeight: 700, color: '#0b1220' },
    subtextStyle: { fontSize: 11, color: '#94a3b8' }
  },
  tooltip: {
    trigger: 'item',
    backgroundColor: 'rgba(15, 23, 42, 0.92)',
    borderWidth: 0,
    textStyle: { color: '#fff', fontSize: 12 },
    formatter: '{b}：{c} 个（{d}%）'
  },
  legend: {
    bottom: 0,
    icon: 'circle',
    itemWidth: 8,
    itemHeight: 8,
    itemGap: 18,
    textStyle: { color: '#64748b', fontSize: 12 }
  },
  series: [
    {
      type: 'pie',
      radius: ['46%', '68%'],
      center: ['50%', '44%'],
      itemStyle: { borderColor: '#fff', borderWidth: 3, borderRadius: 8 },
      label: { show: false },
      labelLine: { show: false },
      emphasis: {
        scaleSize: 6,
        label: {
          show: true,
          fontSize: 13,
          fontWeight: 600,
          color: '#0b1220',
          formatter: '{b}\n{d}%'
        }
      },
      data: classRows.value.map((item) => ({
        name: `${item.name} ${item.code}`,
        value: item.count,
        itemStyle: { color: item.color }
      }))
    }
  ]
}))

const trendOption = computed(() => {
  const daily = summary.value.daily || []
  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(15, 23, 42, 0.92)',
      borderWidth: 0,
      textStyle: { color: '#fff', fontSize: 12 }
    },
    legend: {
      right: 0,
      top: 0,
      icon: 'roundRect',
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: '#64748b', fontSize: 12 }
    },
    grid: { left: 4, right: 24, top: 44, bottom: 4, containLabel: true },
    xAxis: {
      type: 'category',
      data: daily.map((item) => item.date.slice(5)),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#e2e8f2' } },
      axisLabel: { color: '#94a3b8', fontSize: 11 }
    },
    yAxis: [
      {
        type: 'value',
        axisLabel: { color: '#94a3b8', fontSize: 11 },
        splitLine: { lineStyle: { color: '#eef2f8' } }
      },
      {
        type: 'value',
        axisLabel: { color: '#94a3b8', fontSize: 11 },
        splitLine: { show: false }
      }
    ],
    series: [
      {
        name: '检测记录',
        type: 'bar',
        barWidth: 16,
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#60a5fa' },
            { offset: 1, color: '#2563eb' }
          ])
        },
        data: daily.map((item) => item.records)
      },
      {
        name: '病害目标',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        symbolSize: 7,
        lineStyle: { width: 3, color: '#7c3aed' },
        itemStyle: { color: '#7c3aed', borderColor: '#fff', borderWidth: 2 },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(124, 58, 237, 0.16)' },
            { offset: 1, color: 'rgba(124, 58, 237, 0)' }
          ])
        },
        data: daily.map((item) => item.detections)
      }
    ]
  }
})

async function loadStats() {
  loading.value = true
  try {
    const data = await getStats({
      start_date: range.value?.[0],
      end_date: range.value?.[1]
    })
    summary.value = {
      total_records: data.total_records || 0,
      total_detections: data.total_detections || 0,
      class_counts: data.class_counts || { D00: 0, D10: 0, D20: 0, D40: 0 },
      daily: data.daily || []
    }
  } catch (error) {
    ElMessage.error(error.message || '统计数据加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadStats)
</script>

<style scoped>
.filter-actions {
  display: flex;
  gap: 8px;
}

.chart-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr);
  gap: 18px;
  margin-top: 18px;
}

.rank-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.rank-item {
  display: flex;
  align-items: center;
  gap: 14px;
}

.rank-bar {
  flex: 1;
  height: 8px;
  border-radius: 999px;
  background: #f1f5fa;
  overflow: hidden;
}

.rank-bar span {
  display: block;
  height: 100%;
  border-radius: 999px;
  transition: width 0.4s ease;
}

.rank-value {
  width: 132px;
  text-align: right;
  font-size: 12px;
  color: var(--ink-500);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

@media (max-width: 1180px) {
  .chart-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

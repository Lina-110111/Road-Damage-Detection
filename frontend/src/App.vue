<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-mark">
          <svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round">
            <path d="M5 21 9 3M19 21 15 3" />
            <path d="M12 6v3M12 12v3M12 18v3" stroke-dasharray="1 3" />
          </svg>
        </span>
        <div>
          <h2 class="brand-title">道路病害智能检测</h2>
          <p class="brand-sub">Road Damage Detection</p>
        </div>
      </div>

      <nav class="nav">
        <p class="nav-label">功能导航</p>
        <router-link
          v-for="item in navs"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: route.path === item.path }"
        >
          <el-icon :size="17"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="side-foot">
        <div class="status-card">
          <div class="status-row">
            <span class="status-dot" :class="state"></span>
            服务状态
            <span class="status-value">{{ stateText }}</span>
          </div>
          <div class="status-row">
            <span class="status-dot" :class="health?.database === 'ok' ? 'ok' : 'warn'"></span>
            数据库
            <span class="status-value">{{ health?.database || '-' }}</span>
          </div>
          <div class="status-row">
            <span class="status-dot" :class="modelReady ? 'ok' : 'warn'"></span>
            模型权重
            <span class="status-value">{{ health?.model_version || '-' }}</span>
          </div>
          <el-button
            size="small"
            text
            class="status-refresh"
            :loading="loading"
            @click="refreshHealth"
          >
            刷新状态
          </el-button>
        </div>
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <h1>{{ route.meta.title }}</h1>
          <p>{{ route.meta.subtitle }}</p>
        </div>
        <div class="topbar-right">
          <span v-if="USE_MOCK" class="chip chip-demo">演示模式</span>
          <span class="chip" :title="apiLabel">接口 {{ apiLabel }}</span>
        </div>
      </header>

      <router-view />

      <footer class="page-foot">
        基于 YOLO 的道路病害智能检测与辅助分析系统 · 检测类别：纵向裂缝 D00 / 横向裂缝 D10 / 龟裂 D20 / 坑槽 D40
      </footer>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { DataAnalysis, Clock, UploadFilled } from '@element-plus/icons-vue'
import { useHealth } from '@/composables/useHealth'
import { USE_MOCK } from '@/api'
import { BASE_URL } from '@/api/http'

const route = useRoute()
const { health, loading, state, stateText, modelReady, refreshHealth } = useHealth()

const navs = [
  { path: '/', label: '检测中心', icon: UploadFilled },
  { path: '/history', label: '检测历史', icon: Clock },
  { path: '/stats', label: '统计分析', icon: DataAnalysis }
]

const apiLabel = computed(() => (USE_MOCK ? '本地演示数据' : BASE_URL || '同源代理'))

onMounted(refreshHealth)
</script>

<style scoped>
.status-refresh {
  width: 100%;
  margin-top: 10px;
  color: rgba(198, 212, 255, 0.7);
  background: rgba(255, 255, 255, 0.06);
}

.status-refresh:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.12);
}
</style>

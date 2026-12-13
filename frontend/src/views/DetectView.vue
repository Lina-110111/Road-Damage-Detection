<template>
  <div class="detect-view">
    <el-alert
      v-if="healthError"
      class="notice"
      type="error"
      :closable="false"
      show-icon
      title="后端服务未连接"
      :description="`${healthError} 请启动后端服务后刷新页面，或用 npm run dev:mock 预览界面。`"
    />
    <el-alert
      v-else-if="health && !modelReady"
      class="notice"
      type="warning"
      :closable="false"
      show-icon
      title="模型权重未就绪"
      description="后端 /api/health 返回 model_loaded=false，检测按钮已禁用。请联系后端同学确认 backend/weights/best.pt 是否已交付。"
    />

    <section class="panel">
      <div class="panel-head">
        <h3 class="panel-title">图片检测</h3>
        <span class="panel-hint">上传前本地校验格式与大小，后端会二次校验</span>
      </div>

      <div class="upload-layout">
        <div class="upload-main">
          <el-upload
        v-show="!file"
        ref="uploadRef"
        drag
        :auto-upload="false"
        :show-file-list="false"
        :disabled="detecting"
        accept=".jpg,.jpeg,.png,image/jpeg,image/png"
        :on-change="handleFileChange"
      >
        <div class="drop-inner">
          <span class="drop-icon">
            <el-icon :size="26"><UploadFilled /></el-icon>
          </span>
          <p class="drop-title">拖拽图片到此处，或<em>点击选择文件</em></p>
          <p class="drop-hint">支持 JPG / JPEG / PNG，单张不超过 10MB</p>
        </div>
      </el-upload>

      <transition name="fade">
        <div v-if="file" class="selected">
          <div class="thumb">
            <img :src="previewUrl" alt="待检测图片预览" />
          </div>
          <div class="selected-info">
            <p class="file-name">{{ file.name }}</p>
            <p class="file-meta">{{ formatBytes(file.size) }} · {{ file.type || '未知格式' }}</p>
            <div class="selected-actions">
              <el-button
                type="primary"
                :loading="detecting"
                :disabled="!modelReady && !USE_MOCK"
                @click="startDetect"
              >
                <el-icon v-if="!detecting"><VideoPlay /></el-icon>
                {{ detecting ? '检测中…' : '开始检测' }}
              </el-button>
              <el-button :disabled="detecting" @click="resetFile">重新选择</el-button>
            </div>
            <el-progress v-if="detecting" class="progress" :percentage="progress" :stroke-width="8" />
            <p v-if="detecting" class="phase">
              {{ progress < 100 ? '正在上传图片…' : '模型推理中，请稍候…' }}
            </p>
          </div>
        </div>
        </transition>
        </div>

        <aside class="upload-side">
          <p class="side-title">检测类别</p>
          <div class="class-list">
            <div v-for="item in CLASSES" :key="item.code" class="class-item">
              <span class="dot" :style="{ background: item.color }"></span>
              <div class="class-text">
                <p class="class-name">{{ item.name }}</p>
                <p class="class-en">{{ item.en }}</p>
              </div>
              <span class="class-code">{{ item.code }}</span>
            </div>
          </div>
          <p class="side-note">模型：YOLO（Ultralytics）· 输出类别、置信度与边界框，无明显病害同样返回 200。</p>
        </aside>
      </div>
    </section>

    <section v-if="result" class="panel">
      <div class="panel-head">
        <h3 class="panel-title">检测结果</h3>
        <div class="head-actions">
          <span class="panel-hint">结果字段与历史详情一致</span>
          <el-button text type="primary" size="small" @click="goHistory">查看历史记录 →</el-button>
        </div>
      </div>
      <DetectionResult :result="result" />
    </section>

    <section v-else class="panel placeholder">
      <div class="placeholder-inner">
        <span class="ph-icon">
          <el-icon :size="24"><Picture /></el-icon>
        </span>
        <p class="ph-title">检测结果将展示在这里</p>
        <p class="ph-text">上传道路图片后，可查看原图与标注结果图、四类病害数量、置信度和边界框，并导出 PDF 报告。</p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Picture, UploadFilled, VideoPlay } from '@element-plus/icons-vue'
import DetectionResult from '@/components/DetectionResult.vue'
import { detectImage, USE_MOCK } from '@/api'
import { CLASSES } from '@/constants/classes'
import { useHealth } from '@/composables/useHealth'
import { formatBytes } from '@/utils/format'

const MAX_SIZE = 10 * 1024 * 1024
const ALLOWED_TYPES = ['image/jpeg', 'image/png']
const ALLOWED_EXT = /\.(jpe?g|png)$/i

const router = useRouter()
const { health, error: healthError, modelReady, refreshHealth } = useHealth()

const uploadRef = ref(null)
const file = ref(null)
const previewUrl = ref('')
const detecting = ref(false)
const progress = ref(0)
const result = ref(null)

const canDetect = computed(() => Boolean(file.value) && !detecting.value && (modelReady.value || USE_MOCK))

function handleFileChange(uploadFile) {
  const raw = uploadFile.raw
  if (!raw) return

  const validType = ALLOWED_TYPES.includes(raw.type) || (!raw.type && ALLOWED_EXT.test(raw.name))
  if (!validType) {
    ElMessage.error('仅支持 JPG / JPEG / PNG 格式的图片')
    uploadRef.value?.clearFiles()
    return
  }
  if (!ALLOWED_EXT.test(raw.name) && raw.type !== 'image/png') {
    ElMessage.error('仅支持 JPG / JPEG / PNG 格式的图片')
    uploadRef.value?.clearFiles()
    return
  }
  if (raw.size > MAX_SIZE) {
    ElMessage.error('图片不能超过 10MB')
    uploadRef.value?.clearFiles()
    return
  }

  revokePreview()
  file.value = raw
  previewUrl.value = URL.createObjectURL(raw)
  result.value = null
  progress.value = 0
}

async function startDetect() {
  if (!canDetect.value) return
  detecting.value = true
  progress.value = 0
  try {
    const data = await detectImage(file.value, (percent) => {
      progress.value = percent
    })
    progress.value = 100
    result.value = data
    const total = Number(data.total_detections ?? data.detections?.length ?? 0)
    if (total === 0) {
      ElMessage.success('检测完成：未检测到病害')
    } else {
      ElMessage.success(`检测完成：识别到 ${total} 个病害目标`)
    }
    refreshHealth?.()
  } catch (error) {
    ElMessage.error(error.message || '检测失败，请稍后重试')
    if (error.status === 503) refreshHealth?.()
  } finally {
    detecting.value = false
  }
}

function resetFile() {
  revokePreview()
  file.value = null
  previewUrl.value = ''
  result.value = null
  progress.value = 0
  uploadRef.value?.clearFiles()
}

function revokePreview() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
}

function goHistory() {
  router.push('/history')
}

onMounted(() => {
  refreshHealth?.()
})

onBeforeUnmount(revokePreview)
</script>

<style scoped>
.notice {
  margin-bottom: 16px;
  border-radius: 12px;
}

.upload-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 18px;
}

.upload-main {
  display: flex;
  flex-direction: column;
}

.upload-main :deep(.el-upload) {
  display: flex;
  flex: 1;
}

.upload-main :deep(.el-upload-dragger) {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  min-height: 236px;
}

.drop-inner {
  padding: 18px 12px;
}

.drop-icon {
  display: inline-grid;
  place-items: center;
  width: 54px;
  height: 54px;
  margin-bottom: 10px;
  border-radius: 16px;
  color: #fff;
  background: linear-gradient(135deg, #3b82f6, #7c3aed);
  box-shadow:
    0 16px 30px -16px rgba(59, 130, 246, 0.7),
    inset 0 1px 0 rgba(255, 255, 255, 0.35);
}

.drop-title {
  margin: 0;
  font-size: 14px;
  color: var(--ink-700);
}

.drop-title em {
  margin-left: 2px;
  font-style: normal;
  font-weight: 600;
  color: var(--brand);
}

.drop-hint {
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--ink-400);
}

.selected {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 16px 18px;
  border-radius: 14px;
  background: linear-gradient(120deg, #f8faff, #f5f8ff);
  border: 1px solid var(--line);
}

.thumb {
  flex: 0 0 168px;
  width: 168px;
  height: 126px;
  border-radius: 10px;
  overflow: hidden;
  background: #eef2f8;
  border: 1px solid #e6ecf6;
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.selected-info {
  flex: 1;
  min-width: 0;
}

.file-name {
  margin: 0;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink-900);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-meta {
  margin: 4px 0 10px;
  font-size: 12px;
  color: var(--ink-400);
}

.selected-actions {
  display: flex;
  gap: 8px;
}

.progress {
  margin-top: 12px;
}

.phase {
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--ink-500);
}

.upload-side {
  padding: 16px;
  border-radius: 12px;
  background: linear-gradient(180deg, #f9fbff, #f5f7fd);
  border: 1px solid var(--line);
}

.side-title {
  margin: 0 0 12px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink-700);
}

.class-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.class-item {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 10px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid #eef2f9;
}

.class-item .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.class-text {
  flex: 1;
  min-width: 0;
}

.class-name {
  margin: 0;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink-900);
}

.class-en {
  margin: 2px 0 0;
  font-size: 10.5px;
  color: var(--ink-400);
}

.class-code {
  font-size: 11px;
  color: var(--ink-500);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}

.side-note {
  margin: 12px 0 0;
  font-size: 11.5px;
  line-height: 1.6;
  color: var(--ink-400);
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.placeholder-inner {
  display: grid;
  place-items: center;
  gap: 6px;
  padding: 26px 12px 30px;
  text-align: center;
}

.ph-icon {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  color: var(--brand);
  background: var(--brand-soft);
}

.ph-title {
  margin: 6px 0 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--ink-700);
}

.ph-text {
  margin: 0;
  max-width: 460px;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-400);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>

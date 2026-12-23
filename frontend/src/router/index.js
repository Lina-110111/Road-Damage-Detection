import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'detect',
    component: () => import('@/views/DetectView.vue'),
    meta: { title: '检测中心', subtitle: '上传道路图片，实时输出病害类别、置信度与边界框' }
  },
  {
    path: '/history',
    name: 'history',
    component: () => import('@/views/HistoryView.vue'),
    meta: { title: '检测历史', subtitle: '按类别与日期检索历史记录，查看单次检测详情' }
  },
  {
    path: '/stats',
    name: 'stats',
    component: () => import('@/views/StatsView.vue'),
    meta: { title: '统计分析', subtitle: '四类病害分布与按日检测趋势' }
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 道路病害智能检测系统` : '道路病害智能检测系统'
})

export default router

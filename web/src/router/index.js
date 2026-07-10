import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/chat',
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { title: '登录', icon: 'User' },
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/chat/ChatView.vue'),
    meta: { title: '智能问答', icon: 'ChatDotRound' },
  },
  {
    path: '/graph',
    name: 'Graph',
    component: () => import('@/views/graph/GraphExplorer.vue'),
    meta: { title: '知识图谱', icon: 'Share' },
  },
  {
    path: '/entity/:type?/:id?',
    name: 'EntityDetail',
    component: () => import('@/views/entity/EntityDetail.vue'),
    meta: { title: '实体详情', icon: 'Document' },
  },
  {
    path: '/case',
    name: 'CaseAnalysis',
    component: () => import('@/views/case/CaseAnalysis.vue'),
    meta: { title: '病例教学', icon: 'FirstAidKit' },
  },
  {
    path: '/admin',
    name: 'Admin',
    redirect: '/admin/herbs',
    meta: { title: '中医药知识', icon: 'Setting' },
    children: [
      {
        path: 'herbs',
        name: 'AdminHerbs',
        component: () => import('@/views/admin/HerbManager.vue'),
        meta: { title: '药材管理', parent: 'Admin' },
      },
      {
        path: 'prescriptions',
        name: 'AdminPrescriptions',
        component: () => import('@/views/admin/PrescriptionManager.vue'),
        meta: { title: '方剂管理', parent: 'Admin' },
      },
      {
        path: 'symptoms',
        name: 'AdminSymptoms',
        component: () => import('@/views/admin/EntityManager.vue'),
        props: { entityType: 'symptom', typeLabel: '症状' },
        meta: { title: '症状管理', parent: 'Admin' },
      },
      {
        path: 'syndromes',
        name: 'AdminSyndromes',
        component: () => import('@/views/admin/EntityManager.vue'),
        props: { entityType: 'syndrome', typeLabel: '证候' },
        meta: { title: '证候管理', parent: 'Admin' },
      },
      {
        path: 'literature',
        name: 'AdminLiterature',
        component: () => import('@/views/admin/EntityManager.vue'),
        props: { entityType: 'literature', typeLabel: '文献' },
        meta: { title: '文献管理', parent: 'Admin' },
      },
      {
        path: 'logs',
        name: 'AdminLogs',
        component: () => import('@/views/admin/ChatLogs.vue'),
        meta: { title: '问答记录', parent: 'Admin' },
      },
      {
        path: 'cases',
        name: 'AdminCases',
        component: () => import('@/views/admin/MedicalCaseList.vue'),
        meta: { title: '病例记录', parent: 'Admin' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫：未登录不能访问中医药知识
router.beforeEach((to, from, next) => {
  if (to.path.startsWith('/admin')) {
    const user = JSON.parse(localStorage.getItem('tcm_user') || 'null')
    if (!user) return next('/login')
  }
  next()
})

export default router

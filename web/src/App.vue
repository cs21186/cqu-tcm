<template>
  <div class="app-layout">
    <!-- 侧边栏 -->
    <aside class="app-sidebar">
      <div class="logo">
        <el-icon class="logo-icon"><Sunny /></el-icon>
        中医药智能体
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        @select="onMenuSelect"
      >
        <el-menu-item index="/chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>智能问答</span>
        </el-menu-item>
        <el-menu-item index="/graph">
          <el-icon><Share /></el-icon>
          <span>知识图谱</span>
        </el-menu-item>
        <el-menu-item index="/case">
          <el-icon><FirstAidKit /></el-icon>
          <span>病例教学</span>
        </el-menu-item>
        <el-sub-menu index="/admin" v-if="auth.isLoggedIn">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>中医药知识</span>
          </template>
          <el-menu-item index="/admin/herbs">药材管理</el-menu-item>
          <el-menu-item index="/admin/prescriptions">方剂管理</el-menu-item>
          <el-menu-item index="/admin/symptoms">症状管理</el-menu-item>
          <el-menu-item index="/admin/syndromes">证候管理</el-menu-item>
          <el-menu-item index="/admin/literature">文献管理</el-menu-item>
          <el-menu-item index="/admin/logs">问答记录</el-menu-item>
          <el-menu-item index="/admin/cases">病例记录</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </aside>

    <!-- 主内容区 -->
    <div class="app-main">
      <header class="app-header">
        <span class="page-title">{{ pageTitle }}</span>
        <div class="header-right">
          <template v-if="auth.isLoggedIn">
            <span style="font-size:13px;color:#666;">{{ auth.user?.username }}</span>
            <el-tag size="small" :type="auth.isAdmin ? 'danger' : 'success'">{{ auth.isAdmin ? '管理员' : '用户' }}</el-tag>
            <el-button size="small" text @click="auth.logout()">退出</el-button>
          </template>
          <el-button v-else size="small" @click="$router.push('/login')">登录</el-button>
        </div>
      </header>
      <main class="app-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const activeMenu = computed(() => {
  if (route.path.startsWith('/admin')) return '/admin'
  return route.path
})

const pageTitle = computed(() => {
  if (route.meta?.title) return route.meta.title
  if (route.path.startsWith('/admin/')) {
    const map = { herbs:'药材管理', prescriptions:'方剂管理', symptoms:'症状管理',
                  syndromes:'证候管理', literature:'文献管理', logs:'问答记录', cases:'病例记录' }
    const key = route.path.split('/').pop()
    return map[key] || '中医药知识'
  }
  return '中医药诊疗智能体'
})

function onMenuSelect(index) {
  // 预留
}
</script>

<style>
.el-pager li {
  font-weight: normal !important;
}
.el-pager li.active,
.el-pager li.is-active {
  color: #333 !important;
  background-color: transparent !important;
  border: 1px solid #ddd !important;
}
</style>

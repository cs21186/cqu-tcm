<template>
  <div>
    <div class="toolbar">
      <h3>问答对话记录</h3>
      <el-button v-if="viewMode === 'sessions'" size="small" @click="viewMode='users'; selectedUser=null">
        <el-icon><ArrowLeft /></el-icon> 返回用户列表
      </el-button>
      <el-button v-if="viewMode === 'sessions'" type="danger" :disabled="!selectedIds.length" @click="batchDeleteSessions">
        <el-icon><Delete /></el-icon> 批量删除
      </el-button>
    </div>

    <!-- 用户列表视图 -->
    <template v-if="viewMode === 'users'">
      <el-table :data="userSummary" v-loading="loadingUsers" stripe style="width:100%;">
        <el-table-column prop="username" label="用户" min-width="140">
          <template #default="{row}">
            <el-icon style="margin-right:4px;"><User /></el-icon>
            <strong>{{ row.username }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="session_count" label="会话数" width="90" align="center" />
        <el-table-column prop="total_messages" label="消息总数" width="90" align="center" />
        <el-table-column prop="last_active" label="最近活跃" min-width="160" />
        <el-table-column label="操作" min-width="180">
          <template #default="{row}">
            <el-button size="small" type="primary" @click="showUserSessions(row)">查看对话</el-button>
            <el-button size="small" type="danger" @click="deleteUserSessions(row)">清空</el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>

    <!-- 会话列表视图（按用户过滤） -->
    <template v-else>
      <div v-if="selectedUser" style="margin-bottom:12px;color:var(--text-secondary);">
         用户 <strong>{{ selectedUser.username }}</strong> 的对话记录（{{ selectedUser.session_count }} 个会话）
      </div>

      <el-table :data="tableData" v-loading="loading" @selection-change="s => selectedIds=s.map(r=>r.id)" stripe style="width:100%;">
        <el-table-column type="selection" width="45" />
        <el-table-column prop="session_title" label="对话标题" min-width="180" show-overflow-tooltip>
          <template #default="{row}">{{ row.session_title || '(未命名)' }}</template>
        </el-table-column>
        <el-table-column prop="session_type" label="类型" width="80" align="center">
          <template #default="{row}"><el-tag size="small">{{ {qa:'问答',agent:'Agent',diagnosis:'辨证',study:'学习'}[row.session_type] || row.session_type }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="message_count" label="消息数" width="75" align="center" />
        <el-table-column prop="total_tokens" label="Tokens" width="75" align="center" />
        <el-table-column prop="status" label="状态" width="75" align="center">
          <template #default="{row}"><el-tag :type="row.status==='active'?'success':'info'" size="small">{{ row.status }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="155" />
        <el-table-column label="操作" min-width="150">
          <template #default="{row}">
            <el-button size="small" @click="showDetail(row)">详情</el-button>
            <el-button size="small" type="danger" @click="deleteSession(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:16px;display:flex;justify-content:flex-end;">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total" :page-sizes="[10,20,50]" layout="total,sizes,prev,pager,next" @change="loadSessions" @size-change="loadSessions" />
      </div>
    </template>

    <!-- 会话详情弹窗 -->
    <el-dialog v-model="detailVisible" title="会话详情" width="800px" top="5vh">
      <div v-if="messages.length === 0" style="text-align:center;padding:40px;color:#909399;">加载中...</div>
      <div v-else class="chat-log-view">
        <div v-for="msg in messages" :key="msg.id" :class="['msg-item', msg.role]">
          <div class="msg-role">{{ msg.role === 'user' ? ' 用户' : ' AI' }}</div>
          <div class="msg-content" style="white-space:pre-wrap;word-break:break-word;">{{ msg.content?.slice(0, 2000) }}{{ msg.content?.length > 2000 ? '...(截断)' : '' }}</div>
          <div class="msg-meta">
            <span v-if="msg.tokens_used">{{ msg.tokens_used }} tokens</span>
            <span v-if="msg.latency_ms">{{ msg.latency_ms }}ms</span>
            <span>{{ msg.created_at }}</span>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { logApi } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const viewMode = ref('users')
const selectedUser = ref(null)
const userSummary = ref([])
const loadingUsers = ref(false)

const tableData=ref([]); const loading=ref(false); const selectedIds=ref([])
const page=ref(1); const pageSize=ref(20); const total=ref(0)
const detailVisible=ref(false); const messages=ref([])

async function loadUsers() {
  loadingUsers.value = true
  try {
    const res = await logApi.sessions({ page: 1, page_size: 1 })
    // Use the new users endpoint
    const http = (await import('@/api')).default
    const r = await http.get('/logs/sessions/users')
    userSummary.value = r.data || []
  } catch {} finally { loadingUsers.value = false }
}

async function showUserSessions(user) {
  selectedUser.value = user
  viewMode.value = 'sessions'
  page.value = 1
  await loadSessions()
}

async function loadSessions() {
  loading.value=true
  try {
    const params={page:page.value,page_size:pageSize.value}
    if (selectedUser.value?.user_id) params.user_id = selectedUser.value.user_id
    const res=await logApi.sessions(params)
    tableData.value=res.data?.items||[]; total.value=res.data?.total||0
  } catch{} finally{loading.value=false}
}

async function deleteUserSessions(user) {
  try {
    await ElMessageBox.confirm(`确认删除用户"${user.username}"的全部 ${user.session_count} 个会话？`, '清空用户对话', { type: 'warning' })
    // Load sessions and delete them
    const res = await logApi.sessions({ user_id: user.user_id, page: 1, page_size: 200 })
    const ids = (res.data?.items || []).map(s => s.id)
    if (ids.length) {
      await logApi.deleteSessions(ids)
      ElMessage.success(`已清空 ${ids.length} 个会话`)
    }
    loadUsers()
  } catch {}
}

async function showDetail(row) {
  detailVisible.value=true; messages.value=[]
  try {
    const res=await logApi.sessionDetail(row.id)
    messages.value=res.data?.messages||[]
  } catch{}
}

async function deleteSession(id) {
  try { await ElMessageBox.confirm('确认删除该会话？'); await logApi.deleteSessions([id]); ElMessage.success('已删除'); loadSessions() } catch {}
}

async function batchDeleteSessions() {
  try { await ElMessageBox.confirm(`确认删除选中的 ${selectedIds.value.length} 个会话？`,'批量删除',{type:'warning'}); await logApi.deleteSessions(selectedIds.value); ElMessage.success('批量删除完成'); selectedIds.value=[]; loadSessions() } catch {}
}

onMounted(loadUsers)
</script>

<style scoped>
.toolbar{display:flex;gap:12px;margin-bottom:16px;align-items:center;}
.msg-item{padding:12px;margin-bottom:12px;border-radius:8px;background:#f5f7fa;}
.msg-item.user{background:#ecf5ff;}
.msg-role{font-weight:600;margin-bottom:6px;font-size:13px;}
.msg-content{font-size:14px;line-height:1.7;}
.msg-meta{font-size:12px;color:#909399;margin-top:8px;display:flex;gap:16px;}
</style>

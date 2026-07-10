<template>
  <div>
    <div class="toolbar">
      <h3>病例记录</h3>
      <el-button v-if="viewMode === 'cases'" size="small" @click="viewMode='users'; selectedUser=null">
        <el-icon><ArrowLeft /></el-icon> 返回用户列表
      </el-button>
      <el-button type="primary" size="small" @click="$router.push('/case')" style="margin-left:auto;">
        <el-icon><Plus /></el-icon> 新建病例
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
        <el-table-column prop="case_count" label="病例数" width="90" align="center" />
        <el-table-column prop="last_active" label="最近活跃" min-width="160" />
        <el-table-column label="操作" min-width="180">
          <template #default="{row}">
            <el-button size="small" type="primary" @click="showUserCases(row)">查看病例</el-button>
            <el-button size="small" type="danger" @click="deleteUserCases(row)">清空</el-button>
          </template>
        </el-table-column>
      </el-table>
    </template>

    <!-- 病例列表视图 -->
    <template v-else>
      <div v-if="selectedUser" style="margin-bottom:12px;color:var(--tcm-text-secondary);">
         用户 <strong>{{ selectedUser.username }}</strong> 的病例记录（{{ selectedUser.case_count }} 个病例）
      </div>

      <el-table :data="tableData" v-loading="loading" stripe style="width:100%;">
        <el-table-column prop="title" label="病例标题" min-width="180" show-overflow-tooltip />
        <el-table-column prop="chief_complaint" label="主诉" min-width="160" show-overflow-tooltip>
          <template #default="{row}">{{ row.chief_complaint?.slice(0, 60) || '-' }}</template>
        </el-table-column>
        <el-table-column prop="syndrome_diagnosis" label="证候诊断" width="130" show-overflow-tooltip>
          <template #default="{row}">
            <el-tag v-if="row.syndrome_diagnosis" size="small" type="success">{{ row.syndrome_diagnosis }}</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="difficulty" label="难度" width="65" align="center">
          <template #default="{row}">
            <el-tag size="small" :type="{easy:'success',medium:'warning',hard:'danger'}[row.difficulty]">
              {{ {easy:'易',medium:'中',hard:'难'}[row.difficulty] || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="155" />
        <el-table-column label="操作" min-width="140">
          <template #default="{row}">
            <el-button size="small" @click="showDetail(row)">详情</el-button>
            <el-button size="small" type="warning" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteCase(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:16px;display:flex;justify-content:flex-end;">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
          :page-sizes="[10,20,50]" layout="total,sizes,prev,pager,next" @change="loadCases" @size-change="loadCases" />
      </div>
    </template>

    <!-- 病例详情弹窗 -->
    <el-dialog v-model="detailVisible" title="病例详情" width="750px" top="3vh">
      <div v-if="!detail" style="text-align:center;padding:40px;">加载中...</div>
      <div v-else style="max-height:65vh;overflow-y:auto;">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="标题" :span="2"><strong>{{ detail.title }}</strong></el-descriptions-item>
          <el-descriptions-item label="创建者">{{ detail.username || '-' }}</el-descriptions-item>
          <el-descriptions-item label="难度">
            <el-tag size="small" :type="{easy:'success',medium:'warning',hard:'danger'}[detail.difficulty]">
              {{ {easy:'易',medium:'中',hard:'难'}[detail.difficulty] || '-' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="主诉" :span="2">{{ detail.chief_complaint || '-' }}</el-descriptions-item>
          <el-descriptions-item label="舌脉象">{{ detail.tongue_pulse || '-' }}</el-descriptions-item>
          <el-descriptions-item label="证候诊断">
            <el-tag v-if="detail.syndrome_diagnosis" type="success">{{ detail.syndrome_diagnosis }}</el-tag>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="疾病诊断">{{ detail.disease_diagnosis || '-' }}</el-descriptions-item>
          <el-descriptions-item label="治则治法" :span="2">{{ detail.treatment_principle || '-' }}</el-descriptions-item>
          <el-descriptions-item label="方药建议" :span="2">{{ detail.prescription_custom || '-' }}</el-descriptions-item>
          <el-descriptions-item v-if="detail.case_discussion" label="辨证分析" :span="2">
            <div style="white-space:pre-wrap;line-height:1.7;max-height:200px;overflow-y:auto;">{{ detail.case_discussion }}</div>
          </el-descriptions-item>
          <el-descriptions-item v-if="detail.follow_up" label="补充信息" :span="2">{{ detail.follow_up }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ detail.created_at || '-' }}</el-descriptions-item>
        </el-descriptions>
      </div>
    </el-dialog>

    <!-- 编辑病例弹窗 -->
    <el-dialog v-model="editVisible" title="编辑病例" width="700px" top="3vh">
      <el-form v-if="editForm" :model="editForm" label-width="80px" label-position="top">
        <el-row :gutter="12">
          <el-col :span="16">
            <el-form-item label="标题"><el-input v-model="editForm.title" /></el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="难度">
              <el-select v-model="editForm.difficulty">
                <el-option label="初级" value="easy" />
                <el-option label="中级" value="medium" />
                <el-option label="高级" value="hard" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="主诉"><el-input v-model="editForm.chief_complaint" type="textarea" :rows="2" /></el-form-item>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="舌脉象"><el-input v-model="editForm.tongue_pulse" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="证候诊断"><el-input v-model="editForm.syndrome_diagnosis" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="疾病诊断"><el-input v-model="editForm.disease_diagnosis" /></el-form-item>
        <el-form-item label="治则治法"><el-input v-model="editForm.treatment_principle" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="方药建议"><el-input v-model="editForm.prescription_custom" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="辨证分析"><el-input v-model="editForm.case_discussion" type="textarea" :rows="4" /></el-form-item>
        <el-form-item label="补充信息"><el-input v-model="editForm.follow_up" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="saveEdit" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import http from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const viewMode = ref('users')
const selectedUser = ref(null)
const userSummary = ref([])
const loadingUsers = ref(false)

const tableData = ref([]); const loading = ref(false)
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const detailVisible = ref(false); const detail = ref(null)
const editVisible = ref(false); const editForm = ref(null); const saving = ref(false)

async function loadUsers() {
  loadingUsers.value = true
  try {
    const r = await http.get('/medical-cases/users')
    userSummary.value = r.data || []
  } catch {} finally { loadingUsers.value = false }
}

async function showUserCases(user) {
  selectedUser.value = user
  viewMode.value = 'cases'
  page.value = 1
  await loadCases()
}

async function loadCases() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (selectedUser.value?.user_id) params.user_id = selectedUser.value.user_id
    const res = await http.get('/medical-cases', { params })
    tableData.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch {} finally { loading.value = false }
}

async function deleteUserCases(user) {
  try {
    await ElMessageBox.confirm(`确认删除用户"${user.username}"的全部 ${user.case_count} 个病例？`, '清空', { type: 'warning' })
    const res = await http.get('/medical-cases', { params: { user_id: user.user_id, page: 1, page_size: 500 } })
    const ids = (res.data?.items || []).map(c => c.id)
    for (const id of ids) {
      await http.delete(`/medical-cases/${id}`).catch(() => {})
    }
    ElMessage.success(`已清空 ${ids.length} 个病例`)
    loadUsers()
  } catch {}
}

async function showDetail(row) {
  detailVisible.value = true; detail.value = null
  try {
    const res = await http.get(`/medical-cases/${row.id}`)
    detail.value = res.data
  } catch {}
}

async function deleteCase(id) {
  try {
    await ElMessageBox.confirm('确认删除该病例？', '提示', { type: 'warning' })
    await http.delete(`/medical-cases/${id}`)
    ElMessage.success('已删除')
    loadCases()
  } catch {}
}

function openEdit(row) {
  editForm.value = {
    title: row.title || '',
    difficulty: row.difficulty || 'medium',
    chief_complaint: row.chief_complaint || '',
    tongue_pulse: row.tongue_pulse || '',
    syndrome_diagnosis: row.syndrome_diagnosis || '',
    disease_diagnosis: row.disease_diagnosis || '',
    treatment_principle: row.treatment_principle || '',
    prescription_custom: row.prescription_custom || '',
    case_discussion: row.case_discussion || '',
    follow_up: row.follow_up || '',
  }
  editForm.value._id = row.id
  editVisible.value = true
}

async function saveEdit() {
  saving.value = true
  try {
    const { _id, ...body } = editForm.value
    await http.put(`/medical-cases/${_id}`, body)
    ElMessage.success('病例已更新')
    editVisible.value = false
    loadCases()
  } catch { ElMessage.error('更新失败') }
  finally { saving.value = false }
}

onMounted(loadUsers)
</script>

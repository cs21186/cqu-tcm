<template>
  <div>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="搜索方剂..." clearable style="width:240px;" @keydown.enter="loadData" @clear="loadData">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="statusFilter" placeholder="状态" clearable style="width:120px;" @change="loadData">
        <el-option label="已发布" value="published" />
        <el-option label="草稿" value="draft" />
      </el-select>
      <el-button v-if="auth.isAdmin" type="primary" @click="showForm()"><el-icon><Plus /></el-icon> 新增方剂</el-button>
      <el-button v-if="auth.isAdmin" type="danger" :disabled="!selectedIds.length" @click="batchDelete"><el-icon><Delete /></el-icon> 批量删除</el-button>
    </div>

    <el-table :data="tableData" v-loading="loading" @selection-change="s => selectedIds=s.map(r=>r.id)" stripe>
      <el-table-column type="selection" width="45" />
      <el-table-column prop="name" label="方剂名" width="140">
        <template #default="{row}">
          <el-link type="warning" @click="$router.push(`/entity/prescription/${row.id}`)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column label="分类" width="140">
        <template #default="{row}">
          <span v-if="row.properties?.category">{{ row.properties.category }} / {{ row.properties.sub_category || '' }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="剂型" width="80">
        <template #default="{row}">{{ row.properties?.dosage_form || '-' }}</template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{row}">
          <el-tag :type="row.status==='published'?'success':'info'" size="small">{{ {draft:'草稿',published:'已发布',deprecated:'弃用'}[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right" v-if="auth.isAdmin">
        <template #default="{row}">
          <el-button size="small" @click="showForm(row)">编辑</el-button>
          <el-button size="small" @click="showComposition(row)">组成</el-button>
          <el-button size="small" type="danger" @click="doDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top:16px;display:flex;justify-content:flex-end;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        :page-sizes="[10,20,50]" layout="total,sizes,prev,pager,next" @change="loadData" @size-change="loadData" />
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog v-model="formVisible" :title="formData.id ? '编辑方剂' : '新增方剂'" width="700px">
      <el-form :model="formData" label-width="90px">
        <el-form-item label="名称" required><el-input v-model="formData.name" /></el-form-item>
        <el-form-item label="拼音"><el-input v-model="formData.pinyin" /></el-form-item>
        <el-form-item label="出处典籍"><el-input v-model="formData.props.source_text" /></el-form-item>
        <el-form-item label="作者"><el-input v-model="formData.props.author" /></el-form-item>
        <el-form-item label="分类"><el-input v-model="formData.props.category" /></el-form-item>
        <el-form-item label="亚类"><el-input v-model="formData.props.sub_category" /></el-form-item>
        <el-form-item label="剂型">
          <el-select v-model="formData.props.dosage_form">
            <el-option v-for="v in ['汤剂','丸剂','散剂','膏剂','丹剂','酒剂','片剂','冲剂','注射剂']" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="用法"><el-input v-model="formData.props.usage_method" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="注意事项"><el-input v-model="formData.props.precautions" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="formData.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="formData.status"><el-radio value="draft">草稿</el-radio><el-radio value="published">已发布</el-radio></el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible=false">取消</el-button>
        <el-button type="primary" @click="saveForm" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 组成管理弹窗 -->
    <el-dialog v-model="compVisible" :title="`${compPrescription?.name || ''} — 药材组成`" width="700px">
      <div style="margin-bottom:12px;display:flex;gap:8px;">
        <el-select v-model="newHerbId" filterable remote :remote-method="searchHerbs" placeholder="搜索药材" style="flex:1;">
          <el-option v-for="h in herbOptions" :key="h.id" :label="h.name" :value="h.id" />
        </el-select>
        <el-input-number v-model="newDosage" :min="0" :step="0.5" placeholder="用量" style="width:100px;" />
        <el-select v-model="newRole" style="width:80px;">
          <el-option v-for="r in ['君','臣','佐','使']" :key="r" :label="r" :value="r" />
        </el-select>
        <el-button type="primary" @click="addHerb" :loading="addingHerb">添加</el-button>
      </div>
      <el-table :data="compList" size="small">
        <el-table-column prop="herb_name" label="药材" width="120" />
        <el-table-column prop="dosage" label="用量" width="80" />
        <el-table-column prop="dosage_unit" label="单位" width="60" />
        <el-table-column prop="role" label="角色" width="60">
          <template #default="{row}"><el-tag :type="row.role==='君'?'danger':row.role==='臣'?'warning':'info'" size="small">{{ row.role }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="preparation" label="炮制" width="100" />
        <el-table-column label="操作" width="80">
          <template #default="{row}">
            <el-button size="small" type="danger" @click="removeHerb(row.id)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { entityApi, graphApi } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const auth = useAuthStore()
const tableData = ref([]); const loading = ref(false); const saving = ref(false)
const keyword = ref(''); const statusFilter = ref('')
const page = ref(1); const pageSize = ref(20); const total = ref(0)
const selectedIds = ref([])
const formVisible = ref(false); const formData = reactive({ id:null,name:'',pinyin:'',description:'',status:'published',props:{source_text:'',author:'',category:'',sub_category:'',dosage_form:'汤剂',usage_method:'',precautions:''} })
const compVisible = ref(false); const compPrescription = ref(null); const compList = ref([])
const newHerbId = ref(null); const newDosage = ref(9); const newRole = ref('佐')
const herbOptions = ref([]); const addingHerb = ref(false)

async function loadData() {
  loading.value = true
  try {
    const res = await entityApi.list('prescription', { keyword: keyword.value || undefined, status: statusFilter.value || undefined, page: page.value, page_size: pageSize.value })
    tableData.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch {} finally { loading.value = false }
}

function showForm(row) {
  if (row) {
    Object.assign(formData, { id:row.id, name:row.name, pinyin:row.pinyin||'', description:row.description||'', status:row.status })
    const p = row.properties || {}
    Object.assign(formData.props, { source_text:p.source_text||'', author:p.author||'', category:p.category||'', sub_category:p.sub_category||'', dosage_form:p.dosage_form||'汤剂', usage_method:p.usage_method||'', precautions:p.precautions||'' })
  } else {
    Object.assign(formData, { id:null,name:'',pinyin:'',description:'',status:'published' })
    Object.assign(formData.props, { source_text:'',author:'',category:'',sub_category:'',dosage_form:'汤剂',usage_method:'',precautions:'' })
  }
  formVisible.value = true
}

async function saveForm() {
  if (!formData.name) { ElMessage.warning('请输入名称'); return }
  saving.value = true
  try {
    const data = { entity_type:'prescription', name:formData.name.trim(), pinyin:formData.pinyin.trim()||undefined, description:formData.description.trim()||undefined, status:formData.status, properties:{...formData.props} }
    if (formData.id) { await entityApi.update('prescription', formData.id, data); ElMessage.success('更新成功') }
    else { await entityApi.create('prescription', data); ElMessage.success('创建成功') }
    formVisible.value = false; loadData()
  } catch {} finally { saving.value = false }
}

async function doDelete(id) {
  try { await ElMessageBox.confirm('确认删除？','提示',{type:'warning'}); await entityApi.delete('prescription',id); ElMessage.success('已删除'); tableData.value = tableData.value.filter(r => r.id !== id); total.value = Math.max(0, total.value - 1) } catch {}
}

async function batchDelete() {
  try { await ElMessageBox.confirm(`确认删除选中的 ${selectedIds.value.length} 个方剂？`,'批量删除',{type:'warning'}); await entityApi.batchDelete('prescription',selectedIds.value); ElMessage.success('批量删除完成'); const ids = new Set(selectedIds.value); tableData.value = tableData.value.filter(r => !ids.has(r.id)); total.value = Math.max(0, total.value - selectedIds.value.length); selectedIds.value=[] } catch {}
}

async function showComposition(row) {
  compPrescription.value = row
  try { const res = await graphApi.prescriptionHerbs(row.id); compList.value = res.data || [] } catch { compList.value = [] }
  compVisible.value = true
}

async function searchHerbs(query) {
  if (!query) return
  try { const res = await entityApi.list('herb', { keyword: query, page_size: 10 }); herbOptions.value = res.data?.items || [] } catch {}
}

async function addHerb() {
  if (!newHerbId.value || !compPrescription.value) return
  addingHerb.value = true
  try {
    // POST /api/v1/prescriptions/{id}/herbs
    const http = (await import('@/api')).default
    await http.post(`/prescriptions/${compPrescription.value.id}/herbs`, {
      prescription_id: compPrescription.value.id,
      herb_id: newHerbId.value,
      dosage: newDosage.value,
      role: newRole.value,
      dosage_unit: 'g',
    })
    ElMessage.success('已添加')
    showComposition(compPrescription.value)
  } catch {} finally { addingHerb.value = false }
}

async function removeHerb(compId) {
  try {
    await ElMessageBox.confirm('确认移除该药材？')
    const http = (await import('@/api')).default
    await http.delete(`/prescriptions/herbs/${compId}`)
    ElMessage.success('已移除')
    compList.value = compList.value.filter(c => c.id !== compId)
  } catch {}
}

onMounted(loadData)
</script>

<style scoped>.toolbar{display:flex;gap:12px;margin-bottom:16px;align-items:center;flex-wrap:wrap;}</style>

<template>
  <div>
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="搜索..." clearable style="width:240px;" @keydown.enter="loadData" @clear="loadData">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="statusFilter" placeholder="状态" clearable style="width:120px;" @change="loadData">
        <el-option label="已发布" value="published" />
        <el-option label="草稿" value="draft" />
      </el-select>
      <el-button v-if="auth.isAdmin" type="primary" @click="showForm()"><el-icon><Plus /></el-icon> 新增{{ typeLabel }}</el-button>
      <el-button v-if="auth.isAdmin" type="danger" :disabled="!selectedIds.length" @click="batchDelete"><el-icon><Delete /></el-icon> 批量删除</el-button>
    </div>

    <el-table :key="entityType" :data="tableData" v-loading="loading" @selection-change="s => selectedIds=s.map(r=>r.id)" stripe>
      <el-table-column type="selection" width="45" />
      <el-table-column prop="name" label="名称" width="160" show-overflow-tooltip>
        <template #default="{row}">
          <el-link type="primary" @click="$router.push(`/entity/${entityType}/${row.id}`)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <!-- 动态属性列 -->
      <template v-if="entityType==='symptom'">
        <el-table-column label="部位" width="100"><template #default="{row}">{{ row.properties?.location || '-' }}</template></el-table-column>
        <el-table-column label="性质" width="100"><template #default="{row}">{{ row.properties?.nature || '-' }}</template></el-table-column>
        <el-table-column label="程度" width="80"><template #default="{row}">{{ row.properties?.severity || '-' }}</template></el-table-column>
      </template>
      <template v-if="entityType==='syndrome'">
        <el-table-column label="病位" width="80"><template #default="{row}">{{ row.properties?.disease_location || '-' }}</template></el-table-column>
        <el-table-column label="病性" width="80"><template #default="{row}">{{ row.properties?.disease_nature || '-' }}</template></el-table-column>
        <el-table-column label="病机" width="160" show-overflow-tooltip><template #default="{row}">{{ row.properties?.pathogenesis || '-' }}</template></el-table-column>
        <el-table-column label="舌象" width="120"><template #default="{row}">{{ row.properties?.tongue || '-' }}</template></el-table-column>
        <el-table-column label="脉象" width="100"><template #default="{row}">{{ row.properties?.pulse || '-' }}</template></el-table-column>
      </template>
      <template v-if="entityType==='literature'">
        <el-table-column prop="properties.author" label="作者" width="120" />
        <el-table-column prop="properties.publish_year" label="出版年" width="80" />
        <el-table-column label="文献类型" width="100"><template #default="{row}">{{ row.properties?.literature_type || '-' }}</template></el-table-column>
      </template>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{row}">
          <el-tag :type="row.status==='published'?'success':'info'" size="small">{{ {draft:'草稿',published:'已发布'}[row.status] }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right" v-if="auth.isAdmin">
        <template #default="{row}">
          <el-button size="small" @click="showForm(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="doDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top:16px;display:flex;justify-content:flex-end;">
      <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :total="total" :page-sizes="[10,20,50]" layout="total,sizes,prev,pager,next" @change="loadData" @size-change="loadData" />
    </div>

    <!-- 通用编辑弹窗 -->
    <el-dialog v-model="formVisible" :title="(formData.id ? '编辑' : '新增') + typeLabel" width="600px">
      <el-form :model="formData" label-width="90px">
        <el-form-item label="名称" required><el-input v-model="formData.name" /></el-form-item>
        <el-form-item label="拼音"><el-input v-model="formData.pinyin" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="formData.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="出处"><el-input v-model="formData.source" /></el-form-item>
        <!-- 症状特有 -->
        <template v-if="entityType==='symptom'">
          <el-form-item label="部位"><el-input v-model="formData.props.location" /></el-form-item>
          <el-form-item label="性质"><el-input v-model="formData.props.nature" /></el-form-item>
          <el-form-item label="程度">
            <el-select v-model="formData.props.severity"><el-option v-for="v in ['轻','中','重']" :key="v" :label="v" :value="v" /></el-select>
          </el-form-item>
        </template>
        <!-- 证候特有 -->
        <template v-if="entityType==='syndrome'">
          <el-form-item label="编码"><el-input v-model="formData.props.code" /></el-form-item>
          <el-form-item label="病机"><el-input v-model="formData.props.pathogenesis" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="病位"><el-input v-model="formData.props.disease_location" /></el-form-item>
          <el-form-item label="病性"><el-input v-model="formData.props.disease_nature" /></el-form-item>
          <el-form-item label="舌象"><el-input v-model="formData.props.tongue" /></el-form-item>
          <el-form-item label="脉象"><el-input v-model="formData.props.pulse" /></el-form-item>
        </template>
        <!-- 文献特有 -->
        <template v-if="entityType==='literature'">
          <el-form-item label="作者"><el-input v-model="formData.props.author" /></el-form-item>
          <el-form-item label="出版年"><el-input-number v-model="formData.props.publish_year" :min="0" :max="2100" /></el-form-item>
          <el-form-item label="朝代"><el-input v-model="formData.props.dynasty" /></el-form-item>
          <el-form-item label="文献类型"><el-select v-model="formData.props.literature_type">
            <el-option v-for="v in ['经典医籍','现代教材','学术论文','药典','医案','临床指南']" :key="v" :label="v" :value="v" /></el-select>
          </el-form-item>
        </template>
        <el-form-item label="状态">
          <el-radio-group v-model="formData.status"><el-radio value="draft">草稿</el-radio><el-radio value="published">已发布</el-radio></el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible=false">取消</el-button>
        <el-button type="primary" @click="saveForm" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>

import { ref, reactive } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { entityApi } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({ entityType: String, typeLabel: String })

// 切换路由时重新加载数据
import { watch } from 'vue'
watch(() => props.entityType, () => { page.value = 1; loadData() })
const auth = useAuthStore()
const tableData=ref([]); const loading=ref(false); const saving=ref(false)
const keyword=ref(''); const statusFilter=ref('')
const page=ref(1); const pageSize=ref(20); const total=ref(0)
const selectedIds=ref([]); const formVisible=ref(false)
const formData=reactive({ id:null,name:'',pinyin:'',description:'',source:'',status:'published',props:{} })

function resetProps() {
  if (props.entityType==='symptom') Object.assign(formData.props,{location:'',nature:'',severity:'中'})
  else if (props.entityType==='syndrome') Object.assign(formData.props,{code:'',pathogenesis:'',disease_location:'',disease_nature:'',tongue:'',pulse:''})
  else if (props.entityType==='literature') Object.assign(formData.props,{author:'',publish_year:null,dynasty:'',literature_type:'经典医籍'})
}

async function loadData() {
  loading.value=true
  try {
    const res=await entityApi.list(props.entityType,{keyword:keyword.value||undefined,status:statusFilter.value||undefined,page:page.value,page_size:pageSize.value})
    tableData.value=res.data?.items||[]; total.value=res.data?.total||0
  } catch{} finally{loading.value=false}
}

function showForm(row) {
  if (row) {
    Object.assign(formData,{id:row.id,name:row.name,pinyin:row.pinyin||'',description:row.description||'',source:row.source||'',status:row.status})
    Object.assign(formData.props,row.properties||{})
  } else { Object.assign(formData,{id:null,name:'',pinyin:'',description:'',source:'',status:'published'}); resetProps() }
  formVisible.value=true
}

async function saveForm() {
  if (!formData.name) { ElMessage.warning('请输入名称'); return }
  saving.value=true
  try {
    const data={entity_type:props.entityType,name:formData.name.trim(),pinyin:formData.pinyin.trim()||undefined,description:formData.description.trim()||undefined,source:formData.source.trim()||undefined,status:formData.status,properties:{...formData.props}}
    if (formData.id) { await entityApi.update(props.entityType,formData.id,data); ElMessage.success('更新成功') }
    else { await entityApi.create(props.entityType,data); ElMessage.success('创建成功') }
    formVisible.value=false; loadData()
  } catch{} finally{saving.value=false}
}

async function doDelete(id) { try{await ElMessageBox.confirm('确认删除？','提示',{type:'warning'}); await entityApi.delete(props.entityType,id); ElMessage.success('已删除'); tableData.value=tableData.value.filter(r=>r.id!==id); total.value=Math.max(0,total.value-1)}catch{} }
async function batchDelete() { try{await ElMessageBox.confirm(`确认删除选中的 ${selectedIds.value.length} 个？`,'批量删除',{type:'warning'}); await entityApi.batchDelete(props.entityType,selectedIds.value); ElMessage.success('批量删除完成'); const ids=new Set(selectedIds.value); tableData.value=tableData.value.filter(r=>!ids.has(r.id)); total.value=Math.max(0,total.value-selectedIds.value.length); selectedIds.value=[]}catch{} }

import { onMounted } from 'vue'
onMounted(loadData)
</script>

<style scoped>.toolbar{display:flex;gap:12px;margin-bottom:16px;align-items:center;flex-wrap:wrap;}</style>

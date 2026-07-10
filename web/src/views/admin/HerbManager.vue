<template>
  <div>
    <!-- 操作栏 -->
    <div class="toolbar">
      <el-input v-model="keyword" placeholder="搜索药材..." clearable style="width:240px;" @keydown.enter="loadData" @clear="loadData">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="statusFilter" placeholder="状态" clearable style="width:120px;" @change="loadData">
        <el-option label="已发布" value="published" />
        <el-option label="草稿" value="draft" />
        <el-option label="已弃用" value="deprecated" />
      </el-select>
      <el-button v-if="auth.isAdmin" type="primary" @click="showForm()"><el-icon><Plus /></el-icon> 新增药材</el-button>
      <el-upload v-if="auth.isAdmin" :show-file-list="false" accept=".xlsx,.xls,.json" :before-upload="onImport"
        style="display:inline-block;margin-left:8px;">
        <el-button><el-icon><Upload /></el-icon> 批量导入</el-button>
      </el-upload>
      <el-button v-if="auth.isAdmin" type="danger" :disabled="!selectedIds.length" @click="batchDelete">
        <el-icon><Delete /></el-icon> 批量删除
      </el-button>
    </div>

    <!-- 数据表格 -->
    <el-table :data="tableData" v-loading="loading" @selection-change="onSelectionChange" stripe>
      <el-table-column v-if="auth.isAdmin" type="selection" width="45" />
      <el-table-column prop="name" label="名称" width="120">
        <template #default="{row}">
          <el-link type="primary" @click="$router.push(`/entity/herb/${row.id}`)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column label="性味" width="150">
        <template #default="{row}">
          <template v-if="row.properties?.nature || row.properties?.taste">
            <el-tag size="small" type="warning" v-if="row.properties?.nature">{{ row.properties.nature }}</el-tag>
            <el-tag v-for="t in row.properties?.taste" :key="t" size="small" style="margin-left:3px;">{{ t }}</el-tag>
          </template>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="归经" width="150">
        <template #default="{row}">
          <el-tag v-for="m in row.properties?.meridian_tropism" :key="m" size="small" style="margin:2px;" type="info">
            {{ m }}
          </el-tag>
          <span v-if="!row.properties?.meridian_tropism?.length">-</span>
        </template>
      </el-table-column>
      <el-table-column label="毒性" width="80">
        <template #default="{row}">
          <el-tag v-if="row.properties?.toxicity && row.properties.toxicity!=='无毒'" size="small" type="danger">
            {{ row.properties.toxicity }}
          </el-tag>
          <span v-else>{{ row.properties?.toxicity || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="用量(g)" width="100">
        <template #default="{row}">
          <span v-if="row.properties?.dosage_min">{{ row.properties.dosage_min }}-{{ row.properties.dosage_max }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="产地" width="100">
        <template #default="{row}">{{ row.properties?.origin || '-' }}</template>
      </el-table-column>
      <el-table-column label="炮制" width="100">
        <template #default="{row}">{{ row.properties?.processing_method || '-' }}</template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{row}">
          <el-tag :type="row.status==='published'?'success':'info'" size="small">
            {{ {draft:'草稿',published:'已发布',deprecated:'弃用'}[row.status] || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right" v-if="auth.isAdmin">
        <template #default="{row}">
          <el-button size="small" @click="showForm(row)">编辑</el-button>
          <el-button size="small" type="danger" @click="doDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div style="margin-top:16px;display:flex;justify-content:flex-end;">
      <el-pagination
        v-model:current-page="page" v-model:page-size="pageSize"
        :total="total" :page-sizes="[10,20,50]" layout="total,sizes,prev,pager,next"
        @change="loadData" @size-change="loadData"
      />
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog v-model="formVisible" :title="formData.id ? '编辑药材' : '新增药材'" width="700px">
      <el-form :model="formData" label-width="90px">
        <el-form-item label="名称" required>
          <el-input v-model="formData.name" />
        </el-form-item>
        <el-form-item label="拼音">
          <el-input v-model="formData.pinyin" />
        </el-form-item>
        <el-form-item label="四气">
          <el-select v-model="formData.props.nature" placeholder="选择">
            <el-option v-for="v in ['寒','热','温','凉','平','大寒','大热','微寒','微温']" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="五味">
          <el-select v-model="formData.props.taste" multiple placeholder="可多选">
            <el-option v-for="v in ['酸','苦','甘','辛','咸','淡','涩']" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="归经">
          <el-select v-model="formData.props.meridian_tropism" multiple placeholder="可多选">
            <el-option v-for="v in ['心','肝','脾','肺','肾','胃','胆','大肠','小肠','膀胱','三焦','心包']" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-form-item label="毒性">
          <el-select v-model="formData.props.toxicity" placeholder="选择">
            <el-option v-for="v in ['无毒','有小毒','有毒','有大毒']" :key="v" :label="v" :value="v" />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="最小用量(g)">
              <el-input-number v-model="formData.props.dosage_min" :min="0" :step="0.5" controls-position="right" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="最大用量(g)">
              <el-input-number v-model="formData.props.dosage_max" :min="0" :step="0.5" controls-position="right" style="width:100%;" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="产地">
          <el-input v-model="formData.props.origin" />
        </el-form-item>
        <el-form-item label="炮制方法">
          <el-input v-model="formData.props.processing_method" />
        </el-form-item>
        <el-form-item label="药用部位">
          <el-input v-model="formData.props.plant_part" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="formData.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="别名">
          <el-input v-model="aliasStr" placeholder="逗号分隔" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="formData.status">
            <el-radio value="draft">草稿</el-radio>
            <el-radio value="published">已发布</el-radio>
          </el-radio-group>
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
import { ref, reactive, onMounted } from 'vue'
import { entityApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { ElMessage, ElMessageBox } from 'element-plus'

const auth = useAuthStore()

const tableData = ref([])
const loading = ref(false)
const saving = ref(false)
const keyword = ref('')
const statusFilter = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const selectedIds = ref([])
const formVisible = ref(false)
const aliasStr = ref('')
const formData = reactive({
  id: null, name: '', pinyin: '', description: '', status: 'published',
  props: { nature: '', taste: [], meridian_tropism: [], toxicity: '无毒', dosage_min: null, dosage_max: null, origin: '', processing_method: '', plant_part: '' },
})

const type = 'herb'

async function loadData() {
  loading.value = true
  try {
    const res = await entityApi.list(type, {
      keyword: keyword.value || undefined,
      status: statusFilter.value || undefined,
      page: page.value, page_size: pageSize.value,
    })
    tableData.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (e) { console.error('loadData failed:', e) } finally { loading.value = false }
}

function showForm(row) {
  if (row) {
    Object.assign(formData, {
      id: row.id, name: row.name, pinyin: row.pinyin || '',
      description: row.description || '', status: row.status,
    })
    const props = row.properties || {}
    Object.assign(formData.props, {
      nature: props.nature || '', taste: props.taste || [],
      meridian_tropism: props.meridian_tropism || [], toxicity: props.toxicity || '无毒',
      dosage_min: props.dosage_min || null, dosage_max: props.dosage_max || null,
      origin: props.origin || '', processing_method: props.processing_method || '',
      plant_part: props.plant_part || '',
    })
    aliasStr.value = (row.alias_list || []).join(',')
  } else {
    clearForm()
  }
  formVisible.value = true
}

function clearForm() {
  Object.assign(formData, { id: null, name: '', pinyin: '', description: '', status: 'published' })
  Object.assign(formData.props, { nature: '', taste: [], meridian_tropism: [], toxicity: '无毒', dosage_min: null, dosage_max: null, origin: '', processing_method: '', plant_part: '' })
  aliasStr.value = ''
}

async function saveForm() {
  if (!formData.name.trim()) { ElMessage.warning('请输入名称'); return }
  saving.value = true
  try {
    const data = {
      entity_type: type,
      name: formData.name.trim(),
      pinyin: formData.pinyin.trim() || undefined,
      description: formData.description.trim() || undefined,
      status: formData.status,
      alias_list: aliasStr.value ? aliasStr.value.split(',').map(s => s.trim()).filter(Boolean) : undefined,
      properties: { ...formData.props },
    }
    if (formData.id) {
      await entityApi.update(type, formData.id, data)
      ElMessage.success('更新成功')
    } else {
      await entityApi.create(type, data)
      ElMessage.success('创建成功')
    }
    formVisible.value = false
    loadData()
  } catch {} finally { saving.value = false }
}

async function doDelete(id) {
  try {
    await ElMessageBox.confirm('确认删除该药材？', '提示', { type: 'warning' })
    await entityApi.delete(type, id)
    ElMessage.success('已删除')
    // 立即从本地数据移除，不等 reload
    tableData.value = tableData.value.filter(r => r.id !== id)
    total.value = Math.max(0, total.value - 1)
  } catch {}
}

async function batchDelete() {
  try {
    await ElMessageBox.confirm(`确认删除选中的 ${selectedIds.value.length} 个药材？`, '批量删除', { type: 'warning' })
    await entityApi.batchDelete(type, selectedIds.value)
    ElMessage.success('批量删除完成')
    // 立即从本地数据移除选中的行
    const ids = new Set(selectedIds.value)
    tableData.value = tableData.value.filter(r => !ids.has(r.id))
    total.value = Math.max(0, total.value - selectedIds.value.length)
    selectedIds.value = []
  } catch {}
}

async function onImport(file) {
  try {
    const text = await file.text()
    let records = []
    if (file.name.endsWith('.json')) {
      const data = JSON.parse(text)
      records = data.entities || data
    } else {
      ElMessage.warning('Excel 导入需在后端处理，请使用 JSON 或调用后端 API')
      return false
    }
    await entityApi.batchImport(type, records)
    ElMessage.success(`导入成功`)
    loadData()
  } catch (e) {
    ElMessage.error('导入失败: ' + (e.message || ''))
  }
  return false
}

function onSelectionChange(rows) { selectedIds.value = rows.map(r => r.id) }

onMounted(loadData)
</script>

<style scoped>
.toolbar { display: flex; gap: 12px; margin-bottom: 16px; align-items: center; flex-wrap: wrap; }
</style>

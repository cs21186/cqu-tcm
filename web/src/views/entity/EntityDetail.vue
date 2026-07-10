<template>
  <div v-if="entity" style="max-width:1000px;margin:0 auto;">
    <!-- 头部 -->
    <div class="entity-header" :style="{ background: headerGradient }">
      <div class="entity-name">{{ entity.name }}</div>
      <span class="entity-type-badge">{{ typeLabel }}</span>
      <p style="margin-top:10px;opacity:0.9;">{{ entity.pinyin || '' }}</p>
    </div>

    <!-- Tab -->
    <el-tabs v-model="activeTab">
      <el-tab-pane label="基本信息" name="basic">
        <div class="tcm-card">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="ID">{{ entity.id }}</el-descriptions-item>
            <el-descriptions-item label="类型">{{ typeLabel }}</el-descriptions-item>
            <el-descriptions-item label="名称">{{ entity.name }}</el-descriptions-item>
            <el-descriptions-item label="拼音">{{ entity.pinyin || '-' }}</el-descriptions-item>
            <el-descriptions-item label="数据来源">{{ entity.source || '-' }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="entity.status==='published'?'success':'info'" size="small">{{ entity.status }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="描述" :span="2">{{ entity.description || '-' }}</el-descriptions-item>
            <el-descriptions-item label="别名" :span="2">
              <template v-if="entity.alias_list?.length">
                <el-tag v-for="a in entity.alias_list" :key="a" size="small" style="margin:2px;">{{ a }}</el-tag>
              </template>
              <span v-else>-</span>
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 类型特有属性 -->
        <div v-if="entity.properties && Object.keys(entity.properties).length" class="tcm-card">
          <h4 style="margin-bottom:12px;">{{ typeLabel }}属性</h4>
          <el-descriptions :column="2" border>
            <el-descriptions-item
              v-for="(val, key) in entity.properties" :key="key"
              :label="propLabel(key)"
            >
              <template v-if="Array.isArray(val)">
                <el-tag v-for="v in val" :key="v" size="small" style="margin:2px;">{{ v }}</el-tag>
              </template>
              <template v-else>{{ val }}</template>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-tab-pane>

      <!-- 关联关系 -->
      <el-tab-pane label="关联关系" name="relations">
        <div class="tcm-card">
          <div v-if="loading">加载中...</div>
          <div v-else-if="relations.length === 0" style="color:#909399;">暂无关系数据</div>
          <div v-else>
            <el-table :data="relations" size="small">
              <el-table-column prop="relation_label" label="关系类型" width="120">
                <template #default="{row}">
                  <el-tag size="small">{{ row.relation_label }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="target_name" label="关联实体">
                <template #default="{row}">
                  <span :class="`type-${row.target_type}`" style="cursor:pointer;"
                    @click="$router.push(`/entity/${row.target_type}/${row.target_id}`)">
                    {{ row.target_name }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column prop="target_type" label="实体类型" width="100">
                <template #default="{row}">{{ typeMap[row.target_type] || row.target_type }}</template>
              </el-table-column>
              <el-table-column prop="weight" label="权重" width="80" />
            </el-table>
          </div>
        </div>
      </el-tab-pane>

      <!-- 子图谱 -->
      <el-tab-pane label="关系图谱" name="graph">
        <div class="tcm-card" style="height:500px;">
          <v-chart v-if="subGraphOption" :option="subGraphOption" autoresize style="width:100%;height:100%;" />
          <div v-else style="text-align:center;padding-top:200px;color:#909399;">加载中...</div>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>

  <div v-else-if="loading" style="text-align:center;padding:60px;">
    <el-icon :size="32" class="is-loading"><Loading /></el-icon>
    <p style="color:#909399;margin-top:8px;">加载中...</p>
  </div>
  <div v-else style="text-align:center;padding:60px;color:#909399;">实体不存在</div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { entityApi, graphApi, relationApi } from '@/api'
import { ElMessage } from 'element-plus'
import VChart from 'vue-echarts'
import 'echarts'

const route = useRoute()
const entity = ref(null)
const relations = ref([])
const subGraphOption = ref(null)
const activeTab = ref('basic')
const loading = ref(true)

const typeMap = { herb:'药材',prescription:'方剂',symptom:'症状',syndrome:'证候',effect:'功效',contraindication:'禁忌',literature:'文献' }
const catColors = ['#409eff','#e6a23c','#f56c6c','#67c23a','#9b59b6','#e74c3c','#909399']
const headerColors = {
  herb: 'linear-gradient(135deg, #4A7C4F, #2D5A32)',
  prescription: 'linear-gradient(135deg, #A0522D, #6B3420)',
  symptom: 'linear-gradient(135deg, #C0433B, #8B2A25)',
  syndrome: 'linear-gradient(135deg, #1A6B5C, #0E4238)',
  effect: 'linear-gradient(135deg, #6B5B8A, #42365A)',
}

const typeLabel = computed(() => typeMap[entity.value?.entity_type] || '')
const headerGradient = computed(() => headerColors[entity.value?.entity_type] || headerColors.herb)

function propLabel(key) {
  const map = {
    nature:'四气',taste:'五味',meridian_tropism:'归经',toxicity:'毒性',
    dosage_min:'最小用量',dosage_max:'最大用量',dosage_unit:'用量单位',
    origin:'产地',processing_method:'炮制',plant_part:'药用部位',
    source_text:'出处',author:'作者',dosage_form:'剂型',category:'分类',
    sub_category:'亚类',usage_method:'用法',precautions:'注意事项',
    location:'部位',severity:'程度',code:'编码',pathogenesis:'病机',
    disease_location:'病位',disease_nature:'病性',tongue:'舌象',pulse:'脉象',
    mechanism:'作用机理',reason:'原因',
    publish_year:'出版年',dynasty:'朝代',literature_type:'文献类型',
  }
  return map[key] || key
}

async function loadEntity() {
  const type = route.params.type
  const id = route.params.id
  if (!type || !id) { loading.value = false; return }
  loading.value = true
  try {
    const res = await entityApi.getById(type, id)
    // 兼容方剂等嵌套格式 { prescription: {...} } 和平铺格式
    const raw = res.data || {}
    entity.value = raw.prescription || raw.symptom || raw.syndrome || raw
    loadRelations()
  } catch {
    entity.value = null
  }
  loading.value = false
}

async function loadRelations() {
  if (!entity.value) return
  try {
    const res = await relationApi.getNeighbors(entity.value.id)
    // 转换为模板需要的扁平格式
    const raw = res.data || []
    relations.value = raw.map(r => {
      const isSource = r.source?.entity_id === entity.value.id
      const other = isSource ? r.target : r.source
      const dir = isSource ? 'out' : 'in'
      return {
        relation_type: r.relation_type,
        relation_label: r.relation_label,
        target_name: other?.name || '',
        target_type: other?.entity_type || '',
        target_id: other?.entity_id,
        weight: r.relation_properties?.weight || 1.0,
        direction: dir,
      }
    })
  } catch { relations.value = [] }
  loadSubGraph()
}

async function loadSubGraph() {
  if (!entity.value) return
  try {
    const res = await graphApi.neighbors(entity.value.id, { max_depth: 1, limit: 50 })
    if (res.data?.nodes) {
      const nodes = res.data.nodes.map(n => ({
        id: n.id, name: n.name,
        category: ['herb','prescription','symptom','syndrome','effect','contraindication','literature'].indexOf(n.type),
        symbolSize: n.is_center ? 35 : 22,
        itemStyle: n.is_center ? { borderColor: '#f56c6c', borderWidth: 3 } : {},
      }))
      const edges = res.data.edges.map(e => ({
        source: String(e.source), target: String(e.target),
        label: { show: true, formatter: e.relation_label || '', fontSize: 10 },
      }))
      subGraphOption.value = {
        tooltip: { formatter: p => p.dataType==='node' ? p.data.name : p.data.relation_label },
        animationDuration: 500,
        series: [{
          type: 'graph', layout: 'force', data: nodes, edges,
          roam: true, draggable: true,
          force: { repulsion: 300, edgeLength: [100, 250] },
          categories: [
            { name: '药材' }, { name: '方剂' }, { name: '症状' },
            { name: '证候' }, { name: '功效' }, { name: '禁忌' }, { name: '文献' },
          ].map((c, i) => ({ ...c, itemStyle: { color: catColors[i] } })),
          label: { show: true, fontSize: 11 },
          lineStyle: { color: '#c0c4cc', curveness: 0 },
        }],
      }
    }
  } catch {}
}

onMounted(loadEntity)
watch(() => route.params, loadEntity)
</script>

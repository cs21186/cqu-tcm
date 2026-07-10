<template>
  <div class="graph-container">
    <!-- 图谱画布 -->
    <div class="graph-canvas" ref="canvasRef">
      <v-chart
        v-if="option"
        :option="option"
        :autoresize="true"
        style="width:100%;height:100%;"
        @click="onNodeClick"
        ref="chartRef"
      />
      <div v-else style="display:flex;align-items:center;justify-content:center;height:100%;color:#909399;">
        加载中...
      </div>
    </div>

    <!-- 侧边栏 -->
    <div class="graph-sidebar">
      <!-- 搜索 -->
      <el-input
        v-model="searchKeyword"
        placeholder="搜索实体..."
        clearable
        @keydown.enter="onSearch"
        @clear="onResetView"
      >
        <template #append>
          <el-button @click="onSearch" :loading="searchLoading">
            <el-icon><Search /></el-icon>
          </el-button>
        </template>
      </el-input>

      <!-- 筛选（仅显示图谱中存在的类型） -->
      <div style="margin-top:12px;">
        <el-checkbox-group v-model="typeFilter" size="small" @change="onFilterChange">
          <el-checkbox v-for="cat in availableTypes" :key="cat.name" :label="cat.name">{{ cat.label }}</el-checkbox>
        </el-checkbox-group>
        <div v-if="!availableTypes.length" style="font-size:11px;color:#c0c4cc;">加载中...</div>
      </div>

      <el-divider />

      <!-- 节点图例（仅显示图谱中存在的） -->
      <div class="legend">
        <div v-for="cat in activeNodeTypes" :key="'node-'+cat" class="legend-item">
          <span class="legend-dot" :style="{ background: cat.color }"></span>
          {{ cat.label }}
        </div>
      </div>

      <el-divider />

      <!-- 关系图例（仅显示图谱中存在的） -->
      <div style="font-size:12px;font-weight:500;margin-bottom:6px;">关系类型</div>
      <div class="legend">
        <div v-for="type in activeRelTypes" :key="type" class="legend-item">
          <span class="legend-line" :style="{ background: relColors[type] }"></span>
          {{ relLabels[type] || type }}
        </div>
      </div>
      <div v-if="!activeRelTypes.length" style="font-size:11px;color:#c0c4cc;">加载中...</div>

      <el-divider />

      <!-- 选中节点详情 -->
      <template v-if="currentNode">
        <h4 style="margin-bottom:8px;"> 节点详情</h4>
        <div class="node-card">
          <p class="node-name" :class="`type-${currentNode.type?.toLowerCase()}`">
            {{ currentNode.name }}
          </p>
          <p style="color:#909399;font-size:12px;">{{ typeLabel(currentNode.type) }}</p>
          <div style="margin-top:6px;display:flex;gap:8px;">
            <el-button size="small" @click="$router.push(`/entity/${currentNode.type?.toLowerCase()}/${currentNode.id}`)">
              查看详情
            </el-button>
            <el-button size="small" type="primary" @click="expandNode">
              展开邻居
            </el-button>
          </div>
        </div>
      </template>
      <template v-else>
        <p style="color:#909399;text-align:center;">点击节点查看详情</p>
      </template>

      <el-divider />

      <!-- 显示控制 -->
      <div style="font-size:12px;color:#606266;display:flex;flex-direction:column;gap:8px;">
        <div style="display:flex;align-items:center;justify-content:space-between;">
          <span>显示标签</span>
          <el-switch v-model="showLabels" size="small" />
        </div>
        <div>
          <span>关系数量: {{ edgeLimit }}</span>
          <el-slider v-model="edgeLimit" :min="50" :max="500" :step="50" size="small" style="margin-top:4px;" />
        </div>
        <div>
          <span>节点间距: {{ repulsion }}</span>
          <el-slider v-model="repulsion" :min="100" :max="1000" :step="50" size="small" style="margin-top:4px;" />
        </div>
      </div>

      <el-divider />

      <!-- 统计 -->
      <div style="font-size:12px;color:#909399;">
        <p>节点: {{ store.statistics.node_count || 0 }}</p>
        <p>关系: {{ store.statistics.edge_count || 0 }}</p>
      </div>
      <el-button size="small" style="margin-top:8px;width:100%;" @click="onResetView">
        <el-icon><Refresh /></el-icon> 重置视图
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useGraphStore } from '@/stores/graph'
import VChart from 'vue-echarts'
import 'echarts'

const store = useGraphStore()
const searchKeyword = ref('')
const searchLoading = ref(false)
const chartRef = ref(null)
const typeFilter = ref([])  // 动态初始化为全部存在的类型
const currentNode = ref(null)

const showLabels = ref(false)  // 默认隐藏标签，减少密集感
const edgeLimit = ref(200)     // 初始只显示 200 条边
const repulsion = ref(500)     // 节点排斥力

// 中医药主题配色：竹青(药材) / 赭石(方剂) / 朱砂(症状) / 黛青(证候) / 紫檀(功效) / 朱砂(禁忌) / 墨灰(文献)
const catColors = ['#4A7C4F','#A0522D','#C0433B','#1A6B5C','#6B5B8A','#C0433B','#6B7B6A']
const typeMap = { Herb:'药材',Prescription:'方剂',Symptom:'症状',Syndrome:'证候',Effect:'功效',Contraindication:'禁忌',Literature:'文献' }

const relColors = {
  CONTAINS:      '#67c23a',
  TREATS:        '#409eff',
  PAIRS_WITH:    '#e6a23c',
  INDICATES:     '#9b59b6',
  ACCOMPANIES:   '#f56c6c',
  BELONGS_TO:    '#36cfc9',
  CONFLICTS_WITH:'#ff4d4f',
  HAS_EFFECT:    '#fa8c16',
  REFERENCES:    '#909399',
}
const relLabels = {
  CONTAINS:'包含', TREATS:'主治', PAIRS_WITH:'配伍', INDICATES:'指示',
  ACCOMPANIES:'伴随', BELONGS_TO:'归属', CONFLICTS_WITH:'相反',
  HAS_EFFECT:'功效', REFERENCES:'引用',
}

function typeLabel(t) { return typeMap[t] || t }

// 当前图谱中实际存在的关系类型
const activeRelTypes = computed(() => {
  const types = new Set()
  store.edges.forEach(e => {
    const rt = e.relation_type || e.relation
    if (rt) types.add(rt)
  })
  return [...types]
})

// 当前图谱中实际存在的节点类型
const activeNodeTypes = computed(() => {
  const types = new Set()
  store.nodes.forEach(n => {
    if (n.type) types.add(n.type)
  })
  return store.categories
    .filter(c => types.has(c.name))
    .map((c, i) => ({ label: c.label, color: catColors[i] }))
})

// 统计所有数据中的类型（供筛选复选框使用）
const availableTypes = computed(() => {
  const allTypes = new Set()
  store.nodes.forEach(n => { if (n.type) allTypes.add(n.type) })
  // 也检查 store.statistics 中的 entities
  return store.categories.filter(c => allTypes.has(c.name)).map(c => ({ name: c.name, label: c.label }))
})

// 同步过滤器初始值
function syncFilter() {
  if (!typeFilter.value.length && store.categories.length) {
    typeFilter.value = store.categories.map(c => c.name)
  }
}

// 构建 ECharts 配置
const option = computed(() => {
  if (!store.nodes.length) return null

  let data = store.overviewToECharts()

  // 按类型过滤
  if (typeFilter.value.length < 7) {
    const allowed = data.nodes.filter(n => typeFilter.value.includes(n.type))
    const allowedIds = new Set(allowed.map(n => n.id))
    data.nodes = allowed
    data.edges = data.edges.filter(e => allowedIds.has(e.source) && allowedIds.has(e.target))
  }

  // 移除没有边的孤立节点
  const connectedIds = new Set()
  data.edges.forEach(e => { connectedIds.add(e.source); connectedIds.add(e.target) })
  data.nodes = data.nodes.filter(n => connectedIds.has(n.id))

  // 限制边数量
  if (data.edges.length > edgeLimit.value) {
    data.edges = data.edges.slice(0, edgeLimit.value)
  }

  return {
    tooltip: {
      formatter: (p) => {
        if (p.dataType === 'node') {
          return `<b>${p.data.name}</b><br/>${typeLabel(p.data.type)}`
        }
        const edge = p.data
        const label = relLabels[edge.relation_type] || edge.relation_label || edge.relation || ''
        return `<b>${label}</b>`
      },
    },
    legend: { show: false },
    animationDuration: 800,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      layout: 'force',
      data: data.nodes,
      edges: data.edges,
      roam: true,
      draggable: true,
      symbolSize: 26,
      force: {
        repulsion: repulsion.value,
        edgeLength: [80, 250],
        gravity: 0.08,
        friction: 0.5,
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 3 },
        itemStyle: { borderColor: '#333', borderWidth: 2 },
      },
      categories: store.categories.map((c, i) => ({
        name: c.label,
        itemStyle: { color: catColors[i] },
      })),
      label: {
        show: showLabels.value,
        fontSize: 10,
        color: '#555',
        position: 'right',
        distance: 4,
      },
      lineStyle: {
        color: '#d0d4da',
        curveness: 0,
        opacity: 0.4,
      },
    }],
  }
})

async function onNodeClick(params) {
  if (params.dataType === 'node' && params.data) {
    currentNode.value = params.data
  }
}

async function expandNode() {
  if (!currentNode.value) return
  const data = await store.loadNeighbors(currentNode.value.id, 1)
  if (data) {
    const echartsData = store.toEChartsFormat()
    store.nodes = echartsData.nodes
    store.edges = echartsData.edges
  }
}

async function onSearch() {
  if (!searchKeyword.value.trim()) return
  searchLoading.value = true
  try {
    const items = await store.searchNodes(searchKeyword.value.trim())
    if (items.length > 0) {
      const ids = items.map(i => i.entity_id)
      store.nodes = items.map(i => ({
        id: i.entity_id, name: i.name,
        type: i.entity_type?.charAt(0).toUpperCase() + i.entity_type?.slice(1) || 'Herb',
        category: 0,
      }))
      currentNode.value = store.nodes.find(n => n.name === searchKeyword.value.trim()) || store.nodes[0]
      await expandNode()
    } else {
      ElMessage.info('未找到匹配实体')
    }
  } finally {
    searchLoading.value = false
  }
}

async function onResetView() {
  currentNode.value = null
  await store.loadOverview(edgeLimit.value)
}

function onFilterChange() {
  // computed 会自动响应
}

onMounted(async () => {
  await store.loadOverview(edgeLimit.value)
  syncFilter()
})
</script>

<style scoped>
.legend-item {
  display: flex; align-items: center; gap: 8px;
  font-size: 12px; margin: 4px 0;
}
.legend-dot {
  width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
}
.legend-line {
  width: 18px; height: 3px; border-radius: 2px; flex-shrink: 0;
}
.node-card {
  background: #f5f7fa; padding: 12px; border-radius: 6px;
}
.node-name { font-size: 16px; font-weight: 600; }
</style>

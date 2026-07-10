import { defineStore } from 'pinia'
import { ref } from 'vue'
import { graphApi } from '@/api'

export const useGraphStore = defineStore('graph', () => {
  const nodes = ref([])
  const edges = ref([])
  const categories = ref([])
  const statistics = ref({})
  const selectedNode = ref(null)
  const selectedNeighbors = ref([])
  const isLoading = ref(false)

  async function loadOverview(limit = 500) {
    isLoading.value = true
    try {
      const res = await graphApi.overview(limit)
      if (res.data) {
        nodes.value = res.data.nodes || []
        edges.value = res.data.edges || []
        categories.value = res.data.categories || []
        statistics.value = res.data.statistics || {}
      }
    } finally {
      isLoading.value = false
    }
  }

  async function loadNeighbors(entityId, depth = 1) {
    const res = await graphApi.neighbors(entityId, { max_depth: depth, with_properties: true })
    if (res.data) {
      selectedNode.value = res.data.center
      selectedNeighbors.value = res.data
      return res.data
    }
    return null
  }

  async function searchNodes(keyword, entityType) {
    const res = await graphApi.search(keyword, entityType)
    return res.data || []
  }

  function clearSelection() {
    selectedNode.value = null
    selectedNeighbors.value = []
  }

  // 将邻居数据转为 ECharts 格式
  function toEChartsFormat() {
    const n = []
    const e = []

    if (selectedNeighbors.value.nodes) {
      for (const node of selectedNeighbors.value.nodes) {
        const cat = categories.value.findIndex(c => c.name === node.type)
        n.push({
          id: node.id,
          name: node.name,
          category: cat >= 0 ? cat : 0,
          symbolSize: node.is_center ? 42 : 30,
          itemStyle: node.is_center ? { borderColor: '#f56c6c', borderWidth: 3 } : {},
          ...node,
        })
      }
    }

    if (selectedNeighbors.value.edges) {
      for (const edge of selectedNeighbors.value.edges) {
        e.push({
          source: edge.source,
          target: edge.target,
          label: { show: true, formatter: edge.relation_label || edge.relation_type, fontSize: 9 },
          lineStyle: getRelationStyle(edge),
          relation_type: edge.relation_type,
          relation_label: edge.relation_label,
          ...edge,
        })
      }
    }

    return { nodes: n, edges: e }
  }

  // 关系类型 → 线颜色映射（国风主题）
  const relationColors = {
    CONTAINS:      '#4A7C4F',  // 包含 — 竹青
    TREATS:        '#1A6B5C',  // 主治 — 黛青
    PAIRS_WITH:    '#A0522D',  // 配伍 — 赭石
    INDICATES:     '#6B5B8A',  // 指示 — 紫檀
    ACCOMPANIES:   '#C0433B',  // 伴随 — 朱砂
    BELONGS_TO:    '#3B8B8B',  // 归属 — 青碧
    CONFLICTS_WITH:'#C0433B',  // 相反 — 朱砂
    HAS_EFFECT:    '#C08040',  // 功效 — 琥珀
    REFERENCES:    '#7A7060',  // 引用 — 灰墨
  }

  function getRelationStyle(edge) {
    const rt = edge.relation_type || edge.relation
    const color = relationColors[rt] || '#b0b4ba'
    return { color, opacity: 0.7, width: 1.5, curveness: 0 }
  }

  // 全量概览转 ECharts 格式
  function overviewToECharts() {
    const n = nodes.value.map(node => ({
      id: node.id,
      name: node.name,
      category: node.category || 0,
      symbolSize: 28,
      ...node,
    }))

    const e = edges.value.map(edge => ({
      source: edge.source,
      target: edge.target,
      label: { show: false },
      lineStyle: getRelationStyle(edge),
      relation_type: edge.relation_type || edge.relation,
      relation_label: edge.relation_label || edge.label,
      ...edge,
    }))

    return { nodes: n, edges: e }
  }

  return {
    nodes, edges, categories, statistics,
    selectedNode, selectedNeighbors, isLoading,
    loadOverview, loadNeighbors, searchNodes, clearSelection,
    toEChartsFormat, overviewToECharts,
  }
})

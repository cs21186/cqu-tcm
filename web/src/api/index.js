import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({
  baseURL: '/api/v1',
  timeout: 120000,
  headers: { 'Content-Type': 'application/json' },
})

// 响应拦截器
http.interceptors.response.use(
  (res) => {
    const data = res.data
    if (data.code && data.code >= 400) {
      ElMessage.error(data.msg || '请求失败')
      return Promise.reject(new Error(data.msg))
    }
    return data
  },
  (err) => {
    const status = err.response?.status
    const url = err.config?.url
    // 422 验证错误静默处理，不弹窗
    if (status === 422) {
      console.warn('[API 422]', url, err.response?.data)
      return Promise.reject(err)
    }
    const msg = err.response?.data?.msg || err.message || '网络错误'
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

// ── 实体 API ──
export const entityApi = {
  list: (type, params) => http.get(`/${type}s`, { params }),
  getById: (type, id) => http.get(`/${type}s/${id}`),
  create: (type, data) => http.post(`/${type}s`, data),
  update: (type, id, data) => http.put(`/${type}s/${id}`, data),
  delete: (type, id) => http.delete(`/${type}s/${id}`),
  batchDelete: (type, ids) => http.post(`/${type}s/batch-delete`, { ids }),
  batchImport: (type, records) => http.post(`/${type}s/batch-import`, records),
  stats: (type) => http.get(`/${type}s/stats`),
}

// ── 图谱 API ──
export const graphApi = {
  overview: (limit = 500) => http.get('/graph/overview', { params: { limit } }),
  neighbors: (entityId, params = {}) => http.get(`/graph/neighbors/${entityId}`, { params }),
  search: (keyword, entityType) => http.get('/graph/search', { params: { keyword, entity_type: entityType } }),
  prescriptionHerbs: (prescriptionId) => http.get(`/graph/prescription/${prescriptionId}/herbs`),
}

// ── 关系 API ──
export const relationApi = {
  getNeighbors: (entityId, params) => http.get(`/relations/${entityId}`, { params }),
}

// ── RAG 问答 API ──
export const ragApi = {
  askStreamUrl: (params) => {
    const qs = new URLSearchParams(params).toString()
    return `/api/v1/rag/ask/stream?${qs}`
  },
  ingest: (formData) => http.post('/rag/documents/ingest', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
}

// ── Agent API ──
export const agentApi = {
  chatStreamUrl: (params) => {
    const qs = new URLSearchParams(params).toString()
    return `/api/v1/agent/chat/stream?${qs}`
  },
  testTool: (data) => http.post('/agent/tool/test', data),
  entityLink: (text) => http.post('/rag/entity-link', { text }),
}

// ── 日志 API ──
export const logApi = {
  sessions: (params) => http.get('/logs/sessions', { params }),
  sessionDetail: (id) => http.get(`/logs/sessions/${id}`),
  deleteSessions: (ids) => http.delete('/logs/sessions', { data: { session_ids: ids } }),
  messages: (params) => http.get('/logs/messages', { params }),
  operations: (params) => http.get('/logs/operations', { params }),
  imports: (params) => http.get('/logs/imports', { params }),
}

export default http

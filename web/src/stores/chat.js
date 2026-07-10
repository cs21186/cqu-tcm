import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ragApi, agentApi } from '@/api'
import { useAuthStore } from '@/stores/auth'

export const useChatStore = defineStore('chat', () => {
  const authStore = useAuthStore()
  // 消息列表
  const messages = ref([])
  const isStreaming = ref(false)
  const sessionId = ref(null)
  const currentCitations = ref([])
  const currentEntities = ref([])
  const currentFollowups = ref([])

  // 模式: 'rag' | 'agent'
  const mode = ref('rag')
  const ragSessionId = ref(null)  // RAG 会话 ID，复用同一会话

  const lastMessage = computed(() => messages.value[messages.value.length - 1] || null)

  function addMessage(role, content, extra = {}) {
    messages.value.push({
      id: Date.now(),
      role,
      content,
      citations: [],
      entities: [],
      followups: [],
      ...extra,
      time: new Date().toLocaleTimeString(),
    })
  }

  function appendToLast(chunk) {
    const last = lastMessage.value
    if (last && last.role === 'assistant') {
      last.content += chunk
    }
  }

  function setCitations(citations) {
    const last = lastMessage.value
    if (last) last.citations = citations
    currentCitations.value = citations
  }

  function setEntities(entities) {
    const last = lastMessage.value
    if (last) last.entities = entities
    currentEntities.value = entities
  }

  function setFollowups(questions) {
    const last = lastMessage.value
    if (last) last.followups = questions
    currentFollowups.value = questions
  }

  function clearMessages() {
    messages.value = []
    currentCitations.value = []
    currentEntities.value = []
    currentFollowups.value = []
    sessionId.value = null
    ragSessionId.value = null
  }

  // RAG 流式问答
  async function askRAG(question, topK = 5, graphDepth = 1) {
    addMessage('user', question)
    addMessage('assistant', '', { streaming: true })
    isStreaming.value = true

    const params = { question, vector_top_k: topK, graph_depth: graphDepth }
    if (ragSessionId.value) params.session_id = ragSessionId.value
    if (authStore.token) params.token = authStore.token
    const url = ragApi.askStreamUrl(params)

    const eventSource = new EventSource(url)

    return new Promise((resolve, reject) => {
      eventSource.addEventListener('chunk', (e) => {
        appendToLast(JSON.parse(e.data))
      })

      eventSource.addEventListener('citation', (e) => {
        setCitations(JSON.parse(e.data))
      })

      eventSource.addEventListener('entity', (e) => {
        setEntities(JSON.parse(e.data))
      })

      eventSource.addEventListener('followup', (e) => {
        setFollowups(JSON.parse(e.data))
      })

      eventSource.addEventListener('done', (e) => {
        const data = JSON.parse(e.data)
        if (data.session_id) ragSessionId.value = data.session_id
        const last = lastMessage.value
        if (last) last.streaming = false
        isStreaming.value = false
        eventSource.close()
        resolve(data)
      })

      eventSource.addEventListener('error', (e) => {
        isStreaming.value = false
        eventSource.close()
        reject(new Error('流式连接错误'))
      })
    })
  }

  // Agent 流式问答
  async function askAgent(question, maxRounds = 5) {
    addMessage('user', question)
    addMessage('assistant', '', { streaming: true })
    isStreaming.value = true

    const agentParams = { question, max_rounds: maxRounds }
    if (sessionId.value) agentParams.session_id = sessionId.value
    if (authStore.token) agentParams.token = authStore.token
    const url = agentApi.chatStreamUrl(agentParams)

    const eventSource = new EventSource(url)

    return new Promise((resolve, reject) => {
      eventSource.addEventListener('answer_chunk', (e) => {
        appendToLast(JSON.parse(e.data))
      })

      eventSource.addEventListener('done', (e) => {
        const data = JSON.parse(e.data)
        if (data.session_id) sessionId.value = data.session_id
        const last = lastMessage.value
        if (last) last.streaming = false
        isStreaming.value = false
        eventSource.close()
        resolve(data)
      })

      eventSource.addEventListener('error', () => {
        isStreaming.value = false
        eventSource.close()
        reject(new Error('流式连接错误'))
      })
    })
  }

  return {
    messages, isStreaming, sessionId, mode,
    currentCitations, currentEntities, currentFollowups,
    addMessage, appendToLast, clearMessages,
    askRAG, askAgent,
  }
})

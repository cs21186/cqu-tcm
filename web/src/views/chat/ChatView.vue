<template>
  <div class="chat-container">
    <!-- 工具栏 -->
    <div style="display:flex;align-items:center;gap:12px;padding-bottom:8px;">
      <el-radio-group v-model="chatMode" size="small" @change="onModeChange">
        <el-radio-button value="rag"> RAG 知识问答</el-radio-button>
        <el-radio-button value="agent"> Agent 智能分析</el-radio-button>
      </el-radio-group>
      <el-button size="small" text @click="store.clearMessages()" :disabled="store.messages.length===0">
        <el-icon><Delete /></el-icon> 清空对话
      </el-button>
      <el-upload
        v-if="chatMode === 'rag' && auth.isAdmin"
        :show-file-list="false"
        accept=".pdf,.txt,.docx"
        :http-request="uploadDocument"
        style="display:inline-block;"
      >
        <el-button size="small" type="primary" :loading="uploading">
          <el-icon><Upload /></el-icon> 上传资料
        </el-button>
      </el-upload>
      <span v-if="uploadMsg" style="font-size:12px;color:#67c23a;">{{ uploadMsg }}</span>
    </div>

    <!-- 消息列表 -->
    <div class="chat-messages" ref="msgContainer">
      <div v-if="store.messages.length === 0" class="empty-state">
        <el-icon :size="48" color="#c0c4cc"><ChatDotRound /></el-icon>
        <p style="color:#909399;margin-top:12px;"> 你好！我是中医药智能助手</p>
        <p style="color:#c0c4cc;font-size:13px;">
          可切换 RAG（知识问答）或 Agent（智能分析）模式
        </p>
        <div style="margin-top:16px;display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">
          <el-button size="small" round @click="quickAsk('麻黄汤的组成和功效是什么？')">麻黄汤</el-button>
          <el-button size="small" round @click="quickAsk('桂枝汤主治哪些症状？')">桂枝汤</el-button>
          <el-button size="small" round @click="quickAsk('麻黄的性味归经和功效是什么？')">麻黄</el-button>
          <el-button size="small" round @click="quickAsk('发热恶寒无汗属于什么证候？')">辨证示例</el-button>
          <el-button size="small" round @click="quickAsk('甘草在哪些方剂中出现？')">甘草配伍</el-button>
          <el-button size="small" round @click="quickAsk('治疗咳嗽的常用方剂有哪些？')">咳嗽方剂</el-button>
        </div>
      </div>

      <div
        v-for="msg in store.messages" :key="msg.id"
        :class="['message-wrapper', msg.role]"
      >
        <div class="message-avatar">
          <el-icon v-if="msg.role==='user'"><User /></el-icon>
          <el-icon v-else><Sunny /></el-icon>
        </div>

        <div class="message-bubble">
          <!-- 用户消息 -->
          <template v-if="msg.role === 'user'">
            {{ msg.content }}
          </template>

          <!-- AI 回答 -->
          <template v-else>
            <div v-html="renderMarkdown(msg.content)" :class="{ 'streaming-cursor': msg.streaming }"></div>


            <!-- 追问建议 -->
            <div v-if="msg.followups?.length" class="followup-list">
              <el-button
                v-for="(q, i) in msg.followups.slice(0,5)" :key="i"
                size="small" type="primary" link
                @click="quickAsk(q)"
              >
                 {{ q }}
              </el-button>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="chat-input-area">
      <el-input
        v-model="inputText"
        :placeholder="chatMode==='rag' ? '输入中医药问题，如：麻黄汤治疗风寒感冒的原理？' : '输入分析需求，如：统计温性药材的种类和数量'"
        @keydown.enter.exact="sendMessage"
        :disabled="store.isStreaming"
        size="large"
      >
        <template #append>
          <el-button
            @click="sendMessage"
            :loading="store.isStreaming"
            :disabled="!inputText.trim()"
            type="primary"
          >
            <el-icon v-if="!store.isStreaming"><Promotion /></el-icon>
            发送
          </el-button>
        </template>
      </el-input>

      <div style="display:flex;justify-content:space-between;margin-top:6px;">
        <span style="font-size:12px;color:#c0c4cc;">
          {{ chatMode === 'rag' ? '基于教材/药典 + 知识图谱增强回答' : 'Agent 自动调用工具分析数据' }}
        </span>
        <span style="font-size:12px;color:#c0c4cc;">Enter 发送</span>
      </div>
    </div>

    <!-- 引用详情弹窗 -->
    <el-dialog v-model="citationDialog" title="引用详情" width="600px">
      <div style="max-height:400px;overflow-y:auto;">
        <p style="color:#909399;margin-bottom:8px;">
          来源：<strong>{{ currentCitation.source }}</strong> {{ currentCitation.page }}
        </p>
        <el-divider />
        <p style="line-height:1.8;white-space:pre-wrap;">{{ currentCitation.text_preview }}</p>
        <p style="margin-top:12px;color:#909399;font-size:12px;">
          相关度：{{ (currentCitation.similarity*100).toFixed(1) }}%
        </p>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import { useChatStore } from '@/stores/chat'
import { useAuthStore } from '@/stores/auth'
import MarkdownIt from 'markdown-it'

const store = useChatStore()
const auth = useAuthStore()
const chatMode = ref('rag')
const inputText = ref('')
const msgContainer = ref(null)
const citationDialog = ref(false)
const currentCitation = ref({})
const uploading = ref(false)
const uploadMsg = ref('')

const md = new MarkdownIt({ html: true, breaks: true, linkify: true })

function renderMarkdown(text) {
  if (!text) return ''
  return md.render(text)
}

function scrollToBottom() {
  nextTick(() => {
    if (msgContainer.value) {
      msgContainer.value.scrollTop = msgContainer.value.scrollHeight
    }
  })
}

async function sendMessage() {
  const q = inputText.value.trim()
  if (!q || store.isStreaming) return
  inputText.value = ''

  try {
    if (chatMode.value === 'rag') {
      await store.askRAG(q)
    } else {
      await store.askAgent(q)
    }
  } catch (e) {
    store.addMessage('assistant', '抱歉，请求失败，请稍后重试。')
  }
  scrollToBottom()
}

async function uploadDocument(options) {
  uploading.value = true
  uploadMsg.value = ''
  try {
    const formData = new FormData()
    formData.append('file', options.file)
    formData.append('doc_type', 'textbook')
    const http = (await import('@/api')).default
    await http.post('/rag/documents/ingest', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    uploadMsg.value = `${options.file.name} 上传成功`
    setTimeout(() => { uploadMsg.value = '' }, 3000)
  } catch (e) {
    uploadMsg.value = '上传失败'
  } finally {
    uploading.value = false
  }
}

function quickAsk(question) {
  inputText.value = question
  sendMessage()
}

function showCitation(c) {
  currentCitation.value = c
  citationDialog.value = true
}

function onModeChange() {
  // 切换模式不再清空对话，保留上下文
}

watch(() => store.messages.length, scrollToBottom)
</script>

<style scoped>
.empty-state {
  text-align: center;
  padding: 60px 0;
}
</style>

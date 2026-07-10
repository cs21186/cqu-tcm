<template>
  <div style="max-width:900px;margin:0 auto;">
    <div class="tcm-card">
      <h3 style="margin-bottom:16px;"> 病例辨证分析</h3>
      <p style="color:#909399;font-size:14px;margin-bottom:16px;">
        输入患者的症状信息，AI 将模拟中医辨证思维过程，自动追问关键信息，给出证候判断和方药建议。
      </p>

      <!-- 输入区 -->
      <div v-if="step === 0">
        <el-input
          v-model="symptomInput"
          type="textarea"
          :rows="4"
          placeholder="请描述患者的症状，例如：患者头痛、怕冷、流清鼻涕、咳嗽、无汗、脉浮紧..."
        />
        <div style="margin-top:12px;display:flex;gap:8px;align-items:center;">
          <el-button type="primary" @click="startAnalysis" :loading="analyzing">
            <el-icon><FirstAidKit /></el-icon> 开始辨证分析
          </el-button>
          <el-button @click="loadExample">使用示例</el-button>
        </div>
      </div>

      <!-- 分析过程 -->
      <div v-if="step >= 1">
        <!-- 辨证流程 -->
        <el-steps :active="step" finish-status="success" align-center style="margin-bottom:24px;">
          <el-step title="症状收集" />
          <el-step title="追问鉴别" />
          <el-step title="辨证分析" />
          <el-step title="方药建议" />
        </el-steps>

        <!-- 对话区 -->
        <div class="analysis-log" ref="logRef">
          <div v-for="(item, i) in analysisLog" :key="i" class="analysis-item">
            <template v-if="item.type === 'user'">
              <p class="user-text"> {{ item.content }}</p>
            </template>
            <template v-else-if="item.type === 'ai'">
              <div class="ai-text" v-html="renderMd(item.content)"></div>
            </template>
            <template v-else-if="item.type === 'entity'">
              <div class="entity-list">
                <span class="entity-mini-card" v-for="e in item.entities" :key="e.id"
                  @click="$router.push(`/entity/${e.type}/${e.id}`)">
                  {{ e.name }}
                </span>
              </div>
            </template>
            <template v-else-if="item.type === 'tool'">
              <el-alert :title="` 调用工具: ${item.tool_name}`" type="info" :closable="false" style="margin:4px 0;" />
            </template>
          </div>
        </div>

        <!-- 追问输入 -->
        <div v-if="step === 2 && followupQuestions.length" style="margin-top:16px;">
          <p style="margin-bottom:8px;font-weight:600;"> 请补充以下信息：</p>
          <el-checkbox-group v-model="followupAnswers">
            <el-checkbox
              v-for="q in followupQuestions" :key="q"
              :label="q" style="display:block;margin:4px 0;"
            />
          </el-checkbox-group>
          <el-input
            v-model="extraInfo"
            type="textarea"
            :rows="2"
            placeholder="其他补充信息（可选）"
            style="margin-top:8px;"
          />
          <el-button type="primary" style="margin-top:8px;" @click="continueAnalysis" :loading="analyzing">
            继续分析
          </el-button>
        </div>

        <!-- 最终结果 -->
        <div v-if="step >= 4" style="margin-top:16px;text-align:center;">
          <el-button type="primary" @click="resetAnalysis">重新分析</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { agentApi } from '@/api'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({ html: true, breaks: true })
const step = ref(0)
const symptomInput = ref('')
const analyzing = ref(false)
const analysisLog = ref([])
const followupQuestions = ref([])
const followupAnswers = ref([])
const extraInfo = ref('')
const logRef = ref(null)

function renderMd(text) { return md.render(text || '') }

function loadExample() {
  symptomInput.value = '患者男，35岁，头痛发热，恶寒无汗，全身酸痛，咳嗽气喘，痰白清稀。舌淡红，苔薄白，脉浮紧。'
}

async function startAnalysis() {
  if (!symptomInput.value.trim()) return
  analyzing.value = true
  step.value = 1

  analysisLog.value.push({ type: 'user', content: symptomInput.value })

  try {
    // 第一步：实体链接
    const linkRes = await agentApi.entityLink(symptomInput.value)
    if (linkRes.data?.entities?.length) {
      analysisLog.value.push({ type: 'entity', entities: linkRes.data.entities })
    }

    // 第二步：症状追问
    const res = await agentApi.testTool({
      tool_name: 'followup_symptom',
      arguments: { symptom_text: symptomInput.value },
    })

    const result = JSON.parse(res.data?.result || '{}')
    if (result.core_questions) {
      followupQuestions.value = [...result.core_questions, ...(result.additional_questions || [])]
      analysisLog.value.push({
        type: 'ai',
        content: `**初步辨证方向**：${result.preliminary_analysis || '需要进一步收集信息'}\n\n` +
          (result.possible_syndromes?.length ? `可能证候：${result.possible_syndromes.join('、')}` : ''),
      })
      step.value = 2
    }
  } catch (e) {
    analysisLog.value.push({ type: 'ai', content: '分析失败，请重试' })
  }
  analyzing.value = false
  scrollLog()
}

async function continueAnalysis() {
  analyzing.value = true
  step.value = 3

  const combinedInfo = [
    symptomInput.value,
    '补充：' + followupAnswers.value.join('；'),
    extraInfo.value ? '其他：' + extraInfo.value : '',
  ].filter(Boolean).join('\n')

  analysisLog.value.push({ type: 'user', content: combinedInfo })

  try {
    // 使用 Agent 流式分析
    const url = agentApi.chatStreamUrl({
      question: `请对以下病例进行辨证分析，给出证候诊断和方药建议：\n${combinedInfo}`,
      max_rounds: 3,
    })

    const eventSource = new EventSource(url)
    let fullAnswer = ''
    const lastLog = { type: 'ai', content: '' }
    analysisLog.value.push(lastLog)

    eventSource.addEventListener('thought', (e) => {
      try {
        const data = JSON.parse(e.data)
        const text = typeof data === 'string' ? data : data.content || data.thought || ''
        if (text) {
          lastLog.content = ' ' + text
          scrollLog()
        }
      } catch {}
    })

    eventSource.addEventListener('answer_chunk', (e) => {
      try {
        const chunk = JSON.parse(e.data)
        fullAnswer += (typeof chunk === 'string' ? chunk : chunk.content || chunk.data || '')
      } catch {
        fullAnswer += String(e.data)
      }
      lastLog.content = fullAnswer
      scrollLog()
    })

    eventSource.addEventListener('done', () => {
      step.value = 4
      analyzing.value = false
      eventSource.close()
      saveCaseRecord(fullAnswer)
    })

    eventSource.addEventListener('error', () => {
      if (!fullAnswer) lastLog.content = '分析失败，请重试'
      analyzing.value = false
      eventSource.close()
    })

  } catch {
    step.value = 4
    analyzing.value = false
  }
}

function saveCaseRecord(fullAnswer) {
  try {
    const title = (symptomInput.value || '病例分析').slice(0, 40)
    const importFn = () => import('@/api')
    importFn().then(({ default: http }) => {
      http.post('/medical-cases', {
        title: title,
        chief_complaint: symptomInput.value,
        case_discussion: fullAnswer,
        follow_up: [followupAnswers.value.join('；'), extraInfo.value].filter(Boolean).join('\n'),
        difficulty: 'medium',
      }).catch(() => {})
    })
  } catch {}
}

function resetAnalysis() {
  step.value = 0
  symptomInput.value = ''
  analysisLog.value = []
  followupQuestions.value = []
  followupAnswers.value = []
  extraInfo.value = ''
}

function scrollLog() {
  nextTick(() => {
    if (logRef.value) logRef.value.scrollTop = logRef.value.scrollHeight
  })
}
</script>

<style scoped>
.analysis-log {
  max-height: 400px; overflow-y: auto; padding: 12px;
  background: #fafafa; border-radius: 8px; border: 1px solid #e4e7ed;
}
.analysis-item { margin-bottom: 8px; }
.user-text { color: var(--primary); font-size: 14px; background: var(--primary-light); padding: 8px 12px; border-radius: 8px; }
.ai-text { font-size: 14px; padding: 8px 12px; background: #fff; border-radius: 8px; border: 1px solid #e4e7ed; line-height: 1.7; }
.entity-list { display: flex; flex-wrap: wrap; gap: 4px; padding: 4px 0; }
</style>

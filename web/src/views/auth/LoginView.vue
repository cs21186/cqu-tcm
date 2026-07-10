<template>
  <div style="display:flex;justify-content:center;align-items:center;min-height:80vh;">
    <el-card style="width:400px;">
      <h2 style="text-align:center;margin-bottom:20px;">{{ isRegister ? '注册' : '登录' }}</h2>
      <el-form @submit.prevent="submit" label-width="60px">
        <el-form-item label="用户名">
          <el-input v-model="username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密　码">
          <el-input v-model="password" type="password" placeholder="请输入密码" show-password />
        </el-form-item>
        <el-form-item v-if="isRegister" label="邮　箱">
          <el-input v-model="email" placeholder="选填" />
        </el-form-item>
        <el-button type="primary" @click="submit" :loading="loading" style="width:100%;">
          {{ isRegister ? '注册' : '登录' }}
        </el-button>
      </el-form>
      <div style="text-align:center;margin-top:12px;">
        <el-button link @click="isRegister = !isRegister">
          {{ isRegister ? '已有账号？去登录' : '没有账号？去注册' }}
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'

const router = useRouter()
const auth = useAuthStore()
const isRegister = ref(false)
const username = ref('')
const password = ref('')
const email = ref('')
const loading = ref(false)

async function submit() {
  if (!username.value || !password.value) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  loading.value = true
  try {
    let res
    if (isRegister.value) {
      res = await auth.register(username.value, password.value, email.value)
    } else {
      res = await auth.login(username.value, password.value)
    }
    if (res.code === 200) {
      ElMessage.success(isRegister.value ? '注册成功' : '登录成功')
      await auth.initAxios()
      router.push('/chat')
    } else {
      ElMessage.error(res.msg || '操作失败')
    }
  } catch (e) {
    ElMessage.error('请求失败')
  } finally {
    loading.value = false
  }
}
</script>

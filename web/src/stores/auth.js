import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const TOKEN_KEY = 'tcm_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref(JSON.parse(localStorage.getItem('tcm_user') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

  async function login(username, password) {
    const { default: http } = await import('@/api')
    const res = await http.post('/auth/login', { username, password })
    if (res.code === 200) {
      token.value = res.data.token
      user.value = res.data.user
      localStorage.setItem(TOKEN_KEY, token.value)
      localStorage.setItem('tcm_user', JSON.stringify(user.value))
    }
    return res
  }

  async function register(username, password, email = '') {
    const { default: http } = await import('@/api')
    const res = await http.post('/auth/register', { username, password, email })
    if (res.code === 200) {
      return login(username, password)
    }
    return res
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem('tcm_user')
  }

  // 初始化 axios 拦截器
  async function initAxios() {
    const { default: http } = await import('@/api')
    http.interceptors.request.use((config) => {
      if (token.value) {
        config.headers.Authorization = `Bearer ${token.value}`
      }
      return config
    })
    // 401 处理
    http.interceptors.response.use(
      (res) => res,
      (err) => {
        if (err.response?.status === 401) logout()
        return Promise.reject(err)
      }
    )
  }

  return { token, user, isLoggedIn, isAdmin, login, register, logout, initAxios }
})

// src/api/index.js
import axios from 'axios'

// 1. 创建一个自定义的 axios 实例
const request = axios.create({
  baseURL: '/', // 如果接口路径里已经带了 /api，这里就保持 '/'
  timeout: 60000 // 设置超时时间
})

// 2. 配置请求拦截器：每次请求前自动带上 Token
request.interceptors.request.use(
  config => {
    // ⚠️ 注意：这里的 'access_token' 必须和你登录成功时存入 localStorage 的键名一模一样！
    const token = localStorage.getItem('access_token') 
    if (token) {
      // 拼接 Bearer 前缀，这是 JWT 认证的标准格式
      config.headers['Authorization'] = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 3. 配置响应拦截器（可选但推荐）：统一处理 401 报错
request.interceptors.response.use(
  response => {
    return response
  },
  error => {
    // 如果后端返回 401，通常代表 token 失效或过期，可以提示用户重新登录
    if (error.response && error.response.status === 401) {
      console.warn('登录已过期，请重新登录')
      // 这里可以加上清除 token 并跳转到登录页的逻辑
      // localStorage.removeItem('access_token')
      // window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// 4. 提交检查任务
const startInspect = (data) => {
  return request.post('/api/inspect', data)
}

// 5. 检查任务状态（✅ 已修改：/api/status 改为 /api/case）
const checkStatus = (caseId) => {
  return request.get(`/api/case/${caseId}`)
}

// 6. 审核通过（✅ 已修改：/api/approve 改为 /api/review）
const approveDoc = (data) => {
  return request.post('/api/review', data)
}

// 7. 驳回重写
const rejectCase = (data) => {
  return request.post('/api/reject', data)
}

// 8. 集中导出
export {
  startInspect,
  checkStatus,
  approveDoc,
  rejectCase
}
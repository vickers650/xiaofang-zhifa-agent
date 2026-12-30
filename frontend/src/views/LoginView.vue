<template>
  <div class="login-wrapper">
    <div class="bg-glow bg-glow-1"></div>
    <div class="bg-glow bg-glow-2"></div>

    <el-card class="login-card glass-card">
      <div class="logo-area">
        <span class="icon">🚒</span>
        <h2>消防智能执法系统</h2>
        <p>Fire Intelligent Law Enforcement System</p>
      </div>

      <el-tabs v-model="activeTab" class="dark-tabs" stretch>
        <!-- 登录 Tab -->
        <el-tab-pane label="账号登录" name="login">
          <el-form label-position="top" @keyup.enter="handleLogin">
            <el-form-item label="用户名">
              <el-input v-model="loginForm.username" class="custom-input" placeholder="请输入用户名" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="loginForm.password" type="password" show-password class="custom-input" placeholder="请输入密码" />
            </el-form-item>
            <el-button class="submit-btn" @click="handleLogin" :loading="loading">登 录</el-button>
          </el-form>
        </el-tab-pane>

        <!-- 注册 Tab -->
        <el-tab-pane label="注册账号" name="register">
          <el-form label-position="top" @keyup.enter="handleRegister">
            <el-form-item label="用户名">
              <el-input v-model="registerForm.username" class="custom-input" placeholder="设置用户名" />
            </el-form-item>
            <el-form-item label="密码">
              <el-input v-model="registerForm.password" type="password" show-password class="custom-input" placeholder="设置密码" />
            </el-form-item>
            <el-form-item label="角色">
              <el-select v-model="registerForm.role" class="custom-input" style="width: 100%;">
                <el-option label="执法员 (Inspector)" value="inspector" />
                <el-option label="大队长 (Captain)" value="captain" />
              </el-select>
            </el-form-item>
            <el-button class="submit-btn success" @click="handleRegister" :loading="loading">注 册</el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const activeTab = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ username: '', password: '', role: 'inspector' })

// 登录逻辑
const handleLogin = async () => {
  if (!loginForm.username || !loginForm.password) {
    return ElMessage.warning('请输入用户名和密码')
  }
  loading.value = true
  try {
    // 注意：后端 OAuth2 接收的是 x-www-form-urlencoded 格式
    const formData = new URLSearchParams()
    formData.append('username', loginForm.username)
    formData.append('password', loginForm.password)

    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData
    })

    const data = await res.json()
    if (res.ok) {
      ElMessage.success('登录成功！')
      // 保存 Token 和 角色
      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('role', data.role)
      // 跳转到主页
      router.push('/')
    } else {
      ElMessage.error(data.detail || '登录失败')
    }
  } catch (error) {
    ElMessage.error('网络异常，请检查后端是否启动')
  } finally {
    loading.value = false
  }
}

// 注册逻辑
const handleRegister = async () => {
  if (!registerForm.username || !registerForm.password) {
    return ElMessage.warning('请输入用户名和密码')
  }
  loading.value = true
  try {
    const res = await fetch('/api/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(registerForm)
    })

    if (res.ok) {
      ElMessage.success('注册成功，请登录！')
      activeTab.value = 'login'
      loginForm.username = registerForm.username
      loginForm.password = registerForm.password
    } else {
      const err = await res.json()
      ElMessage.error(err.detail || '注册失败')
    }
  } catch (error) {
    ElMessage.error('网络异常')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* 登录页专属样式 */
.login-wrapper {
  min-height: 100vh;
  background-color: #0f172a;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow: hidden;
}
.bg-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(100px);
  opacity: 0.6;
  z-index: 0;
}
.bg-glow-1 { width: 400px; height: 400px; background: rgba(239, 68, 68, 0.2); top: -100px; right: -100px; }
.bg-glow-2 { width: 400px; height: 400px; background: rgba(59, 130, 246, 0.2); bottom: -100px; left: -100px; }

.login-card {
  width: 420px;
  z-index: 1;
  padding: 20px;
  background: rgba(30, 41, 59, 0.7) !important;
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  border-radius: 16px !important;
}
.logo-area { text-align: center; margin-bottom: 20px; color: #e2e8f0; }
.logo-area .icon { font-size: 40px; }
.logo-area h2 { margin: 10px 0 5px; font-weight: 700; letter-spacing: 1px; }
.logo-area p { margin: 0; font-size: 12px; color: #94a3b8; }

/* 覆盖 Element Plus Tab 样式，适配暗黑 */
:deep(.dark-tabs .el-tabs__item) { color: #94a3b8; font-size: 16px; }
:deep(.dark-tabs .el-tabs__item.is-active) { color: #60a5fa; }
:deep(.dark-tabs .el-tabs__nav-wrap::after) { background-color: rgba(255,255,255,0.1); }
:deep(.dark-tabs .el-tabs__active-bar) { background-color: #60a5fa; }

/* 覆盖输入框样式 */
:deep(.custom-input .el-input__wrapper) {
  background-color: rgba(15, 23, 42, 0.6);
  box-shadow: none;
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #fff;
}
:deep(.el-form-item__label) { color: #cbd5e1; }

.submit-btn {
  width: 100%;
  height: 45px;
  font-size: 16px;
  font-weight: bold;
  color: white;
  background: linear-gradient(135deg, #3b82f6, #8b5cf6);
  border: none;
  border-radius: 8px;
  margin-top: 10px;
  cursor: pointer;
}
.submit-btn.success {
  background: linear-gradient(135deg, #10b981, #059669);
}
</style>
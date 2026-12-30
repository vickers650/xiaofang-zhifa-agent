// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue')
  },
  {
    path: '/',
    name: 'Home',
    component: () => import('../views/InspectView.vue'),
    meta: { requiresAuth: true } // 标记此页面需要登录才能访问
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 全局路由守卫：判断是否登录
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  
  if (to.meta.requiresAuth && !token) {
    // 如果去主页但没 Token，踢回登录页
    next('/login')
  } else if (to.path === '/login' && token) {
    // 如果已经有 Token 还想去登录页，直接回主页
    next('/')
  } else {
    next()
  }
})

export default router
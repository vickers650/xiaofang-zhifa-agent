import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true,
    proxy: {
      '/api': {
        target: 'https://d16738a028da383004.gradio.live', // 👈 换成你后端的 8000 穿透链接
        changeOrigin: true,
        secure: false
      }
    }
  }
})
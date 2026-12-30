<template>
  <div class="app-wrapper">
    <!-- 背景光效 -->
    <div class="bg-glow bg-glow-1"></div>
    <div class="bg-glow bg-glow-2"></div>

    <div class="inspect-container">
      <el-card class="glass-card" :body-style="{ padding: '0' }">
        
        <!-- 头部区域 -->
        <div class="header-area">
          <div class="logo-title">
            <span class="icon">🚒</span>
            <div class="title-text">
              <h1>消防智能执法系统</h1>
              <p>Fire Intelligent Law Enforcement System</p>
            </div>
          </div>
          
          <!-- 按钮组 -->
          <div style="display: flex; gap: 10px;">
            <el-button class="history-btn" @click="drawerVisible = true">
              <el-icon><FolderOpened /></el-icon> 历史归档案件
            </el-button>
            <el-button class="history-btn" @click="logout" style="color: #f87171 !important; border-color: rgba(248, 113, 113, 0.3) !important;">
              <el-icon><SwitchButton /></el-icon> 退出
            </el-button>
          </div>
        </div>

        <!-- 表单输入区域 -->
        <div class="form-area">
          <el-form label-position="top">
            
            <el-form-item label="生成文书类型">
              <el-select v-model="form.document_type" class="custom-input" style="width: 100%;">
                <el-option label="责令限期整改通知书" value="责令限期整改通知书" />
                <el-option label="行政处罚决定书" value="行政处罚决定书" />
                <el-option label="临时查封决定书" value="临时查封决定书" />
                <el-option label="火灾事故认定书" value="火灾事故认定书" />
                <el-option label="立案审批表" value="立案审批表" />
              </el-select>
            </el-form-item>

            <el-form-item label="现场情况描述">
              <el-input 
                v-model="form.task" 
                type="textarea" 
                :autosize="{ minRows: 3, maxRows: 6 }" 
                class="custom-input" 
                placeholder="简述现场情况..."
              ></el-input>
            </el-form-item>

            <!-- 照片上传 -->
            <el-form-item label="现场照片上传">
              <div class="upload-group">
                <el-upload class="upload-demo" action="/api/upload" :on-success="handleImageSuccess" :show-file-list="false" accept="image/*" multiple>
                  <el-button class="action-btn primary-btn"><el-icon><Picture /></el-icon> 相册/本地选择</el-button>
                </el-upload>
                <input type="file" accept="image/*" capture="environment" @change="handleCaptureUpload($event, 'image_urls')" style="display: none;" ref="cameraInput" />
                <el-button class="action-btn success-btn" @click="$refs.cameraInput.click()"><el-icon><Camera /></el-icon> 实时拍照</el-button>
              </div>
              <div class="media-preview-grid">
                <div v-for="(url, index) in form.image_urls" :key="index" class="preview-item">
                  <el-image :src="url" fit="cover" class="media-content"></el-image>
                  <div class="delete-btn" @click="removeFile('image_urls', index)">×</div>
                </div>
              </div>
            </el-form-item>

            <!-- 录音上传 -->
            <el-form-item label="现场录音上传">
              <div class="upload-group">
                <el-upload class="upload-demo" action="/api/upload" :on-success="handleAudioSuccess" :show-file-list="false" accept="audio/*" multiple>
                  <el-button class="action-btn primary-btn"><el-icon><Headset /></el-icon> 相册/本地选择</el-button>
                </el-upload>
                <el-button :type="isRecording ? 'danger' : 'success'" class="action-btn success-btn" @click="toggleAudioRecord">
                  <el-icon><Microphone /></el-icon> {{ isRecording ? '停止录音并上传' : '现场实时录音' }}
                </el-button>
              </div>
              <div class="audio-preview-list">
                <div v-for="(url, index) in form.audio_urls" :key="index" class="audio-item">
                  <audio :src="url" controls></audio>
                  <div class="delete-btn" @click="removeFile('audio_urls', index)">×</div>
                </div>
              </div>
            </el-form-item>

            <!-- 视频上传 -->
            <el-form-item label="现场视频上传">
              <div class="upload-group">
                <el-upload class="upload-demo" action="/api/upload" :on-success="handleVideoSuccess" :show-file-list="false" accept="video/*" multiple>
                  <el-button class="action-btn primary-btn"><el-icon><VideoCamera /></el-icon> 相册/本地选择</el-button>
                </el-upload>
                <input type="file" accept="video/*" capture="environment" @change="handleCaptureUpload($event, 'video_urls')" style="display: none;" ref="videoInput" />
                <el-button class="action-btn success-btn" @click="$refs.videoInput.click()"><el-icon><VideoPlay /></el-icon> 现场实时录像</el-button>
              </div>
              <div class="media-preview-grid">
                <div v-for="(url, index) in form.video_urls" :key="index" class="preview-item video-item">
                  <video :src="url" controls class="media-content"></video>
                  <div class="delete-btn" @click="removeFile('video_urls', index)">×</div>
                </div>
              </div>
            </el-form-item>

            <div class="submit-area">
              <el-button class="submit-btn" @click="startInspect" :loading="loading">
                <el-icon v-if="!loading"><Promotion /></el-icon> 开始 AI 协同分析
              </el-button>
            </div>
          </el-form>
        </div>

        <!-- 结果区域 -->
        <div v-if="caseId" class="result-area">
          <div class="case-badge">
            <el-icon><InfoFilled /></el-icon> 案件编号：{{ caseId }}
          </div>
          
          <div v-if="status === 'processing'" class="loading-box">
            <el-progress :percentage="100" :indeterminate="true" :duration="3" :show-text="false" color="#409eff" :stroke-width="4" />
            <p class="loading-text"><el-icon class="is-loading"><Loading /></el-icon> 后台多智能体正在协同调度（视觉分析、语音识别、法条检索、公文排版）...</p>
          </div>

          <div v-if="draftDocument" class="doc-box">
            <div class="doc-header">
              <span>📄 AI 生成的文书草稿</span>
            </div>
            <pre class="doc-content">{{ draftDocument }}</pre>
            
            <!-- 角色权限控制与操作按钮 -->
            <div class="doc-actions">
              <el-button v-if="userRole === 'captain'" type="warning" plain class="action-btn" @click="openRejectDialog">
                <el-icon><CloseBold /></el-icon> 驳回重写
              </el-button>
              
              <el-button v-if="userRole === 'captain'" class="action-btn success-btn" @click="approveCase" :loading="approving">
                <el-icon><Select /></el-icon> 审核通过并归档
              </el-button>
              
              <el-button class="action-btn primary-btn" plain @click="downloadFile(caseId)">
                <el-icon><Download /></el-icon> 下载 Word 文书
              </el-button>
              <el-button type="danger" plain class="action-btn" @click="downloadPdf(caseId)">
                <el-icon><Download /></el-icon> 下载 PDF 公文
              </el-button>
            </div>
          </div>
        </div>

      </el-card>
    </div>

    <!-- 历史归档抽屉 -->
    <el-drawer v-model="drawerVisible" title="历史归档案件" size="400px" class="dark-drawer">
      <el-table :data="historyCases" style="width: 100%" class="dark-table" stripe>
        <el-table-column prop="case_id" label="案号" width="130" />
        <el-table-column prop="created_at" label="归档时间" width="150" />
        <el-table-column label="操作" width="100">
          <template #default="scope">
            <el-button type="primary" link @click="downloadFile(scope.row.case_id)">下载文书</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>

    <!-- 驳回意见弹窗 -->
    <el-dialog v-model="rejectDialogVisible" title="驳回重写" width="400px">
      <el-input v-model="rejectFeedback" type="textarea" :rows="4" placeholder="请输入修改意见，例如：隐患描述不够详细，请重新生成。"></el-input>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="rejectDialogVisible = false" plain>取消</el-button>
          <el-button type="warning" @click="handleReject" :loading="rejecting">确认驳回</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { 
  FolderOpened, Picture, Camera, Headset, Microphone, 
  VideoCamera, VideoPlay, Promotion, InfoFilled, Loading, 
  Select, Download, CloseBold, SwitchButton 
} from '@element-plus/icons-vue'

import { 
  startInspect as apiStartInspect, 
  checkStatus, 
  approveDoc, 
  rejectCase as apiRejectCase 
} from '../api'

const router = useRouter()
const drawerVisible = ref(false)
const historyCases = ref([])

// 获取当前用户角色
const userRole = ref(localStorage.getItem('role') || 'inspector')

// 驳回相关状态
const rejectDialogVisible = ref(false)
const rejectFeedback = ref('')
const rejecting = ref(false)

const form = reactive({
  task: '今天在某商场检查，发现消防通道被严重堵塞。',
  document_type: '责令限期整改通知书',
  image_urls: [], 
  audio_urls: [],
  video_urls: []
})

const loading = ref(false)
const caseId = ref('')
const status = ref('')
const draftDocument = ref('')
const approving = ref(false)
let pollTimer = null

// 上传成功回调
const handleImageSuccess = (response) => {
  if (response && response.url) { form.image_urls.push(response.url); ElMessage.success('照片上传成功！') }
}
const handleAudioSuccess = (response) => {
  if (response && response.url) { form.audio_urls.push(response.url); ElMessage.success('录音上传成功！') }
}
const handleVideoSuccess = (response) => {
  if (response && response.url) { form.video_urls.push(response.url); ElMessage.success('视频上传成功！') }
}
const removeFile = (field, index) => { form[field].splice(index, 1) }

const handleCaptureUpload = async (event, targetArrayName) => {
  const file = event.target.files[0];
  if (!file) return;
  await uploadFileToServer(file, targetArrayName);
  event.target.value = ''; 
}

// 图片压缩
const compressImage = (file) => {
  return new Promise((resolve) => {
    if (!file.type.startsWith('image/')) { resolve(file); return; }
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = (event) => {
      const img = new Image();
      img.src = event.target.result;
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        const MAX_WIDTH = 1920; const MAX_HEIGHT = 1080;
        let width = img.width; let height = img.height;
        if (width > height) { if (width > MAX_WIDTH) { height *= MAX_WIDTH / width; width = MAX_WIDTH; } } 
        else { if (height > MAX_HEIGHT) { width *= MAX_HEIGHT / height; height = MAX_HEIGHT; } }
        canvas.width = width; canvas.height = height;
        ctx.drawImage(img, 0, 0, width, height);
        canvas.toBlob((blob) => {
          const newFile = new File([blob], file.name.replace(/\.[^/.]+$/, "") + ".jpg", { type: 'image/jpeg', lastModified: Date.now() });
          resolve(newFile);
        }, 'image/jpeg', 0.7);
      };
    };
  });
};

// 通用文件上传
const uploadFileToServer = async (file, targetArrayName) => {
  if (file.type.startsWith('image/')) {
    ElMessage.info('正在压缩照片...');
    file = await compressImage(file); 
  }
  const isImage = targetArrayName === 'image_urls';
  const maxSize = isImage ? 10 * 1024 * 1024 : 50 * 1024 * 1024; 
  if (file.size > maxSize) {
    ElMessage.error(`文件太大了 (${(file.size / 1024 / 1024).toFixed(1)}MB)！`); return;
  }
  const formData = new FormData();
  formData.append('file', file);
  try {
    const fileTypeStr = targetArrayName === 'video_urls' ? '视频' : (targetArrayName === 'audio_urls' ? '录音' : '文件');
    ElMessage.info(`正在上传${fileTypeStr}...`);
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 60000);
    
    const token = localStorage.getItem('access_token');
    const res = await fetch('/api/upload', { 
      method: 'POST', 
      headers: token ? { 'Authorization': `Bearer ${token}` } : {},
      body: formData, 
      signal: controller.signal 
    });
    
    clearTimeout(timeoutId);
    if (res.ok) {
      const data = await res.json();
      form[targetArrayName].push(data.url);
      ElMessage.success('上传成功！');
    } else {
      ElMessage.error(`上传失败 (状态码: ${res.status})`);
    }
  } catch (error) {
    ElMessage.error('网络异常，上传失败！');
  }
}

// 录音逻辑
const isRecording = ref(false);
let mediaRecorder = null;
let audioChunks = [];
let audioStream = null; 

const toggleAudioRecord = async () => {
  if (isRecording.value) {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop();
    isRecording.value = false; return;
  }
  try {
    audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    let options = { mimeType: 'audio/webm' };
    if (!MediaRecorder.isTypeSupported(options.mimeType)) options = { mimeType: 'audio/mp4' }; 
    mediaRecorder = new MediaRecorder(audioStream, options);
    audioChunks = [];
    mediaRecorder.ondataavailable = (event) => { if (event.data.size > 0) audioChunks.push(event.data); };
    mediaRecorder.onstop = async () => {
      if (audioStream) { audioStream.getTracks().forEach(track => track.stop()); audioStream = null; }
      const mimeType = mediaRecorder.mimeType || 'audio/webm';
      const extension = mimeType.includes('mp4') ? 'mp4' : 'webm';
      const audioBlob = new Blob(audioChunks, { type: mimeType }); 
      const file = new File([audioBlob], `record_${Date.now()}.${extension}`, { type: mimeType });
      await uploadFileToServer(file, 'audio_urls');
    };
    mediaRecorder.start(); isRecording.value = true; ElMessage.success('开始录音...');
  } catch (err) {
    isRecording.value = false; ElMessage.error('麦克风权限被拒绝或设备不支持！');
  }
};

// 打字机效果
const typeEffect = (text) => {
  draftDocument.value = '';
  let i = 0;
  const timer = setInterval(() => {
    draftDocument.value += text.slice(i, i + 2);
    i += 2;
    if (i >= text.length) {
      clearInterval(timer);
    }
  }, 20); 
};

// 提交任务
const startInspect = async () => {
  loading.value = true
  draftDocument.value = ''
  try {
    const res = await apiStartInspect(form)
    caseId.value = res.data.case_id
    status.value = res.data.status
    
    pollTimer = setInterval(async () => {
      const statusRes = await checkStatus(caseId.value)
      status.value = statusRes.data.status
      if (status.value === 'pending_review') {
        clearInterval(pollTimer)
        loading.value = false
        ElMessage.success('文书生成完毕，请审核')
        const fullText = statusRes.data.draft_document || '';
        typeEffect(fullText);
      }
    }, 3000)
  } catch (error) {
    ElMessage.error('发起任务失败')
    console.error(error)
    loading.value = false
  }
}

// 审核通过
const approveCase = async () => {
  approving.value = true
  try {
    await approveDoc({ case_id: caseId.value, is_approved: true, modified_content: '' })
    ElMessage.success('案件已成功归档')
    caseId.value = ''; draftDocument.value = ''
    setTimeout(() => { drawerVisible.value = true; }, 500)
  } catch (error) {
    ElMessage.error('归档失败')
  } finally {
    approving.value = false
  }
}

// 驳回逻辑
const openRejectDialog = () => {
  rejectFeedback.value = ''
  rejectDialogVisible.value = true
}

const handleReject = async () => {
  if (!rejectFeedback.value) {
    ElMessage.warning('请输入驳回意见')
    return
  }
  rejecting.value = true
  try {
    await apiRejectCase({ 
      case_id: caseId.value, 
      feedback: rejectFeedback.value 
    })
    
    ElMessage.success('已驳回，AI 正在重新生成...')
    rejectDialogVisible.value = false
    draftDocument.value = ''
    status.value = 'processing'
    
    pollTimer = setInterval(async () => {
      const statusRes = await checkStatus(caseId.value)
      status.value = statusRes.data.status
      if (status.value === 'pending_review') {
        clearInterval(pollTimer)
        loading.value = false
        typeEffect(statusRes.data.draft_document || '')
        ElMessage.success('重新生成完毕，请审核')
      }
    }, 3000)
    
  } catch (error) {
    ElMessage.error('驳回请求失败')
  } finally {
    rejecting.value = false
  }
}

// 获取历史记录
const fetchHistory = async () => {
  try {
    const token = localStorage.getItem('access_token');
    const res = await fetch('/api/cases', {
      headers: token ? { 'Authorization': `Bearer ${token}` } : {}
    }) 
    if (res.ok) historyCases.value = await res.json()
  } catch (e) { ElMessage.error('获取历史记录失败') }
}

// 下载 Word
const downloadFile = (id) => {
  if (!id) return;
  const url = `/api/download/${id}`; 
  const link = document.createElement('a');
  link.href = url; link.setAttribute('download', `文书_${id}.docx`);
  document.body.appendChild(link); link.click(); document.body.removeChild(link);
}

// 下载 PDF
const downloadPdf = (id) => {
  if (!id) return;
  ElMessage.info('正在生成 PDF 公文，请稍候...');
  const url = `/api/download_pdf/${id}`;
  const link = document.createElement('a');
  link.href = url;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

// 退出登录
const logout = () => {
  localStorage.removeItem('access_token')
  localStorage.removeItem('role')
  ElMessage.success('已退出登录')
  router.push('/login')
}

watch(drawerVisible, (newVal) => { if (newVal) fetchHistory() })
</script>

<style scoped>
/* ==========================================
   全局背景：暗黑科技风
========================================== */
:global(body) {
  margin: 0;
  padding: 0;
  background-color: #0f172a; 
}
.app-wrapper {
  min-height: 100vh;
  background-color: #0f172a;
  position: relative;
  overflow: hidden;
  padding: 40px 20px;
  box-sizing: border-box;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

/* 动态背景光效 */
.bg-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(100px);
  z-index: 0;
  opacity: 0.6;
}
.bg-glow-1 {
  width: 500px; height: 500px;
  background: rgba(239, 68, 68, 0.3); 
  top: -100px; right: -100px;
}
.bg-glow-2 {
  width: 400px; height: 400px;
  background: rgba(59, 130, 246, 0.3); 
  bottom: -50px; left: -50px;
}

/* ==========================================
   主卡片：毛玻璃拟态
========================================== */
.inspect-container {
  max-width: 900px;
  margin: 0 auto;
  position: relative;
  z-index: 1;
}

.glass-card {
  background: rgba(30, 41, 59, 0.7) !important;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  border-radius: 16px !important;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4) !important;
  color: #e2e8f0;
}

/* ==========================================
   头部样式
========================================== */
.header-area {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 30px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}
.logo-title {
  display: flex;
  align-items: center;
  gap: 12px;
}
.logo-title .icon {
  font-size: 32px;
}
.title-text h1 {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 1px;
  background: linear-gradient(to right, #60a5fa, #a78bfa);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.title-text p {
  margin: 4px 0 0;
  font-size: 12px;
  color: #94a3b8;
  letter-spacing: 0.5px;
}
.history-btn {
  background: rgba(255, 255, 255, 0.05) !important;
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  color: #e2e8f0 !important;
  border-radius: 8px;
}
.history-btn:hover {
  background: rgba(255, 255, 255, 0.1) !important;
}

/* ==========================================
   表单区域
========================================== */
.form-area {
  padding: 30px;
}

:deep(.el-form-item__label) {
  color: #cbd5e1 !important;
  font-weight: 500;
}

.custom-input :deep(.el-input__wrapper),
.custom-input :deep(.el-textarea__inner) {
  background-color: rgba(15, 23, 42, 0.6) !important;
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  box-shadow: none !important;
  color: #e2e8f0 !important;
  border-radius: 8px;
  padding: 12px 16px !important;
  line-height: 1.8 !important; 
  font-family: inherit;
  font-size: 14px;
}
.custom-input :deep(.el-input__wrapper.is-focus),
.custom-input :deep(.el-textarea__inner:focus) {
  border-color: #3b82f6 !important;
}

/* 上传按钮组 */
.upload-group {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}
.action-btn {
  border-radius: 8px !important;
  font-weight: 500;
  border: none;
}
.primary-btn {
  background: rgba(59, 130, 246, 0.2) !important;
  color: #60a5fa !important;
  border: 1px solid rgba(59, 130, 246, 0.3) !important;
}
.primary-btn:hover {
  background: rgba(59, 130, 246, 0.3) !important;
}
.success-btn {
  background: rgba(16, 185, 129, 0.2) !important;
  color: #34d399 !important;
  border: 1px solid rgba(16, 185, 129, 0.3) !important;
}
.success-btn:hover {
  background: rgba(16, 185, 129, 0.3) !important;
}

/* 媒体预览网格 */
.media-preview-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 16px;
}
.preview-item {
  position: relative;
  width: 90px;
  height: 90px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.1);
}
.preview-item.video-item {
  width: 160px;
  height: 90px;
}
.media-content {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.delete-btn {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 20px;
  height: 20px;
  background: rgba(239, 68, 68, 0.9);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  cursor: pointer;
  transition: 0.2s;
}
.delete-btn:hover {
  background: #dc2626;
  transform: scale(1.1);
}

/* 音频列表 */
.audio-preview-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 16px;
}
.audio-item {
  position: relative;
  width: 300px;
  background: rgba(15, 23, 42, 0.6);
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
}
.audio-item audio {
  width: 100%;
  height: 36px;
  outline: none;
}
.audio-item .delete-btn {
  top: -8px;
  right: -8px;
}

/* 提交按钮 */
.submit-area {
  margin-top: 20px;
  text-align: center;
}
.submit-btn {
  width: 100%;
  height: 50px;
  font-size: 18px;
  font-weight: bold;
  color: white !important;
  background: linear-gradient(135deg, #3b82f6, #8b5cf6) !important;
  border: none !important;
  border-radius: 10px !important;
  letter-spacing: 2px;
  transition: all 0.3s;
  box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
}
.submit-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.5);
}

/* ==========================================
   结果展示区域
========================================== */
.result-area {
  padding: 0 30px 30px;
  animation: fadeIn 0.5s ease;
}
.case-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: rgba(59, 130, 246, 0.15);
  color: #60a5fa;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 20px;
  border: 1px solid rgba(59, 130, 246, 0.3);
}

.loading-box {
  background: rgba(15, 23, 42, 0.4);
  padding: 24px;
  border-radius: 12px;
  border: 1px dashed rgba(255, 255, 255, 0.2);
  text-align: center;
}
.loading-text {
  margin-top: 16px;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.doc-box {
  background: rgba(15, 23, 42, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  overflow: hidden;
}
.doc-header {
  background: rgba(255, 255, 255, 0.05);
  padding: 12px 20px;
  font-weight: bold;
  color: #e2e8f0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}
.doc-content {
  padding: 20px;
  margin: 0;
  color: #cbd5e1;
  white-space: pre-wrap;
  font-family: "Fira Code", monospace;
  font-size: 14px;
  line-height: 1.6;
  max-height: 400px;
  overflow-y: auto;
}
.doc-actions {
  padding: 16px 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

/* ==========================================
   抽屉和表格的暗黑适配
========================================== */
:deep(.dark-drawer) {
  background-color: #0f172a !important; 
}

:deep(.dark-drawer .el-drawer__header) {
  background-color: #1e293b !important;
  color: #e2e8f0 !important;
  margin-bottom: 0 !important;
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}
:deep(.dark-drawer .el-drawer__close-btn) {
  color: #94a3b8 !important;
}

:deep(.dark-drawer .el-drawer__body) {
  padding: 20px;
  background-color: #0f172a !important;
}

:deep(.dark-table) {
  --el-table-bg-color: transparent !important;
  --el-table-tr-bg-color: transparent !important;
  --el-table-header-bg-color: rgba(30, 41, 59, 0.8) !important;
  --el-table-border-color: rgba(255, 255, 255, 0.08) !important;
  --el-table-text-color: #cbd5e1 !important;
  --el-table-header-text-color: #94a3b8 !important;
  --el-table-row-hover-bg-color: rgba(59, 130, 246, 0.2) !important;
  background-color: transparent !important;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

:deep(.dark-table .el-table__inner-wrapper),
:deep(.dark-table .el-table__body-wrapper),
:deep(.dark-table .el-table__header-wrapper),
:deep(.dark-table tr),
:deep(.dark-table th.el-table__cell),
:deep(.dark-table td.el-table__cell) {
  background-color: transparent !important;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05) !important;
}

:deep(.dark-table .el-table__row--striped td.el-table__cell) {
  background-color: rgba(30, 41, 59, 0.5) !important;
}

:deep(.dark-table .el-button--primary.is-link) {
  color: #60a5fa !important;
  font-weight: bold;
}
:deep(.dark-table .el-button--primary.is-link:hover) {
  color: #93c5fd !important;
}

:deep(.dark-table td) {
  padding: 12px 0;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

/* 手机端响应式适配 */
@media (max-width: 768px) {
  .app-wrapper { padding: 16px 12px; }
  .header-area { flex-direction: column; align-items: flex-start; gap: 16px; padding: 20px; }
  .form-area { padding: 20px; }
  .result-area { padding: 0 20px 20px; }
  .doc-actions { flex-direction: column; }
  .audio-item { width: 100%; }
}

/* ==========================================
   修复驳回弹窗的白底白字问题 (新增部分)
========================================== */
:deep(.el-dialog) {
  background-color: #1e293b !important;
  border: 1px solid #334155 !important;
}
:deep(.el-dialog__title) {
  color: #e2e8f0 !important;
  font-weight: 600;
}
:deep(.el-dialog .el-input__inner),
:deep(.el-dialog .el-textarea__inner) {
  background-color: rgba(15, 23, 42, 0.6) !important;
  color: #e2e8f0 !important;
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
  box-shadow: none !important;
}
:deep(.el-dialog .el-textarea__inner::placeholder) {
  color: #64748b !important; 
}
:deep(.el-dialog__body) {
  padding-top: 10px;
}
</style>
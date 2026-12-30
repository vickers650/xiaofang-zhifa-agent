# 消防智能执法企业级全栈平台 (xiaofang-zhifa-agent)

基于 Vue3 + FastAPI + LangGraph 多 Agent + 多模态 + Celery/Redis + MinIO + ChromaDB 的消防智能执法全栈系统。

## 核心功能
- 用户注册/登录：JWT + bcrypt，支持执法员 inspector / 大队长 captain 角色权限
- 现场多模态采集：拍照、录像、浏览器录音、前端 Canvas 图片压缩
- MinIO 对象存储上传与公开只读访问
- LangGraph 多 Agent 协同：
  - Supervisor 总控调度
  - Vision / Video / Audio 多模态识别
  - RAG 法规检索：ChromaDB 召回 + gte-rerank-v2 精排 Top3
  - Doc Agent：Qwen-Max 生成责令整改/行政处罚/临时查封/火灾认定/立案审批表
  - Reflect Agent：自动质检格式与法条逻辑，不通过打回重写（最多 2 次防死循环）
- 人工审核闭环：大队长可驳回重写或审核归档
- Word/PDF 文书生成与下载（python-docx + LibreOffice）
- Celery + Redis 异步任务，前端轮询状态并打字机展示草稿

## 技术栈
- 前端：Vue3、Vite、Element Plus、Vue Router、Axios
- 后端：FastAPI、SQLAlchemy Async、SQLite、Pydantic、Celery、Redis
- AI：LangGraph、DashScope、Qwen-Max、text-embedding-v1、gte-rerank-v2
- 存储：ChromaDB、MinIO、SQLite
- 部署：Docker Compose、Kubernetes YAML、cpolarr 内网穿透

## 目录结构
- `backend/`：FastAPI 接口、LangGraph 工作流、Agent 节点、Celery、MinIO 上传
- `frontend/`：Vue3 前端页面与路由
- `finetune/`：微调数据集示例
- `k8s/`：K8s 部署模板
- `docs/`：架构图与流程图（如有）

## 环境变量
复制 `backend/.env.example` 为 `backend/.env` 并填写：

```env
DASHSCOPE_API_KEY=your_dashscope_api_key
SECRET_KEY=your_jwt_secret_key
MINIO_ROOT_USER=myminlo
MINIO_ROOT_PASSWORD=myminlo123
MINIO_PUBLIC_URL=http://127.0.0.1:9000

## 启动
```bash
cd backend
python build_vector_db.py
bash start.sh

cd ../frontend
npm install
npm run dev

import os
import uuid
import json # 👈 新增：用于设置桶策略
from minio import Minio # 👈 新增：MinIO SDK
from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api.routes import router
from app.db.session import engine, Base
# 导入所有的模型以确保它们被注册到 Base 中
from app.db import models 

app = FastAPI(title="消防智能执法多Agent系统 (企业级版)")

# ==========================================
# 核心修复：跨域配置
# ==========================================
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载后端路由
app.include_router(router, prefix="/api")

@app.on_event("startup")
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "后端服务正常运行"}

# ==========================================
# 1. 静态资源挂载 (保留原有的本地静态挂载，以防还有旧图片需要访问)
# ==========================================
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# 获取前端 dist 目录
current_dir = os.path.dirname(os.path.abspath(__file__))
dist_dir = os.path.abspath(os.path.join(current_dir, "..", "..", "frontend", "dist"))

if os.path.exists(dist_dir):
    app.mount("/assets", StaticFiles(directory=os.path.join(dist_dir, "assets")), name="assets")

    # ==========================================
    # 2. 兜底路由放到最后
    # ==========================================
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        return FileResponse(os.path.join(dist_dir, "index.html"))
else:
    @app.get("/")
    def no_frontend():
        return {"error": "未找到前端打包文件", "tips": "请先在 frontend 目录下运行 npm run build"}
    print(f"⚠️ 警告: 未找到前端目录 {dist_dir}，请先执行 npm run build")


# ==========================================
# 3. MinIO 对象存储配置 (新增)
# ==========================================
# ⚠️ 注意：这里的默认值 "myminlo" 和 "myminlo123" 必须与你终端启动 MinIO 时设置的账号密码一致！
minio_client = Minio(
    "127.0.0.1:9000",
    access_key=os.getenv("MINIO_ROOT_USER", "myminlo"),
    secret_key=os.getenv("MINIO_ROOT_PASSWORD", "myminlo123"),
    secure=False
)

BUCKET_NAME = "fire-ai-uploads"

def ensure_bucket():
    """确保存储桶存在，并设置为公开只读"""
    if not minio_client.bucket_exists(BUCKET_NAME):
        minio_client.make_bucket(BUCKET_NAME)
        # 设置桶策略为公开可读，允许前端直接通过 URL 访问
        policy = {
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"AWS": ["*"]},
                "Action": ["s3:GetObject"],
                "Resource": [f"arn:aws:s3:::{BUCKET_NAME}/*"]
            }]
        }
        minio_client.set_bucket_policy(BUCKET_NAME, json.dumps(policy))

# 启动时执行一次检查
ensure_bucket()

# ==========================================
# 4. 修改后的上传接口
# ==========================================
@app.post("/api/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4().hex}{file_extension}"
    
    try:
        # 核心修改：直接把文件流推给 MinIO，不再保存到本地
        minio_client.put_object(
            bucket_name=BUCKET_NAME,
            object_name=unique_filename,
            data=file.file,  # 直接传入文件流
            length=-1,       # 让 MinIO 自动判断大小
            part_size=10 * 1024 * 1024 # 10MB 分片
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传到 MinIO 失败: {str(e)}")
        
    # ==========================================
    # ✅ 修改：使用动态环境变量读取
    # ==========================================
    # 读取环境变量 MINIO_PUBLIC_URL，如果终端没设置，默认用本地的 127.0.0.1:9000
    minio_base_url = os.getenv("MINIO_PUBLIC_URL", "http://127.0.0.1:9000")
    
    # 拼接返回给前端的完整 URL
    file_url = f"{minio_base_url}/{BUCKET_NAME}/{unique_filename}"
    
    return {"url": file_url}
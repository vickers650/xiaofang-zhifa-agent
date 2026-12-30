from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
import os
import subprocess
from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
from typing import List

# 👈 新增：补充导入登录/注册所需的库
from fastapi.security import OAuth2PasswordRequestForm
from app import schemas
from app.api import auth  

# 引入数据库依赖和模型
from app.db.session import get_db
from app.db.models import Case, User
from app.workflow.graph import graph
from app.api.auth import get_current_user 

# 👈 核心修改 1：导入 Celery 任务
from app.celery_app import run_graph_task

router = APIRouter()

# ❌ 删除了原来的 ThreadPoolExecutor 实例化
# executor = ThreadPoolExecutor(max_workers=4)

class InspectRequest(BaseModel):
    task: str
    document_type: str = "责令限期整改通知书"
    image_urls: List[str] = []
    audio_urls: List[str] = []
    video_urls: List[str] = []

class ReviewRequest(BaseModel):
    case_id: str
    is_approved: bool
    modified_content: str = ""

class RejectRequest(BaseModel):
    case_id: str
    feedback: str 

# ❌ 删除了原来的本地后台执行函数 run_graph_in_background

# ==========================================
# 注册接口
# ==========================================
@router.post("/register", response_model=schemas.UserResponse)
async def register(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == user.username))
    db_user = result.scalars().first()
    if db_user:
        raise HTTPException(status_code=400, detail="用户名已被注册")
    
    hashed_pwd = auth.get_password_hash(user.password)
    new_user = User(
        id=str(uuid.uuid4()), 
        username=user.username, 
        hashed_password=hashed_pwd,
        role=user.role
    )
    db.add(new_user)
    await db.commit()
    return new_user

# ==========================================
# 登录接口
# ==========================================
@router.post("/login", response_model=schemas.Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == form_data.username))
    user = result.scalars().first()
    
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    access_token = auth.create_access_token(data={"sub": user.username})
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "role": user.role
    }

# ==========================================
# 发起检查任务
# ==========================================
@router.post("/inspect")
async def start_inspection(req: InspectRequest, current_user: User = Depends(get_current_user)) -> dict:
    case_id = f"case_{uuid.uuid4().hex[:6]}"
    initial_state = {
        "case_id": case_id, 
        "task_description": req.task,
        "document_type": req.document_type, 
        "image_urls": req.image_urls, 
        "audio_urls": req.audio_urls, 
        "video_urls": req.video_urls,
        "history": []
    }
    config = {"configurable": {"thread_id": case_id}}
    
    # 👈 核心修改 2：使用 Celery 异步队列提交任务
    run_graph_task.delay(initial_state, config)
    
    return {"case_id": case_id, "status": "processing", "message": "任务已接收，后台正在处理..."}

# ==========================================
# 查询任务状态
# ==========================================
@router.get("/case/{case_id}")
async def get_case_status(case_id: str, current_user: User = Depends(get_current_user)) -> dict:
    config = {"configurable": {"thread_id": case_id}}
    state = graph.get_state(config)
    if not state.values:
        raise HTTPException(status_code=404, detail="案件未找到")
    is_pending = "human_review" in state.next
    return {
        "case_id": case_id,
        "status": "pending_review" if is_pending else "processing",
        "draft_document": state.values.get("draft_document")
    }

# ==========================================
# 审核通过
# ==========================================
@router.post("/review")
async def human_approval(req: ReviewRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)) -> dict:
    if current_user.role != "captain":
        raise HTTPException(status_code=403, detail="权限不足，只有大队长可以审核归档！")

    config = {"configurable": {"thread_id": req.case_id}}
    state = graph.get_state(config)
    if not state.values:
        raise HTTPException(status_code=404, detail="案件不存在")
        
    graph.update_state(config, {"is_approved": req.is_approved}, as_node="human_review")
    
    # 注意：这里是把图跑完的逻辑，如果耗时较长，理论上这里也应该异步。
    # 但是因为你前端点审核是通过 API 且要求马上返回响应，这里用同步 stream 跑完也是可以的。
    for _ in graph.stream(None, config, stream_mode="values"):
        pass

    existing_case = await db.get(Case, req.case_id)
    if not existing_case:
        new_case = Case(
            id=req.case_id,
            task=state.values.get("task_description", "未记录"),
            status="已归档",
            doc_path=state.values.get("final_document_path", "")
        )
        db.add(new_case)
        await db.commit()

    return {"status": "success", "message": "审核完成，案件已归档"}

# ==========================================
# 驳回重写
# ==========================================
@router.post("/reject")
async def reject_case(req: RejectRequest, current_user: User = Depends(get_current_user)) -> dict:
    if current_user.role != "captain":
        raise HTTPException(status_code=403, detail="权限不足，只有大队长可以驳回重写！")

    config = {"configurable": {"thread_id": req.case_id}}
    state = graph.get_state(config)
    if not state.values:
        raise HTTPException(status_code=404, detail="案件不存在")

    print(f"⚠️ 案件 {req.case_id} 被大队长驳回，意见：{req.feedback}")
    
    graph.update_state(config, {
        "review_feedback": req.feedback, 
        "next_action": "doc",
        "retry_count": 0, 
        "draft_document": None 
    })

    # 👈 核心修改 3：驳回重写也提交给 Celery
    # 注意：这里传入 None 作为 initial_state，LangGraph 会自动从当前 config 的断点继续跑
    run_graph_task.delay(None, config)

    return {"status": "success", "message": "已驳回重写，请等待重新生成..."}

# ==========================================
# 获取历史记录
# ==========================================
@router.get("/cases")
async def get_all_cases(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[dict]:
    result = await db.execute(select(Case).order_by(Case.created_at.desc()))
    cases = result.scalars().all()
    
    return [
        {
            "case_id": c.id, 
            "task": c.task, 
            "status": c.status,
            "created_at": c.created_at.strftime("%Y-%m-%d %H:%M") if c.created_at else ""
        } for c in cases
    ]

# ==========================================
# 下载 Word 和 PDF
# ==========================================
@router.get("/download/{case_id}")
async def download_doc(case_id: str) -> FileResponse:
    file_path = f"./outputs/doc_{case_id}.docx"
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(
        path=file_path, 
        filename=f"整改通知书_{case_id}.docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )

@router.get("/download_pdf/{case_id}")
async def download_pdf(case_id: str) -> FileResponse:
    docx_path = f"./outputs/doc_{case_id}.docx"
    pdf_dir = "./outputs"
    pdf_path = f"./outputs/doc_{case_id}.pdf"
    
    if not os.path.exists(docx_path):
        raise HTTPException(status_code=404, detail="Word 源文件不存在")
        
    try:
        await run_in_threadpool(
            subprocess.run,
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", pdf_dir, docx_path],
            check=True
        )
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"PDF转换失败: {str(e)}")
        
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=500, detail="PDF文件生成失败")
        
    headers = {
        "Content-Disposition": f"attachment; filename=law_doc_{case_id}.pdf"
    }
    
    return FileResponse(
        path=pdf_path, 
        filename=f"执法文书_{case_id}.pdf", 
        media_type="application/pdf",
        headers=headers
    )
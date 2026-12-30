# backend/app/agents/state.py
from typing import TypedDict, List, Annotated
import operator

class FireInspectionState(TypedDict):
    case_id: str
    task_description: str
    document_type: str 
    image_urls: List[str]   
    audio_urls: List[str]   
    video_urls: List[str]   
    
    intent: str
    next_action: str
    
    vision_result: str
    audio_result: str
    video_result: str    
    
    rag_result: str
    risk_assessment: str
    draft_document: str
    final_document_path: str
    is_approved: bool
    
    # 👈 新增：用于反思机制和防死循环控制的字段
    review_feedback: str  # 记录质检员的打回意见
    retry_count: int      # 记录重写次数

    history: Annotated[List[str], operator.add]
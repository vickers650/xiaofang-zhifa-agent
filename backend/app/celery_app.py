# backend/app/celery_app.py
from celery import Celery
from app.workflow.graph import graph

# 初始化 Celery，broker 和 backend 都指向本地的 Redis
celery_app = Celery(
    "tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task
def run_graph_task(initial_state, config):
    """
    在后台 Worker 中执行 LangGraph 的流式运行
    """
    for _ in graph.stream(initial_state, config, stream_mode="values"):
        pass
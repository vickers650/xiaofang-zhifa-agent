# backend/app/workflow/graph.py
import sqlite3
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from app.agents.state import FireInspectionState

# 👈 核心修改 1：导入中加上 reflect_node
from app.agents.nodes import supervisor_node, vision_node, video_node, audio_node, rag_node, doc_node, reflect_node

def human_review_node(state: dict):
    return {"history": ["Human: 审核通过"]}

def archive_node(state: dict):
    print(f"✅ 归档案件: {state['case_id']}")
    return {"history": ["Archive: 案件已归档"]}

def route_supervisor(state: dict):
    return state["next_action"]

builder = StateGraph(FireInspectionState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("vision", vision_node)
builder.add_node("video", video_node) 
builder.add_node("audio", audio_node)
builder.add_node("rag", rag_node)
builder.add_node("doc", doc_node)
builder.add_node("human_review", human_review_node)
builder.add_node("archive", archive_node)

# 👈 核心修改 2：添加 reflect 节点
builder.add_node("reflect", reflect_node) 

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "vision": "vision", 
        "video": "video", 
        "audio": "audio", 
        "rag": "rag", 
        "doc": "doc", 
        "FINISH": "human_review" # 这里保留作为兜底
    }
)

# 👈 核心修改 3：子节点返回总控的循环，把 doc 移除！
for agent in ["vision", "video", "audio", "rag"]:
    builder.add_edge(agent, "supervisor")

# 👈 核心修改 4：原 doc 做完后，去 reflect 进行质检
builder.add_edge("doc", "reflect")

# 👈 核心修改 5：添加条件路由：根据反思结果决定下一步
builder.add_conditional_edges(
    "reflect",
    lambda x: x.get("next_action"), # 读取 reflect_node 返回的 next_action
    {
        "doc": "doc",                  # 如果被打回，就回到 doc 节点重写
        "human_review": "human_review" # 如果通过，就去人工审核
    }
)

builder.add_edge("human_review", "archive")
builder.add_edge("archive", END)

conn = sqlite3.connect("checkpoints.db", check_same_thread=False)
memory = SqliteSaver(conn)

graph = builder.compile(checkpointer=memory, interrupt_before=["human_review"])
# backend/build_vector_db.py
import os
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv

load_dotenv()

# 1. 读取法条文本
file_path = "data/fire_law.txt"
if not os.path.exists(file_path):
    raise FileNotFoundError(f"找不到文件 {file_path}，请先创建一个！")

with open(file_path, "r", encoding="utf-8") as f:
    raw_text = f.read()

# 2. 文本切片 (每段 500 字，重叠 50 字)
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500, 
    chunk_overlap=50,
    separators=["\n\n", "\n", "。", "！", "？", " ", ""]
)
docs = text_splitter.create_documents([raw_text])
print(f"✅ 成功切分法条，共 {len(docs)} 个片段。")

# 3. 初始化百炼向量模型
# 注意：这里的 API Key 最好从 .env 里读
api_key = os.getenv("DASHSCOPE_API_KEY")
embeddings = DashScopeEmbeddings(
    model="text-embedding-v1", 
    dashscope_api_key=api_key
)

# 4. 存入 ChromaDB (会生成在 backend/chroma_db 文件夹)
print("⏳ 正在转成向量并存入数据库...")
vectorstore = Chroma.from_documents(
    documents=docs,
    embedding=embeddings,
    persist_directory="./chroma_db"
)
print("🎉 向量库构建完成！本地已生成 chroma_db 文件夹。")
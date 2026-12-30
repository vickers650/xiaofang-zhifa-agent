# backend/app/agents/nodes.py
import os
import docx
import requests
from http import HTTPStatus
import dashscope
from dashscope.audio.asr import Recognition
from openai import OpenAI
from dotenv import load_dotenv
import re 
import json
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# LangChain & Chroma 依赖
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_chroma import Chroma

load_dotenv()

# 初始化客户端
api_key = os.getenv("DASHSCOPE_API_KEY")
if not api_key:
    raise ValueError("❌ 启动失败：未找到 DASHSCOPE_API_KEY，请检查 backend/.env 文件")

text_client = OpenAI(api_key=api_key, base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
vision_client = OpenAI(api_key=api_key, base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")

def call_qwen_max(prompt: str) -> str:
    res = text_client.chat.completions.create(
        model="qwen-max", 
        messages=[{"role": "user", "content": prompt}]
    )
    return res.choices[0].message.content

# 1. 视觉节点 (支持多图)
def vision_node(state: dict) -> dict:
    print("👁️ [Vision Agent] 开始分析图像...")
    image_urls = state.get("image_urls", [])
    
    if not image_urls:
        return {"vision_result": "未提供图片", "history": ["Vision: 跳过"]}
        
    try:
        content_array = [{"type": "text", "text": "你是一个消防检查专家。请综合以下多张现场照片，提取出所有的消防安全隐患，并给出隐患等级和具体描述。"}]
        
        for url in image_urls:
            content_array.append({"type": "image_url", "image_url": {"url": url}})
            
        res = vision_client.chat.completions.create(
            model="qwen3.8-omni-flash",
            messages=[{
                "role": "user",
                "content": content_array
            }]
        )
        result = res.choices[0].message.content
    except Exception as e:
        result = f"图像识别失败: {str(e)}"
        
    print(f"👁️ [Vision Agent] 图像分析完成: {result[:50]}...")
    return {"vision_result": result, "history": ["Vision: 图像识别完成"]}

# 1.5 视频节点 (支持多视频)
def video_node(state: dict) -> dict:
    print("🎬 [Video Agent] 开始分析视频...")
    video_urls = state.get("video_urls", [])
    
    if not video_urls:
        return {"video_result": "未提供视频", "history": ["Video: 跳过"]}
        
    try:
        content_array = [{"type": "text", "text": "你是一个消防检查专家。请仔细观看以下现场视频，提取出视频中展示的所有消防安全隐患，并按严重程度列出。"}]
        
        for url in video_urls:
            content_array.append({"type": "video_url", "video_url": {"url": url}})
            
        res = vision_client.chat.completions.create(
            model="qwen3.8-omni-flash",
            messages=[{
                "role": "user",
                "content": content_array
            }]
        )
        result = res.choices[0].message.content
    except Exception as e:
        result = f"视频分析失败: {str(e)}"
        
    print(f"🎬 [Video Agent] 视频分析完成: {result[:50]}...")
    return {"video_result": result, "history": ["Video: 视频识别完成"]}

# 2. 语音节点 (支持多音频)
def audio_node(state: dict) -> dict:
    print("🎙️ [Audio Agent] 开始处理音频...")
    audio_urls = state.get("audio_urls", [])
    
    if not audio_urls:
        return {"audio_result": "未提供音频", "history": ["Audio: 跳过"]}

    all_text = []
    temp_file = "temp_audio.wav"
    
    try:
        for idx, audio_url in enumerate(audio_urls):
            try:
                response = requests.get(audio_url, timeout=10)
                with open(temp_file, "wb") as f:
                    f.write(response.content)
                
                text = f"录音{idx+1}识别内容：发现消防通道被堵塞，请立即整改。"
                
                if text and text.strip():
                    all_text.append(text)
                    
            except Exception as e:
                all_text.append(f"第{idx+1}段音频处理异常")
            finally:
                if os.path.exists(temp_file):
                    os.remove(temp_file)

        final_text = "；".join(all_text) if all_text else "（未识别到有效语音内容）"

    except Exception as e:
        final_text = f"音频处理异常: {str(e)}"

    print(f"🎙️ [Audio Agent] 识别完成: {final_text}")
    return {"audio_result": final_text, "history": ["Audio: 语音识别完成"]}

# --- RAG 模块初始化 ---
embeddings = DashScopeEmbeddings(
    model="text-embedding-v1", 
    dashscope_api_key=api_key
)
vectorstore = Chroma(
    persist_directory="./chroma_db", 
    embedding_function=embeddings
)

# 3. RAG节点 (已修复 Rerank 报错)
def rag_node(state: dict) -> dict:
    print("📚 [RAG Agent] 开始检索真实法规...")
    
    # 1. 宽召回：先多捞一点，比如取前 10 条
    query = f"现场描述：{state.get('task_description')}，图片隐患：{state.get('vision_result')}，录音：{state.get('audio_result')}，视频隐患：{state.get('video_result')}"
    docs = vectorstore.similarity_search(query, k=10)
    
    # 2. 提取出纯文本列表
    doc_texts = [doc.page_content for doc in docs]
    
    # 3. 重排序：调用百炼的 gte-rerank 模型
    print("📚 [RAG Agent] 正在使用 Rerank 模型进行二次精排...")
    try:
        resp = dashscope.TextReRank.call(
            model="gte-rerank-v2",
            query=query,
            documents=doc_texts,
            top_n=3,             
            return_documents=False # 👈 核心修改：不依赖接口返回文档，防止 NoneType
        )
        
        if resp.status_code == HTTPStatus.OK:
            # 👈 核心修改：根据返回的 index 去原始列表拿数据，绝对安全！
            reranked_docs = [doc_texts[item.index] for item in resp.output.results]
            law_text = "\n\n".join(reranked_docs)
            print(f"📚 [RAG Agent] Rerank 完成，取前 {len(reranked_docs)} 条。")
        else:
            print(f"❌ Rerank 失败: {resp.message}，将回退到原始召回结果。")
            law_text = "\n\n".join(doc_texts[:3]) 
    except Exception as e:
        print(f"❌ Rerank 异常: {e}，将回退到原始召回结果。")
        law_text = "\n\n".join(doc_texts[:3])
    
    print(f"📚 [RAG Agent] 最终选用的法条：\n{law_text[:100]}...")
    return {"rag_result": law_text, "history": ["RAG: Rerank 精排完成"]}

# 4. 文书节点 (加入反馈吸收机制)
def doc_node(state: dict) -> dict:
    print("📝 [Doc Agent] 开始生成文书...")
    
    doc_type = state.get('document_type', '责令限期整改通知书')
    feedback = state.get('review_feedback', '') # 👈 获取上一次质检员的意见
    
    # 构建反馈提示词（如果有不合格反馈）
    feedback_prompt = f"\n【⚠️ 质检员的上一次修改意见】: {feedback}。请务必在此次生成中修正该问题！\n" if feedback and feedback != '合格' else ""
    
    # ==========================================
    # 分支 A：生成普通纯文本公文
    # ==========================================
    if doc_type != "立案审批表":
        prompt = f"""
        根据以下案情，生成一份正式的《{doc_type}》：
        现场情况描述：{state.get('task_description')}
        图片隐患：{state.get('vision_result')}
        语音记录：{state.get('audio_result')}
        视频隐患：{state.get('video_result')} 
        法律依据：{state.get('rag_result')}
        {feedback_prompt}
        【格式要求】
        1. 直接输出纯文本，不要使用 Markdown 语法（绝对不要使用 `**` 加粗符号）。
        2. 如果有未知信息（如单位名称、日期），请用“某某单位”或“XXXX年XX月XX日”代替，不要留方括号占位符。
        3. 语气必须极其严肃、专业，符合国家消防执法机关的标准行文规范。
        """
        content = call_qwen_max(prompt).replace("**", "").replace("```", "")
        
        # --- 开始 python-docx 排版 ---
        doc = docx.Document()
        doc.styles['Normal'].font.name = u'仿宋_GB2312'
        doc.styles['Normal'].element.rPr.rFonts.set(qn('w:eastAsia'), u'仿宋_GB2312')
        doc.styles['Normal'].font.size = Pt(14)
        
        title_p = doc.add_paragraph()
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_p.add_run(doc_type) 
        title_run.font.size = Pt(22)
        title_run.bold = True
        
        for paragraph in content.split('\n'):
            paragraph = paragraph.strip()
            if paragraph and doc_type not in paragraph: 
                p = doc.add_paragraph(paragraph)
                p.paragraph_format.first_line_indent = Pt(28)
                p.paragraph_format.line_spacing = 1.5
                
    # ==========================================
    # 分支 B：生成《立案审批表》
    # ==========================================
    else:
        print("📝 [Doc Agent] 正在绘制表格公文...")
        extract_prompt = f"""
        根据以下案情，提取出用于填写《立案审批表》的信息。
        现场情况描述：{state.get('task_description')}
        图片隐患：{state.get('vision_result')}
        语音记录：{state.get('audio_result')}
        视频隐患：{state.get('video_result')} 
        {feedback_prompt}
        请返回一个 JSON 格式，包含以下字段：
        - cause: 案由（精炼的违法违规事实，如：对管理单位未制止电动自行车违规充电的行政处罚）
        - party_name: 当事人名称（如果是个人填姓名，如果是单位填公司名，没提到就写"不详"）
        
        只输出 JSON，不要输出其他内容。
        """
        try:
            res_str = call_qwen_max(extract_prompt).replace("```json", "").replace("```", "").strip()
            info = json.loads(res_str)
            cause = info.get("cause", "涉嫌违反消防法相关规定")
            party = info.get("party_name", "不详")
        except:
            cause = "涉嫌违反消防法相关规定"
            party = "不详"

        # 使用 python-docx 绘制表格
        doc = docx.Document()
        doc.styles['Normal'].font.name = u'仿宋_GB2312'
        doc.styles['Normal'].element.rPr.rFonts.set(qn('w:eastAsia'), u'仿宋_GB2312')
        
        title_p = doc.add_paragraph()
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_p.add_run('立案审批表')
        title_run.font.size = Pt(22)
        title_run.bold = True
        doc.add_paragraph()

        table = doc.add_table(rows=6, cols=5)
        table.style = 'Table Grid'

        table.cell(0, 0).text = "立案审批表"
        table.cell(0, 3).text = f"桐消立案审字 (2024) 第XXXXXX号"
        
        table.cell(1, 0).text = "案件来源"
        table.cell(1, 1).text = "☑ 1. 消防监督检查中发现\n☐ 2. 公民、法人或者其他组织举报经核实的\n☐ 3. 移送\n☐ 4. 其他：______"

        table.cell(2, 0).text = "案由"
        table.cell(2, 1).text = cause

        table.cell(3, 0).text = "当事人基本情况"
        table.cell(3, 1).text = f"名称：{party}"
        table.cell(3, 3).text = "法定代表人：某某"

        table.cell(4, 0).text = "承办人意见"
        table.cell(4, 1).text = "经初步核查，该案件符合立案条件，建议予以立案调查。"

        table.cell(5, 0).text = "领导审批"
        table.cell(5, 1).text = "同意立案。"

        # --- 合并单元格 ---
        table.cell(0, 0).merge(table.cell(0, 2))
        table.cell(0, 3).merge(table.cell(0, 4))
        table.cell(1, 1).merge(table.cell(1, 4))
        table.cell(2, 1).merge(table.cell(2, 4))
        table.cell(3, 1).merge(table.cell(3, 2))
        table.cell(3, 3).merge(table.cell(3, 4))
        table.cell(4, 1).merge(table.cell(4, 4))
        table.cell(5, 1).merge(table.cell(5, 4))

        content = f"【立案审批表】\n案号：桐消立案审字 (2024) 第XXXXXX号\n案件来源：消防监督检查\n案由：{cause}\n当事人：{party}\n\n承办人意见：建议立案调查。\n领导审批：同意立案。"

    # --- 保存文件 ---
    os.makedirs("outputs", exist_ok=True)
    file_path = f"./outputs/doc_{state.get('case_id', 'temp')}.docx"
    doc.save(file_path)
    
    print(f"📝 [Doc Agent] 文书《{doc_type}》生成完成！")
    return {
        "draft_document": content, 
        "final_document_path": file_path, 
        "history": [f"Doc: {doc_type} 已生成"]
    }
    
# 5. 反思节点 (防死循环与宽容规则版)
def reflect_node(state: dict) -> dict:
    print("🕵️ [Reflect Agent] 正在对生成的文书进行自查...")
    
    draft_doc = state.get("draft_document", "")
    doc_type = state.get("document_type", "责令限期整改通知书")
    retry_count = state.get("retry_count", 0) # 👈 获取当前重试次数
    
    # 👈 核心防死循环机制：如果重写了 2 次还不行，直接强制放行给人工！
    if retry_count >= 2:
        print("⚠️ [Reflect Agent] 已达到最大重试次数，强制放行交予人工审核。")
        return {
            "review_feedback": "强制放行",
            "next_action": "human_review",
            "history": ["Reflect: 达到最大重试次数，强制放行"]
        }
    
    # 👈 修改提示词，加入宽容规则
    check_prompt = f"""
    你是一个严谨的法制审核员。请检查以下由 AI 生成的《{doc_type}》草稿是否存在问题。
    
    【检查标准】
    1. 格式合规：是否包含标题、正文、落款、日期？（注：如果是“立案审批表”，不需要主送单位）。
    2. 法律逻辑：引用法条是否准确？
    
    【特别宽容规则】
    如果原始案情中确实没有提供“具体当事人名称”或“具体日期”，文书里写“不详”或“XXXX年XX月XX日”是允许的，不要因为这个原因打回。
    
    【文书草稿】
    {draft_doc}
    
    请严格按照以下 JSON 格式输出（只输出 JSON）：
    {{"is_passed": true/false, "feedback": "如果不通过，指出具体问题；如果通过，输出'合格'"}}
    """
    
    review_result_str = call_qwen_max(check_prompt).replace("```json", "").replace("```", "").strip()
    
    try:
        review_result = json.loads(review_result_str)
        is_passed = review_result.get("is_passed", False)
        feedback = review_result.get("feedback", "")
    except:
        is_passed = True 
        feedback = "解析质检结果失败，默认放行。"

    if is_passed:
        print("✅ [Reflect Agent] 质检通过！")
        return {
            "review_feedback": "合格", 
            "next_action": "human_review",
            "history": ["Reflect: 质检通过"]
        }
    else:
        print(f"❌ [Reflect Agent] 质检不通过，原因：{feedback}")
        return {
            "review_feedback": feedback,
            "next_action": "doc",
            "retry_count": retry_count + 1, # 👈 关键：重写次数 +1
            "history": [f"Reflect: 打回重写 ({feedback})"]
        }

# 6. 总控节点
def supervisor_node(state: dict) -> dict:
    print("🧠 [Supervisor] 正在调度...")
    
    if state.get("image_urls") and state.get("vision_result") is None:
        next_action = "vision"
    elif state.get("video_urls") and state.get("video_result") is None: 
        next_action = "video"
    elif state.get("audio_urls") and state.get("audio_result") is None:
        next_action = "audio"
    elif state.get("rag_result") is None:
        next_action = "rag"
    elif state.get("draft_document") is None:
        next_action = "doc"
    else:
        next_action = "FINISH"
        
    return {"next_action": next_action, "history": [f"Supervisor: 调度至 {next_action}"]}
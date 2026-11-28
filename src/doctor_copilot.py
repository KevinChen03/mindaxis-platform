# src/doctor_copilot.py
import streamlit as st
import os
import uuid
from dotenv import load_dotenv
from duckduckgo_search import DDGS
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# 引入数据库底层支撑
from database import SessionLocal, User, Report, ReportShare, Relation, PatientNote, KnowledgeItem
from sqlalchemy import or_
from security import verify_launch_token

load_dotenv()


# ==========================================
# 🛠️ 核心工具库 (The Arsenal)
# ==========================================

@tool
def search_knowledge_base(query: str, config: RunnableConfig) -> str:
    """【必选工具】当医生询问诊疗方案、话术、独家经验，或要求“查阅我的知识库”时调用。
    输入参数为搜索关键词。"""

    # 🌟 修复：不再依赖 st.session_state，直接从安全配置中提取 doctor_id
    doctor_id = config["configurable"].get("doctor_id")
    if not doctor_id: return "无法获取医生身份认证。"

    db = SessionLocal()
    items = db.query(KnowledgeItem).filter(
        KnowledgeItem.doctor_id == doctor_id,
        or_(
            KnowledgeItem.title.contains(query),
            KnowledgeItem.tags.contains(query),
            KnowledgeItem.content.contains(query)
        )
    ).order_by(KnowledgeItem.updated_at.desc()).limit(3).all()
    db.close()

    if not items:
        return f"在医生的专属知识库中没有找到关于 '{query}' 的直接记录。请尝试换个关键词或使用联网搜索。"

    result = "从您的私人知识库中检索到以下经验：\n"
    for item in items:
        result += f"- **【{item.title}】** (标签: {item.tags})\n  核心内容: {item.content[:200]}...\n\n"
    return result


@tool
def get_patient_data(patient_username: str, config: RunnableConfig) -> str:
    """当医生询问特定患者的情况、历史测评报告、临床笔记时调用。
    输入参数为患者的准确用户名。"""

    # 强力清洗大模型传来的参数
    clean_username = patient_username.strip(" '\"")

    # 🌟 修复：不再依赖 st.session_state，直接从安全配置中提取 doctor_id
    doctor_id = config["configurable"].get("doctor_id")
    if not doctor_id: return "无法获取医生身份认证。"

    db = SessionLocal()

    patient_query = (
        db.query(User)
        .join(Relation, Relation.patient_id == User.id)
        .filter(
            User.role == "patient",
            Relation.doctor_id == doctor_id,
            Relation.status == "bound",
        )
    )
    if "@" in clean_username:
        target_patient = patient_query.filter(User.account_email == clean_username.lower()).first()
    else:
        matches = patient_query.filter(User.username == clean_username).all()
        if len(matches) > 1:
            db.close()
            account_list = ", ".join([p.account_email for p in matches])
            return f"患者名称【{clean_username}】存在重名，请改用唯一邮箱账号查询：{account_list}"
        target_patient = matches[0] if matches else None
    if not target_patient:
        db.close()
        return f"未查找到患者【{clean_username}】，请核对患者姓名。"

    rel = db.query(Relation).filter_by(doctor_id=doctor_id, patient_id=target_patient.id, status="bound").first()
    if not rel:
        db.close()
        return f"系统拒绝访问：您与患者 {clean_username} 尚未建立绑定关系。"

    reports = (
        db.query(Report)
        .join(ReportShare, ReportShare.report_id == Report.id)
        .filter(
            Report.patient_id == target_patient.id,
            ReportShare.doctor_id == doctor_id,
        )
        .order_by(Report.created_at.desc())
        .limit(2)
        .all()
    )
    note = db.query(PatientNote).filter_by(doctor_id=doctor_id, patient_id=target_patient.id).first()
    db.close()

    info = f"📊 患者【{clean_username}】的基础资料：年龄 {target_patient.age}, 性别 {target_patient.gender}\n"
    if note:
        info += f"📝 您的督导笔记：{note.note_content}\n"
    if reports:
        info += f"📄 最近一次分享的AI量表报告：\n{reports[0].content[:500]}... (截断)\n"
    else:
        info += "📄 该患者暂未向您分享任何测评报告。\n"

    return info


@tool
def web_search(query: str) -> str:
    """当自有知识库不足以回答，需要查阅外部最新的医学文献、最新疗法或专业名词解释时调用。"""
    try:
        results = DDGS().text(query, max_results=3)
        if not results: return "联网搜索未找到相关结果。"
        return "🌐 联网检索结果：\n" + "\n".join([f"- {r['title']}: {r['body']}" for r in results])
    except Exception as e:
        return "联网搜索服务暂时不可用，请依赖自有知识库。"


# ==========================================
# 🤖 Agent 初始化配置
# ==========================================
@st.cache_resource
def get_copilot_app():
    llm = ChatOpenAI(
        model=os.getenv("COPILOT_MODEL", "qwen-plus"),
        openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key=os.getenv("DASHSCOPE_API_KEY"),
        temperature=0.4
    )
    tools = [search_knowledge_base, get_patient_data, web_search]
    memory = MemorySaver()
    return create_react_agent(llm, tools, checkpointer=memory)


app = get_copilot_app()

# ==========================================
# 🎨 医生工作台前端 UI
# ==========================================
st.set_page_config(page_title="Dr. Copilot - 医生智能大脑", page_icon="🩺", layout="wide")

query_params = st.query_params
doctor_id = query_params.get("doctor_id")
token = query_params.get("token", "")

if not doctor_id or not token:
    st.error("⚠️ 访问被拒绝：未检测到医生身份凭证，请从主控制台进入。")
    st.stop()

try:
    st.session_state.doctor_id = int(doctor_id)
except ValueError:
    st.error("⚠️ 访问被拒绝：身份参数无效。")
    st.stop()

if not verify_launch_token(token, st.session_state.doctor_id, "doctor_copilot"):
    st.error("⚠️ 访问凭证已失效，请返回主控制台重新进入。")
    st.stop()

db = SessionLocal()
doctor = db.query(User).filter_by(id=st.session_state.doctor_id, role="doctor").first()
db.close()
if not doctor:
    st.error("⚠️ 访问被拒绝：当前账号不是医生身份。")
    st.stop()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# 🌟 核心修复：将 doctor_id 直接写入 config，这样 LangGraph 启动后台线程时也能带上它！
config = {
    "configurable": {
        "thread_id": st.session_state.thread_id,
        "doctor_id": st.session_state.doctor_id
    }
}

st.sidebar.title("🎛️ 临床上下文面板")
st.sidebar.info("在这里设定的参数，会隐式增强 AI 的对话背景。")

db = SessionLocal()
bound_patients = db.query(User).join(Relation, Relation.patient_id == User.id).filter(
    Relation.doctor_id == st.session_state.doctor_id, Relation.status == 'bound'
).all()
db.close()

patient_names = ["无 (全局探索)"] + [f"{p.username} <{p.account_email}>" for p in bound_patients]
selected_patient = st.sidebar.selectbox("🎯 设定当前聚焦讨论的患者", patient_names)

st.sidebar.divider()
st.sidebar.markdown("""
**内置能力引擎：**
- 🧠 RAG 私有知识检索
- 📂 EHR 患者病历穿透
- 🌐 Web 实时文献搜索
""")

st.title("🩺 Dr. Copilot 临床决策辅助引擎")
st.caption("您可以提问：‘帮我检索库里关于失眠的治疗方案’，或者设定患者后询问‘结合他的最新报告，我该如何调整话术？’")

current_state = app.get_state(config)
if "messages" in current_state.values:
    for msg in current_state.values["messages"]:
        if isinstance(msg, HumanMessage):
            with st.chat_message("user"):
                st.markdown(msg.content)
        elif isinstance(msg, AIMessage) and msg.content:
            with st.chat_message("assistant"):
                st.markdown(msg.content)

if prompt := st.chat_input("输入您的临床指令或医学问题..."):
    with st.chat_message("user"):
        st.markdown(prompt)

    system_context = ""
    if selected_patient != "无 (全局探索)":
        patient_account = selected_patient.split("<", 1)[1].rstrip(">")
        system_context = f"【系统上下文：医生当前正在重点思考关于患者账号 {patient_account} 的诊疗方案。你可以主动调用 get_patient_data 工具获取他的详细资料。】\n\n"

    final_prompt = system_context + prompt

    with st.chat_message("assistant"):
        with st.spinner("Dr. Copilot 正在深度思考并调度底层工具..."):
            response_container = st.empty()
            final_answer = ""

            for event in app.stream({"messages": [HumanMessage(content=final_prompt)]}, config, stream_mode="values"):
                last_message = event["messages"][-1]

                if hasattr(last_message, "tool_calls") and last_message.tool_calls:
                    for tool_call in last_message.tool_calls:
                        st.toast(f"⚡ 引擎正在调用底层工具: {tool_call['name']}", icon="🤖")

                elif isinstance(last_message, AIMessage) and last_message.content:
                    final_answer = last_message.content
                    response_container.markdown(final_answer)

    st.rerun()

# src/agent.py
import streamlit as st
import uuid
import os
import json
from dotenv import load_dotenv
from typing import Annotated, List, TypedDict
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.runnables import RunnableConfig
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from questionnaires import (
    QUESTIONNAIRES,
    format_tool_result,
    get_question_options,
    option_labels,
    option_value,
    score_questionnaire,
)
from database import AssessmentResult, SessionLocal, Report, User
from security import verify_launch_token
# 加载 .env 文件中的环境变量
load_dotenv()
MAIN_APP_URL = os.getenv("MAIN_APP_URL", "http://127.0.0.1:8000").rstrip("/")

# --- 界面工具提示映射 ---
TOOL_PROMPTS = {

    # =========================
    # 人格与人格结构
    # =========================

    "big_five_tool":
        "💡 AI 触发了 Big Five（五大人格）测评。请描述您的性格特点、行为习惯或人际模式。",

    "neo_pi_r_tool":
        "💡 AI 触发了 NEO-PI-R 专业人格测评。请详细描述您的长期人格特征、情绪模式与行为风格。",

    "hexaco_tool":
        "💡 AI 触发了 HEXACO 人格模型测评。请描述您的诚实性、社交方式、责任感与情绪稳定性。",

    "mbti_tool":
        "💡 AI 触发了 MBTI 性格测试。请输入您的 MBTI 类型（如 INTJ）或性格描述。",

    "mmpi_tool":
        "💡 AI 触发了 MMPI 临床人格测评。请描述近期心理状态、情绪变化及行为表现。",


    # =========================
    # 抑郁相关
    # =========================

    "phq9_tool":
        "💡 AI 触发了 PHQ-9 抑郁筛查量表。请描述最近两周的情绪、睡眠、兴趣与精力状态。",

    "bdi_tool":
        "💡 AI 触发了 BDI 抑郁量表。请描述近期的情绪低落、自我评价与生活动力情况。",

    "hamd_tool":
        "💡 AI 触发了 HAM-D 抑郁评定量表。请描述近期抑郁症状的严重程度与持续时间。",

    "sds_tool":
        "💡 AI 触发了 SDS 抑郁自评量表。请输入您的 SDS 得分（例如：55分）。",


    # =========================
    # 焦虑相关
    # =========================

    "gad7_tool":
        "💡 AI 触发了 GAD-7 焦虑筛查量表。请描述近期是否频繁感到担忧、紧张或无法放松。",

    "hama_tool":
        "💡 AI 触发了 HAMA 焦虑量表。请描述近期焦虑、躯体紧张或惊恐体验。",

    "stai_tool":
        "💡 AI 触发了 STAI 状态-特质焦虑量表。请描述当前焦虑感与长期焦虑倾向。",

    "sas_tool":
        "💡 AI 触发了 SAS 焦虑自评量表。请输入您的 SAS 得分（例如：40分）。",


    # =========================
    # 压力 / 情绪状态
    # =========================

    "dass21_tool":
        "💡 AI 触发了 DASS-21 情绪压力量表。请描述近期压力、焦虑和情绪状态。",

    "pss_tool":
        "💡 AI 触发了 PSS 压力量表。请描述近期生活压力与心理负担情况。",

    "panas_tool":
        "💡 AI 触发了 PANAS 情绪量表。请描述近期积极情绪与消极情绪体验。",


    # =========================
    # PTSD / 创伤
    # =========================

    "pcl5_tool":
        "💡 AI 触发了 PTSD 创伤后应激量表。请描述是否经历创伤事件及近期相关反应。",

    "caps5_tool":
        "💡 AI 触发了 CAPS-5 PTSD 临床评估。请描述创伤经历后的情绪、回避或警觉状态。",


    # =========================
    # ADHD / 注意力
    # =========================

    "conners_tool":
        "💡 AI 触发了 Conners ADHD 注意力评估。请描述注意力、冲动性与学习工作表现。",

    "adhd_self_report_tool":
        "请录入外部 ASRS v1.1 六题版报告的阳性项目数。",


    # =========================
    # 自闭症谱系
    # =========================

    "ados2_tool":
        "💡 AI 触发了 ADOS-2 自闭症评估。请描述社交互动、兴趣模式与沟通特点。",

    "adir_tool":
        "💡 AI 触发了 ADI-R 自闭症访谈评估。请描述成长中的社交与行为发展情况。",


    # =========================
    # 认知与智力
    # =========================

    "wais_tool":
        "💡 AI 触发了 WAIS 成人认知能力评估。请描述学习能力、记忆力与逻辑思维情况。",

    "wisc_tool":
        "💡 AI 触发了 WISC 儿童智力评估。请描述儿童学习、表达与认知表现。",

    "moca_tool":
        "💡 AI 触发了 MoCA 认知筛查量表。请描述记忆、注意力与认知变化。",

    "mmse_tool":
        "💡 AI 触发了 MMSE 精神状态评估。请描述近期认知与记忆状态。",

    "wms_tool":
        "💡 AI 触发了 WMS 记忆功能评估。请描述短期记忆与长期记忆表现。",


    # =========================
    # 情绪风险 / 危机干预
    # =========================

    "suicide_risk_tool":
        "💡 AI 触发了自杀风险评估。请描述近期是否存在绝望、自伤或轻生想法。",

    "self_harm_tool":
        "💡 AI 触发了自伤行为评估。请描述近期是否存在伤害自己的行为或冲动。",


    # =========================
    # 睡眠相关
    # =========================

    "isi_tool":
        "请录入外部失眠严重度指数（ISI）报告的总分。",

    "psqi_tool":
        "💡 AI 触发了匹兹堡睡眠质量指数（PSQI）。请描述近期睡眠时长与休息质量。",


    # =========================
    # 职业与发展
    # =========================

    "riasec_tool":
        "💡 AI 触发了 Holland RIASEC 职业兴趣测评。请描述您的兴趣方向与职业偏好。",

    "strong_interest_tool":
        "💡 AI 触发了 Strong 职业兴趣量表。请描述您喜欢的职业、活动与能力倾向。",
}


# 🌟 绝对严谨的进度统计算法（不再依赖相对位置，直接全局对比 ID）
def get_unresolved_tool_calls(messages):
    # 找出历史中所有已经交卷的 ID
    resolved_ids = {m.tool_call_id for m in messages if isinstance(m, ToolMessage)}

    # 倒序查找最近一次 AI 的派单记录
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.tool_calls:
            # 过滤出还没交卷的工具
            pending = [tc for tc in msg.tool_calls if tc["id"] not in resolved_ids]
            return pending, msg.tool_calls

    return [], []


def get_latest_human_message(messages) -> str:
    for msg in reversed(messages or []):
        if isinstance(msg, HumanMessage) and getattr(msg, "content", "").strip():
            return msg.content.strip()
    return ""


def summarize_tool_calls(tool_calls) -> str:
    if not tool_calls:
        return ""
    titles = []
    for tool_call in tool_calls:
        tool_name = tool_call.get("name", "")
        q_data = QUESTIONNAIRES.get(tool_name, {})
        titles.append(q_data.get("title", tool_name))
    if len(titles) == 1:
        return f"我先为你匹配了 {titles[0]}。"
    return f"我先为你匹配了 {len(titles)} 项量表：{'、'.join(titles)}。"


def save_assessment_result(patient_id, session_id, tool_name, q_data, result, answers=None):
    try:
        score = result.get("score")
        if isinstance(score, str):
            numeric_score = None
        elif score is None:
            numeric_score = None
        else:
            numeric_score = float(score)
        db = SessionLocal()
        result_payload = dict(result)
        result_payload["answers"] = answers
        result_payload["source"] = q_data.get("source", "")
        result_payload["questionnaire_type"] = q_data.get("type", "")
        db.add(AssessmentResult(
            patient_id=patient_id,
            session_id=session_id,
            tool_name=tool_name,
            title=q_data.get("title", tool_name),
            score=numeric_score,
            severity=result.get("severity", ""),
            result_json=json.dumps(result_payload, ensure_ascii=False),
        ))
        db.commit()
        db.close()
    except Exception as e:
        print(f"量表结果写入错误: {e}")

# --- 1. 配置与模型初始化 ---
# 设置阿里云 DashScope API
@st.cache_resource
def get_agent_app():
    llm = ChatOpenAI(
        model=os.getenv("ASSESSMENT_MODEL", "qwen-plus"),
        openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key=os.getenv("DASHSCOPE_API_KEY"),
        temperature=0.7
    )

    # =========================
    # 人格
    # =========================

    @tool
    def big_five_tool(query: str):
        """当用户希望分析人格特征、行为模式、人际风格时调用。"""
        pass

    @tool
    def neo_pi_r_tool(query: str):
        """当需要进行专业人格结构分析时调用。"""
        pass

    @tool
    def hexaco_tool(query: str):
        """当需要分析诚实性、责任感与人格维度时调用。"""
        pass

    @tool
    def mbti_tool(query: str):
        """当用户讨论性格类型、职业适配、人际风格时调用。"""
        pass

    @tool
    def mmpi_tool(query: str):
        """当用户表现出复杂心理问题、人格异常或临床症状时调用。"""
        pass

    # =========================
    # 抑郁
    # =========================

    @tool
    def phq9_tool(query: str):
        """当用户表现出持续低落、兴趣下降、无价值感时调用。"""
        pass

    @tool
    def bdi_tool(query: str):
        """当用户出现明显抑郁认知与情绪时调用。"""
        pass

    @tool
    def hamd_tool(query: str):
        """当需要评估抑郁严重程度时调用。"""
        pass

    @tool
    def sds_tool(query: str):
        """当用户表现出抑郁倾向、自我否定、情绪低落时调用。"""
        pass

    # =========================
    # 焦虑
    # =========================

    @tool
    def gad7_tool(query: str):
        """当用户频繁担忧、紧张、难以放松时调用。"""
        pass

    @tool
    def hama_tool(query: str):
        """当用户存在明显焦虑与躯体化症状时调用。"""
        pass

    @tool
    def stai_tool(query: str):
        """当需要区分长期焦虑与短期焦虑时调用。"""
        pass

    @tool
    def sas_tool(query: str):
        """当用户表现出焦虑、恐慌、紧张情绪时调用。"""
        pass

    # =========================
    # 压力 / 情绪
    # =========================

    @tool
    def dass21_tool(query: str):
        """当用户同时表现出压力、焦虑与抑郁情绪时调用。"""
        pass

    @tool
    def pss_tool(query: str):
        """当用户表达压力过大、心理负担沉重时调用。"""
        pass

    @tool
    def panas_tool(query: str):
        """当需要分析积极与消极情绪状态时调用。"""
        pass

    # =========================
    # PTSD
    # =========================

    @tool
    def pcl5_tool(query: str):
        """当用户提及创伤经历、闪回、回避或警觉性升高时调用。"""
        pass

    @tool
    def caps5_tool(query: str):
        """当需要进行专业 PTSD 临床评估时调用。"""
        pass

    # =========================
    # ADHD
    # =========================

    @tool
    def conners_tool(query: str):
        """当用户存在注意力不集中、多动或冲动问题时调用。"""
        pass

    @tool
    def adhd_self_report_tool(query: str):
        """当用户要录入已完成的 ASRS v1.1 六题版报告时调用。"""
        pass

    # =========================
    # 自闭症谱系
    # =========================

    @tool
    def ados2_tool(query: str):
        """当用户表现出社交障碍、重复行为或特殊兴趣模式时调用。"""
        pass

    @tool
    def adir_tool(query: str):
        """当需要分析儿童成长中的社交与行为发展时调用。"""
        pass

    # =========================
    # 认知 / 智力
    # =========================

    @tool
    def wais_tool(query: str):
        """当需要评估成人认知能力、工作记忆与逻辑推理时调用。"""
        pass

    @tool
    def wisc_tool(query: str):
        """当需要评估儿童智力与学习能力时调用。"""
        pass

    @tool
    def moca_tool(query: str):
        """当用户出现记忆下降或认知退化时调用。"""
        pass

    @tool
    def mmse_tool(query: str):
        """当需要进行基础精神状态评估时调用。"""
        pass

    @tool
    def wms_tool(query: str):
        """当用户表现出记忆问题时调用。"""
        pass

    # =========================
    # 危机干预
    # =========================

    @tool
    def suicide_risk_tool(query: str):
        """当用户出现自杀、自伤、绝望等高危表达时调用。"""
        pass

    @tool
    def self_harm_tool(query: str):
        """当用户存在伤害自己行为或冲动时调用。"""
        pass

    # =========================
    # 睡眠
    # =========================

    @tool
    def isi_tool(query: str):
        """当用户要录入已完成的 ISI 报告时调用。"""
        pass

    @tool
    def psqi_tool(query: str):
        """当需要全面分析睡眠质量时调用。"""
        pass

    # =========================
    # 职业发展
    # =========================

    @tool
    def riasec_tool(query: str):
        """当用户对职业方向、兴趣与职业匹配存在困惑时调用。"""
        pass

    @tool
    def strong_interest_tool(query: str):
        """当需要分析职业兴趣与长期发展倾向时调用。"""
        pass

    tools = [
        big_five_tool,
        neo_pi_r_tool,
        hexaco_tool,
        mbti_tool,
        mmpi_tool,

        phq9_tool,
        bdi_tool,
        hamd_tool,
        sds_tool,

        gad7_tool,
        hama_tool,
        stai_tool,
        sas_tool,

        dass21_tool,
        pss_tool,
        panas_tool,

        pcl5_tool,
        caps5_tool,

        conners_tool,
        adhd_self_report_tool,

        ados2_tool,
        adir_tool,

        wais_tool,
        wisc_tool,
        moca_tool,
        mmse_tool,
        wms_tool,

        suicide_risk_tool,
        self_harm_tool,

        isi_tool,
        psqi_tool,

        riasec_tool,
        strong_interest_tool
    ]
    llm_with_tools = llm.bind_tools(tools)

    class AssessmentState(TypedDict):
        messages: Annotated[list, add_messages]
        final_report: str

    def analyzer_node(state: AssessmentState):
        system_msg = (
            "你是一个严谨高效的心理量表分发中枢。根据用户的困惑，决定需要让用户做哪些量表测试。"
            "【最高指令】：一次性（并行）调用所有需要的量表工具（最少1个，最多3个），绝对不允许分多次调用。"
            "【分流原则】：优先选择可在线自动施测的筛查工具，例如 PHQ-9、GAD-7、PCL-5、人格初筛、职业兴趣初筛。"
            "若用户表达自杀、自伤、绝望、伤害自己的计划或准备行为，必须优先调用 suicide_risk_tool 或 self_harm_tool。"
            "ASRS、ISI、MMPI、BDI、WAIS/WISC、MoCA、PSQI、Conners、ADOS/ADI-R、Strong 等外部结果录入工具，只在用户已提供相关报告/得分或明确需要录入结果时调用。"
            "除调用工具外，不要回复任何解释文本。"
        )
        msgs = [{"role": "system", "content": system_msg}] + state["messages"]
        response = llm_with_tools.invoke(msgs)

        if hasattr(response, "tool_calls") and response.tool_calls:
            response = AIMessage(
                content=summarize_tool_calls(response.tool_calls[:3]) or "我先帮你匹配了合适的量表。",
                tool_calls=response.tool_calls[:3],
                id=response.id
            )
        return {"messages": [response]}

    def ask_human_node(state: AssessmentState):
        return {}

    def process_node(state: AssessmentState):
        return {}

    # 🌟 核心升级：生成报告的同时写入 SQLite 数据库
    # 注意这里加入了 config 参数，用来提取我们从 URL 传进来的 patient_id
    def report_node(state: AssessmentState, config: RunnableConfig):
        system_prompt = (
            "你是一位资深的心理督导师。用户已经按要求完成了所有量表。"
            "【强制指令】：请根据对话记录和量表数据，立刻输出一份详尽的心理评估报告。绝不能返回空内容！"
            "报告必须使用 Markdown，并包含：1. 评估目的与资料来源；2. 所用量表及分数表格；"
            "3. 主要临床假设与需要鉴别的问题；4. 风险评估，尤其自杀/自伤项目；"
            "5. 分层建议：自助、心理咨询、精神科/危机转介；6. 随访与复测建议；"
            "7. 免责声明：量表结果仅用于筛查和辅助判断，不能替代面诊诊断。"
            "如果存在任何自杀、自伤或急性安全风险提示，必须把安全处置建议放在报告最前面。"
        )
        tail_command = HumanMessage(
            content="【系统底线指令】：量表数据已全部收集完毕！请立刻基于以上所有记录输出最终的综合评估报告。不要再追问，不要要求新测试，必须输出长文本报告！"
        )
        msgs_to_llm = [{"role": "system", "content": system_prompt}] + state["messages"] + [tail_command]
        response = llm.invoke(msgs_to_llm)

        content = response.content
        if not content or not content.strip():
            content = "⚠️ AI 已成功接收到量表数据，但大模型生成报告时发生了通信波动。请重新测试。"
        else:
            # 💡 将报告入库
            thread_id = config["configurable"].get("thread_id", "")
            if thread_id.startswith("patient_"):
                try:
                    thread_parts = thread_id.split("_", 2)
                    patient_id = int(thread_parts[1])  # 提取真实的 ID
                    session_id = thread_parts[2] if len(thread_parts) > 2 else ""
                    db = SessionLocal()
                    new_report = Report(patient_id=patient_id, session_id=session_id, content=content, is_shared=False)
                    db.add(new_report)
                    db.commit()
                    db.close()
                except Exception as e:
                    print(f"数据库写入错误: {e}")

        return {"final_report": content, "messages": [AIMessage(content=content)]}

    def route_after_analyzer(state: AssessmentState):
        pending, _ = get_unresolved_tool_calls(state["messages"])
        return "ask_human" if pending else "process"

    def route_after_human(state: AssessmentState):
        pending, _ = get_unresolved_tool_calls(state["messages"])
        return "ask_human" if pending else "process"

    workflow = StateGraph(AssessmentState)
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("ask_human", ask_human_node)
    workflow.add_node("process", process_node)
    workflow.add_node("generator", report_node)

    workflow.add_edge(START, "analyzer")
    workflow.add_conditional_edges("analyzer", route_after_analyzer)
    workflow.add_conditional_edges("ask_human", route_after_human)
    workflow.add_edge("process", "generator")
    workflow.add_edge("generator", END)

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory, interrupt_before=["ask_human"])


# ==========================================
# 🌟 Streamlit 页面与前端路由初始化
# ==========================================
st.set_page_config(page_title="AI 心理评估中枢", page_icon="🧠", layout="centered")

# 🌟 拦截器：强制要求必须从主站带 URL 参数跳转过来
query_params = st.query_params
user_id = query_params.get("user_id")
token = query_params.get("token", "")

if not user_id or not token:
    st.error("⚠️ 访问被拒绝：未检测到有效登录身份！请从主控制台发起测评。")
    st.stop()  # 停止渲染页面

try:
    patient_id = int(user_id)
except ValueError:
    st.error("⚠️ 访问被拒绝：身份参数无效。")
    st.stop()

if not verify_launch_token(token, patient_id, "patient_assessment"):
    st.error("⚠️ 访问凭证已失效，请返回主控制台重新进入测评。")
    st.stop()

db = SessionLocal()
patient = db.query(User).filter_by(id=patient_id, role="patient").first()
db.close()
if not patient:
    st.error("⚠️ 访问被拒绝：当前账号不是患者身份。")
    st.stop()

# 将 URL 中的 user_id 转化为 agent 的记忆 ID
session_id = token.split(".")[1] if token.count(".") == 2 else token.split(".")[0]
config = {"configurable": {"thread_id": f"patient_{patient_id}_{session_id}"}}
app = get_agent_app()
current_state = app.get_state(config)

# ==========================================
# 模式 A：沉浸式问卷模式
# ==========================================
if current_state.next and "ask_human" in current_state.next:
    pending, all_tools = get_unresolved_tool_calls(current_state.values["messages"])

    if pending:
        current_tool = pending[0]
        tool_name = current_tool["name"]
        total_tools = len(all_tools)
        current_idx = total_tools - len(pending) + 1

        st.title("🧩 患者 AI Agent")
        st.caption("AI 已先完成量表推荐，当前正在收集第几项量表的结果。")
        last_ai_summary = ""
        for msg in reversed(current_state.values.get("messages", [])):
            if isinstance(msg, AIMessage) and getattr(msg, "content", "").strip():
                last_ai_summary = msg.content.strip()
                break
        if last_ai_summary:
            st.info(last_ai_summary)
        st.progress(current_idx / total_tools, text=f"当前进度：第 {current_idx} / {total_tools} 项测评")
        st.write("---")

        if tool_name in QUESTIONNAIRES:
            q_data = QUESTIONNAIRES[tool_name]
            with st.form(f"form_{tool_name}"):
                st.subheader(f"{q_data['title']}")
                st.caption(q_data['description'])
                if q_data.get("source"):
                    st.caption(f"来源/授权：{q_data['source']}")

                user_answers = [] if q_data.get("type") not in {"manual_score", "manual_domains"} else {}

                if q_data.get("type") in {"manual_score", "manual_domains"}:
                    st.info("该工具涉及授权量表或专业施测材料。系统不展示受保护题目，只接收已合规获得的结果。")
                    if q_data.get("official_url"):
                        st.markdown(
                            f"**官方/授权入口：** [{q_data.get('official_label', '打开官方页面')}]({q_data['official_url']})"
                        )
                        if q_data.get("official_note"):
                            st.caption(q_data["official_note"])
                        st.caption("请在官方或授权渠道完成施测/购买/专业评估后，回到这里录入结果。")
                    for field in q_data.get("fields", []):
                        if field["type"] == "number":
                            external_integer = q_data["scoring"]["method"] == "external_integer"
                            number_type = int if external_integer else float
                            value = st.number_input(
                                field["label"],
                                min_value=number_type(field.get("min", 0)),
                                max_value=number_type(field.get("max", 100)),
                                step=number_type(field.get("step", 1)),
                                value=None if external_integer else "min",
                                key=f"{tool_name}_{field['id']}",
                                help=field.get("help") or None,
                            )
                            user_answers[field["id"]] = value
                        elif field["type"] == "textarea":
                            value = st.text_area(
                                field["label"],
                                key=f"{tool_name}_{field['id']}",
                                help=field.get("help") or None,
                            )
                            user_answers[field["id"]] = value
                else:
                    for i, item in enumerate(q_data["questions"]):
                        st.markdown(f"**{i + 1}. {item['text']}**")
                        options = get_question_options(q_data, item)
                        labels = option_labels(options)
                        ans_label = st.radio(
                            "请选择",
                            labels,
                            key=f"{tool_name}_{item['id']}",
                            label_visibility="collapsed"
                        )
                        user_answers.append({
                            "id": item["id"],
                            "text": item["text"],
                            "label": ans_label,
                            "value": option_value(options, ans_label),
                        })
                        st.write("---")

                submit_btn = st.form_submit_button("✅ 提交并进入下一项")

                if submit_btn:
                    with st.spinner("系统正在进行底层计分..."):
                        try:
                            result = score_questionnaire(tool_name, user_answers)
                        except ValueError as exc:
                            st.error(str(exc))
                            st.stop()
                        save_assessment_result(patient_id, session_id, tool_name, q_data, result, user_answers)
                        computed_result = format_tool_result(tool_name, user_answers, result)
                        tool_msg = ToolMessage(
                            content=computed_result,
                            name=tool_name,
                            tool_call_id=current_tool["id"],
                            id=str(uuid.uuid4())
                        )
                        app.update_state(config, {"messages": [tool_msg]}, as_node="ask_human")
                        for _ in app.stream(None, config, stream_mode="values"):
                            pass
                    st.rerun()
        else:
            with st.form("fallback_form"):
                st.subheader(f"{TOOL_PROMPTS.get(tool_name, tool_name)}")
                user_score = st.text_input("请输入测试结果：")
                submit_btn = st.form_submit_button("✅ 提交并进入下一项")

                if submit_btn and user_score:
                    with st.spinner("数据处理中，正在生成报告..."):
                        tool_msg = ToolMessage(
                            content=user_score,
                            name=tool_name,
                            tool_call_id=current_tool["id"],
                            id=str(uuid.uuid4())
                        )
                        app.update_state(config, {"messages": [tool_msg]}, as_node="ask_human")
                        for _ in app.stream(None, config, stream_mode="values"):
                            pass
                    st.rerun()

# ==========================================
# 模式 B：标准聊天与报告模式
# ==========================================
else:
    st.title("🧠 患者 AI Agent")
    st.caption("先对话推荐量表，再完成测评并生成报告。")

    if "messages" in current_state.values:
        messages = current_state.values["messages"]
        for i, msg in enumerate(messages):
            if isinstance(msg, HumanMessage):
                with st.chat_message("user"):
                    st.markdown(msg.content)
            elif isinstance(msg, AIMessage):
                if msg.content.strip():
                    is_final_report = (i == len(messages) - 1) and not current_state.next
                    if is_final_report:
                        st.success("🎉 所有量表评估完成！报告已自动保存至您的控制台。")

                    with st.chat_message("assistant"):
                        st.markdown(msg.content)
            elif isinstance(msg, ToolMessage):
                with st.chat_message("assistant", avatar="✅"):
                    st.success(f"完成 [{msg.name}] 数据录入。")

    if "final_report" in current_state.values and current_state.values["final_report"]:
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📄 下载评估报告 (Markdown)",
                data=current_state.values["final_report"],
                file_name="心理评估报告.md",
                mime="text/markdown",
                use_container_width=True
            )
        with col2:
            # 出完报告后，提供按钮直接跳回主站控制台！
            st.markdown(
                f'<a href="{MAIN_APP_URL}/dashboard" target="_self" style="text-decoration:none;">'
                '<button style="width:100%; border: 1px solid #ddd; padding: 0.5rem; border-radius: 5px; cursor: pointer;">'
                '🔙 返回我的控制台'
                '</button></a>',
                unsafe_allow_html=True
            )
    else:
        prompt = st.chat_input("输入您的困扰（如：我最近对职业很困惑，或：我最近有点失眠）...")
        if prompt:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.spinner("AI 正在深度解析您的需求并匹配专业量表..."):
                for _ in app.stream({"messages": [HumanMessage(content=prompt)]}, config, stream_mode="values"):
                    pass
            st.rerun()

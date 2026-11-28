# src/main.py

from fastapi import FastAPI, Depends, Request, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
import uvicorn
import secrets
import os
import time
import uuid
from src.database import AuditLog, AssessmentResult, SessionLocal, User, Report, ReportShare, Relation, PatientNote, KnowledgeItem, AcademyFollow, AcademyComment, Case, CaseGoal, CaseSession, CaseAssessment, CaseAssessmentRequest, CasePhaseLog, CaseKnowledge, init_db
from sqlalchemy import and_, exists, or_, func
from fastapi import UploadFile, File
import io
import json
import pdfplumber
import docx
from datetime import datetime
from pathlib import Path
from src.security import (
    SESSION_SECRET_KEY,
    hash_password,
    is_valid_account_email,
    normalize_account_email,
    password_needs_upgrade,
    verify_password,
)
from src.questionnaires import QUESTIONNAIRES, format_tool_result, score_questionnaire

app = FastAPI()
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    https_only=os.getenv("SESSION_COOKIE_SECURE", "false").lower() in {"1", "true", "yes"},
    same_site="lax",
)
templates = Jinja2Templates(directory="src/templates")
app.mount("/static", StaticFiles(directory="src/static"), name="static")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_DIST_DIR = PROJECT_ROOT / "frontend" / "dist"
FRONTEND_INDEX = FRONTEND_DIST_DIR / "index.html"
FRONTEND_ASSETS_DIR = FRONTEND_DIST_DIR / "assets"
SERVE_BUILT_FRONTEND = os.getenv("SERVE_BUILT_FRONTEND", "true").lower() in {"1", "true", "yes"}
if FRONTEND_ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS_DIR)), name="frontend_assets")

MAX_KNOWLEDGE_UPLOAD_BYTES = int(os.getenv("MAX_KNOWLEDGE_UPLOAD_BYTES", str(8 * 1024 * 1024)))
APP_ENV = os.getenv("APP_ENV", "development").lower()
LOGIN_ATTEMPTS: dict[str, list[float]] = {}
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))
LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "8"))




def get_db():

    db = SessionLocal()

    try:

        yield db

    finally:

        db.close()





def redirect_to_dashboard() -> RedirectResponse:
    return RedirectResponse(url="/dashboard", status_code=303)


def redirect_to_login() -> RedirectResponse:
    return RedirectResponse(url="/", status_code=303)


def current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    return db.query(User).filter(User.id == user_id).first() if user_id else None


def require_user(request: Request, db: Session) -> User:
    user = current_user(request, db)
    if not user:
        raise HTTPException(status_code=401, detail="请先登录")
    return user


def require_role(request: Request, db: Session, role: str) -> User:
    user = require_user(request, db)
    if user.role != role:
        raise HTTPException(status_code=403, detail="无权访问")
    return user


def ensure_csrf_token(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def validate_csrf(request: Request, csrf_token: str) -> bool:
    session_token = request.session.get("csrf_token")
    return bool(session_token and secrets.compare_digest(session_token, csrf_token))


def bad_request_login(request: Request, message: str) -> HTMLResponse:
    return render_app(
        request,
        "login",
        {"error": message, "csrf_token": ensure_csrf_token(request)},
        "登录 - 智能心理平台",
    )


def write_audit_log(
    db: Session,
    request: Request,
    user_id: int | None,
    action: str,
    target_type: str = "",
    target_id: int | None = None,
    detail: str = "",
) -> None:
    ip_address = request.client.host if request.client else ""
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
            ip_address=ip_address,
        )
    )


def display_name(user: User | None) -> str:
    if not user:
        return ""
    return user.nickname or user.username or user.account_email


def public_doctor_name(doctor: User | None) -> str:
    return (doctor.nickname or doctor.username or "咨询师") if doctor else "咨询师"


def format_dt(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else ""


def request_wants_json(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return request.url.path.startswith("/api/") or (
        "application/json" in accept and "text/html" not in accept
    )


def action_response(request: Request, redirect_url: str = "/dashboard", payload: dict | None = None):
    if request_wants_json(request):
        data = payload or {"ok": True}
        if data.get("ok") is False and data.get("error"):
            return JSONResponse(data, status_code=400)
        return data
    return RedirectResponse(url=redirect_url, status_code=303)


def login_attempt_key(request: Request, account_email: str) -> str:
    ip_address = request.client.host if request.client else ""
    return f"{ip_address}:{normalize_account_email(account_email)}"


def login_is_limited(key: str) -> bool:
    now = time.time()
    attempts = [item for item in LOGIN_ATTEMPTS.get(key, []) if now - item < LOGIN_WINDOW_SECONDS]
    LOGIN_ATTEMPTS[key] = attempts
    return len(attempts) >= LOGIN_MAX_ATTEMPTS


def record_login_failure(key: str) -> None:
    LOGIN_ATTEMPTS.setdefault(key, []).append(time.time())


def clear_login_failures(key: str) -> None:
    LOGIN_ATTEMPTS.pop(key, None)


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "account_email": user.account_email,
        "username": user.username,
        "display_name": display_name(user),
        "role": user.role,
        "role_request": user.role_request,
        "nickname": user.nickname or "",
        "age": user.age or 0,
        "gender": user.gender or "",
        "phone": user.phone or "",
        "email": user.email or "",
        "identity_info": user.identity_info or "",
        "doctor_degree": user.doctor_degree or "",
        "doctor_workplace": user.doctor_workplace or "",
        "doctor_title": user.doctor_title or "",
        "doctor_specialty": user.doctor_specialty or "",
        "doctor_bio": user.doctor_bio or "",
    }


def report_payload(report: Report) -> dict:
    return {
        "id": report.id,
        "content": report.content or "",
        "is_shared": bool(report.is_shared),
        "created_at": format_dt(report.created_at),
        "created_at_full": report.created_at.strftime("%Y-%m-%d %H:%M:%S") if report.created_at else "",
        "excerpt": (report.content or "")[:800],
    }


def assessment_result_payload(result: AssessmentResult) -> dict:
    try:
        details = json.loads(result.result_json or "{}")
    except json.JSONDecodeError:
        details = {}
    return {
        "id": result.id,
        "session_id": result.session_id,
        "tool_name": result.tool_name,
        "title": result.title,
        "score": result.score,
        "severity": result.severity,
        "details": details,
        "created_at": format_dt(result.created_at),
    }


def knowledge_item_payload(item: KnowledgeItem, include_content: bool = True, *, include_personal_note: bool = True) -> dict:
    payload = {
        "id": item.id,
        "doctor_id": item.doctor_id,
        "title": item.title,
        "category": item.category or "未分类",
        "tags": item.tags or "",
        "author": item.author or "",
        "is_public": bool(item.is_public),
        "source_item_id": item.source_item_id,
        "source_doctor_id": item.source_doctor_id,
        "is_collected": bool(item.source_item_id),
        "moderation_status": item.moderation_status or "not_reviewed",
        "moderation_reason": item.moderation_reason or "",
        "view_count": item.view_count or 0,
        "created_at": format_dt(item.created_at),
        "updated_at": format_dt(item.updated_at),
        "published_at": format_dt(item.published_at),
    }
    if include_personal_note:
        payload["personal_note"] = item.personal_note or ""
    if include_content:
        payload["content"] = item.content or ""
    else:
        content = item.content or ""
        payload["excerpt"] = content[:220] + ("..." if len(content) > 220 else "")
    return payload


def academy_comment_payload(comment: AcademyComment) -> dict:
    return {
        "id": comment.id,
        "item_id": comment.item_id,
        "doctor_id": comment.doctor_id,
        "author_name": comment.author_name or "",
        "content": comment.content or "",
        "moderation_status": comment.moderation_status or "pending",
        "moderation_reason": comment.moderation_reason or "",
        "is_visible": bool(comment.is_visible),
        "created_at": format_dt(comment.created_at),
    }


def report_payload_for_user(db: Session, report: Report, user: User) -> dict:
    payload = report_payload(report)
    if user.role == "patient" and report.patient_id == user.id:
        payload["shared_doctor_ids"] = [
            row[0]
            for row in db.query(ReportShare.doctor_id)
            .filter(ReportShare.report_id == report.id)
            .all()
        ]
    return payload


ASSESSMENT_FEATURED_TOOLS = [
    "phq9_tool",
    "gad7_tool",
    "isi_tool",
    "suicide_risk_tool",
    "self_harm_tool",
    "pcl5_tool",
    "adhd_self_report_tool",
    "big_five_tool",
    "riasec_tool",
]


ASSESSMENT_RECOMMENDATION_RULES = [
    (
        "suicide_risk_tool",
        ["自杀", "轻生", "不想活", "死了", "结束生命", "suicide"],
        "出现轻生或自杀相关表达，优先完成安全风险筛查。",
    ),
    (
        "self_harm_tool",
        ["自伤", "伤害自己", "割", "撞墙", "失控", "self harm"],
        "出现自伤或冲动风险线索，建议先做自伤行为与冲动风险评估。",
    ),
    (
        "phq9_tool",
        ["抑郁", "低落", "没兴趣", "绝望", "无价值", "动力", "depress"],
        "描述中包含低落、兴趣下降或无价值感，可用 PHQ-9 做抑郁症状筛查。",
    ),
    (
        "gad7_tool",
        ["焦虑", "担心", "紧张", "恐慌", "害怕", "坐立不安", "anxiety"],
        "描述中包含担忧、紧张或恐慌线索，可用 GAD-7 做焦虑症状筛查。",
    ),
    (
        "isi_tool",
        ["失眠", "睡不着", "早醒", "睡眠", "多梦", "insomnia", "sleep"],
        "如已有外部 ISI 报告，可录入总分以记录睡眠状况。",
    ),
    (
        "pcl5_tool",
        ["创伤", "噩梦", "闪回", "ptsd", "惊吓", "回避"],
        "描述中包含创伤、闪回、噩梦或回避线索，可用 PCL-5 做 PTSD 症状筛查。",
    ),
    (
        "adhd_self_report_tool",
        ["注意力", "拖延", "分心", "执行", "冲动", "adhd"],
        "如已有外部 ASRS v1.1 六题版报告，可录入阳性项目数。",
    ),
    (
        "riasec_tool",
        ["职业", "工作", "专业", "发展", "兴趣", "career"],
        "描述中包含职业探索或兴趣方向困扰，可用 RIASEC 做职业兴趣初筛。",
    ),
    (
        "big_five_tool",
        ["性格", "人格", "人际", "关系", "沟通", "personality"],
        "描述中包含性格、人际或沟通模式，可用 Big Five 初筛辅助自我理解。",
    ),
]


def pending_case_requests(db: Session, patient_id: int):
    return (
        db.query(CaseAssessmentRequest)
        .join(Case, Case.id == CaseAssessmentRequest.case_id)
        .filter(
            CaseAssessmentRequest.patient_id == patient_id,
            CaseAssessmentRequest.status == "pending",
            Case.patient_id == patient_id,
            Case.doctor_id == CaseAssessmentRequest.doctor_id,
            has_bound_relation(Case.doctor_id, patient_id),
        )
    )


def patient_pending_requests(db: Session, patient_id: int) -> list[dict]:
    """来访者待完成的复测请求（咨询师发起），用于来访者侧待办。"""
    rows = pending_case_requests(db, patient_id).order_by(CaseAssessmentRequest.created_at.desc()).all()
    out = []
    for req in rows:
        doctor = db.query(User).filter(User.id == req.doctor_id).first()
        case = db.query(Case).filter(Case.id == req.case_id).first()
        questionnaire = QUESTIONNAIRES.get(req.tool_name, {})
        out.append({
            "id": req.id,
            "tool_name": req.tool_name,
            "title": questionnaire.get("title", req.tool_name),
            "note": req.note or "",
            "doctor_name": public_doctor_name(doctor),
            "case_title": case.title if case else "",
            "created_at": format_dt(req.created_at),
        })
    return out


def patient_progress_payload(db: Session, patient_id: int) -> list[dict]:
    """来访者侧"咨询进程"软化视图：只展示阶段与目标进展，不暴露风险/概念化等内部信息。"""
    cases = (
        db.query(Case)
        .filter(Case.patient_id == patient_id, Case.status == "active",
                has_bound_relation(Case.doctor_id, patient_id))
        .order_by(Case.updated_at.desc())
        .all()
    )
    out = []
    for case in cases:
        doctor = db.query(User).filter(User.id == case.doctor_id).first()
        goals = db.query(CaseGoal).filter(CaseGoal.case_id == case.id).all()
        rated = [int(goal.progress or 0) for goal in goals]
        avg = round(sum(rated) / len(rated)) if rated else 0
        out.append({
            "title": case.title,
            "doctor_name": public_doctor_name(doctor),
            "phase_label": PATIENT_PHASE_LABELS.get(case.phase or "assessment", "进行中"),
            "goal_total": len(goals),
            "goal_progress": avg,
        })
    return out


def questionnaire_payload(tool_name: str) -> dict:
    questionnaire = QUESTIONNAIRES[tool_name]
    return {
        "tool_name": tool_name,
        "title": questionnaire.get("title", tool_name),
        "description": questionnaire.get("description", ""),
        "source": questionnaire.get("source", ""),
        "type": questionnaire.get("type", ""),
        "options": questionnaire.get("options", []),
        "questions": questionnaire.get("questions", []),
        "fields": questionnaire.get("fields", []),
        "official_label": questionnaire.get("official_label", ""),
        "official_url": questionnaire.get("official_url", ""),
        "official_note": questionnaire.get("official_note", ""),
    }


def recommend_assessment_tools(concern: str, limit: int = 3) -> list[dict]:
    sample = (concern or "").lower()
    recommendations = []
    used = set()
    for tool_name, keywords, reason in ASSESSMENT_RECOMMENDATION_RULES:
        if tool_name in QUESTIONNAIRES and any(keyword.lower() in sample for keyword in keywords):
            recommendations.append({
                "tool_name": tool_name,
                "reason": reason,
                "questionnaire": questionnaire_payload(tool_name),
            })
            used.add(tool_name)
        if len(recommendations) >= limit:
            return recommendations

    for tool_name, reason in [
        ("phq9_tool", "作为情绪困扰的基础筛查，可先建立抑郁症状基线。"),
        ("gad7_tool", "作为情绪困扰的基础筛查，可同步观察焦虑症状。"),
        ("isi_tool", "如已完成外部 ISI 评估，可补充录入睡眠严重度总分。"),
    ]:
        if tool_name in QUESTIONNAIRES and tool_name not in used:
            recommendations.append({
                "tool_name": tool_name,
                "reason": reason,
                "questionnaire": questionnaire_payload(tool_name),
            })
        if len(recommendations) >= limit:
            break
    return recommendations


def assessment_payload(request: Request, db: Session, user: User) -> dict:
    featured = [name for name in ASSESSMENT_FEATURED_TOOLS if name in QUESTIONNAIRES]
    remaining = [name for name in QUESTIONNAIRES if name not in featured]
    ordered_tools = featured + remaining
    return {
        "user": user_payload(user),
        "csrf_token": ensure_csrf_token(request),
        "questionnaires": [questionnaire_payload(name) for name in ordered_tools],
        "featured_tools": featured,
        "pending_requests": patient_pending_requests(db, user.id),
    }


def _coerce_numeric(value):
    if isinstance(value, (int, float)) or value in (None, ""):
        return value
    try:
        number = float(value)
        return int(number) if number.is_integer() else number
    except (TypeError, ValueError):
        return value


def normalize_assessment_answers(questionnaire: dict, answers) -> list[dict] | dict:
    q_type = questionnaire.get("type")
    if q_type in {"manual_score", "manual_domains"}:
        raw = answers if isinstance(answers, dict) else {}
        normalized = {}
        field_ids = {field.get("id") for field in questionnaire.get("fields", [])}
        for field in questionnaire.get("fields", []):
            field_id = field.get("id")
            if not field_id:
                continue
            value = raw.get(field_id, "")
            normalized[field_id] = _coerce_numeric(value) if field.get("type") == "number" else str(value or "").strip()
        for key, value in raw.items():
            if key not in field_ids:
                normalized[key] = value
        return normalized

    by_id = {}
    if isinstance(answers, list):
        by_id = {
            item.get("id"): item
            for item in answers
            if isinstance(item, dict) and item.get("id")
        }
    elif isinstance(answers, dict):
        by_id = answers

    normalized = []
    for question in questionnaire.get("questions", []):
        question_id = question.get("id")
        raw_answer = by_id.get(question_id, {})
        value = raw_answer.get("value") if isinstance(raw_answer, dict) else raw_answer
        value = _coerce_numeric(value)
        options = question.get("options") or questionnaire.get("options") or []
        selected = next((option for option in options if option.get("value") == value), None)
        if selected is None and options:
            try:
                selected = next((option for option in options if float(option.get("value")) == float(value)), None)
            except (TypeError, ValueError):
                selected = None
        normalized.append({
            "id": question_id,
            "text": question.get("text", question_id),
            "label": selected.get("label") if selected else str(value),
            "value": selected.get("value") if selected else value,
        })
    return normalized


def assessment_report_text(user: User, questionnaire: dict, tool_name: str, answers, result: dict) -> str:
    lines = [
        "# 心理测评报告",
        "",
        f"来访者：{display_name(user)}",
        f"测评工具：{questionnaire.get('title', tool_name)}",
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## 量表结果",
    ]
    score = result.get("score")
    score_label = questionnaire.get("scoring", {}).get("score_label", "结果")
    if score is not None:
        lines.append(f"- {score_label}：{score}")
    lines.extend([
        f"- 解释等级：{result.get('severity') or '已完成'}",
        f"- 建议：{result.get('recommendation') or '建议结合实际情况和专业访谈综合理解。'}",
    ])
    if result.get("domain_scores"):
        lines.extend(["", "## 维度摘要"])
        for item in result["domain_scores"].values():
            score_value = item.get("score")
            normalized = item.get("normalized")
            normalized_text = f"，标准化 {normalized}" if normalized is not None else ""
            lines.append(f"- {item.get('label')}：{score_value}{normalized_text}，{item.get('level') or '已记录'}")
    if result.get("alerts"):
        lines.extend(["", "## 风险复核提示"])
        lines.extend([f"- {alert}" for alert in result.get("alerts", [])])
    lines.extend([
        "",
        "## 作答摘要",
    ])
    if isinstance(answers, list):
        for answer in answers:
            lines.append(f"- {answer.get('text', answer.get('id'))}：{answer.get('label')}")
    elif isinstance(answers, dict):
        for key, value in answers.items():
            if value not in ("", None):
                lines.append(f"- {key}：{value}")
    lines.extend([
        "",
        "## 临床边界",
        "本报告用于筛查、分流和随访监测，不构成医学诊断。若出现自杀、自伤、伤害他人或急性失控风险，请立即联系当地急救、危机热线或线下专业人员。",
    ])
    return "\n".join(lines)


def bound_patient_payloads(db: Session, doctor_id: int) -> list[dict]:
    patients = (
        db.query(User)
        .join(Relation, Relation.patient_id == User.id)
        .filter(
            User.role == "patient",
            Relation.doctor_id == doctor_id,
            Relation.status == "bound",
        )
        .order_by(User.created_at.desc())
        .all()
    )
    payloads = []
    for patient in patients:
        reports = (
            db.query(Report)
            .filter(
                Report.patient_id == patient.id,
                report_shared_with(doctor_id),
            )
            .order_by(Report.created_at.desc())
            .all()
        )
        item = user_payload(patient)
        item["reports"] = [
            {
                "id": report.id,
                "created_at": format_dt(report.created_at),
                "created_at_full": report.created_at.strftime("%Y-%m-%d %H:%M:%S") if report.created_at else "",
                "excerpt": (report.content or "")[:180],
            }
            for report in reports
        ]
        payloads.append(item)
    return payloads


def copilot_context_payload(request: Request, db: Session, doctor: User) -> dict:
    recent_items = (
        db.query(KnowledgeItem)
        .filter(KnowledgeItem.doctor_id == doctor.id)
        .order_by(KnowledgeItem.updated_at.desc())
        .limit(8)
        .all()
    )
    return {
        "user": user_payload(doctor),
        "csrf_token": ensure_csrf_token(request),
        "patients": bound_patient_payloads(db, doctor.id),
        "cases": doctor_cases_payload(db, doctor.id),
        "recent_knowledge": [knowledge_item_payload(item, include_content=False) for item in recent_items],
        "model_available": bool(os.getenv("DASHSCOPE_API_KEY")),
    }


def search_doctor_knowledge(db: Session, doctor_id: int, query_text: str, limit: int = 5) -> list[KnowledgeItem]:
    query_text = (query_text or "").strip()
    query = db.query(KnowledgeItem).filter(KnowledgeItem.doctor_id == doctor_id)
    if query_text:
        terms = [term.strip() for term in query_text.replace("，", " ").replace(",", " ").split() if term.strip()]
        filters = []
        for term in terms[:6] or [query_text]:
            filters.extend([
                KnowledgeItem.title.contains(term),
                KnowledgeItem.content.contains(term),
                KnowledgeItem.tags.contains(term),
                KnowledgeItem.author.contains(term),
                KnowledgeItem.category.contains(term),
            ])
        query = query.filter(or_(*filters))
    return query.order_by(KnowledgeItem.updated_at.desc()).limit(limit).all()


def paper_search(query_text: str, limit: int = 5) -> tuple[list[dict], str]:
    if not query_text.strip():
        return [], "请输入论文/指南检索关键词。"
    try:
        from duckduckgo_search import DDGS

        search_query = f"{query_text} psychology psychotherapy clinical guideline research paper"
        rows = list(DDGS().text(search_query, max_results=limit))
        results = [
            {
                "title": row.get("title", ""),
                "url": row.get("href") or row.get("url") or "",
                "snippet": row.get("body", ""),
            }
            for row in rows
        ]
        return results, ""
    except Exception as exc:
        return [], f"联网论文检索暂不可用：{exc}"


def build_copilot_messages(
    doctor: User,
    prompt: str,
    knowledge_sources: list[dict],
    paper_sources: list[dict],
    selected_patient: User | None,
    selected_report: Report | None,
    selected_note: PatientNote | None,
    case_context: str = "",
) -> list[dict]:
    context_blocks = []
    if case_context:
        context_blocks.append(case_context)
    if selected_patient:
        context_blocks.append(
            "【指定来访者】\n"
            f"姓名：{display_name(selected_patient)}\n"
            f"年龄：{selected_patient.age or '未设置'}\n"
            f"性别：{selected_patient.gender or '未设置'}\n"
            f"身份备注：{selected_patient.identity_info or '无'}"
        )
    if selected_report:
        note_text = selected_note.note_content if selected_note else ""
        context_blocks.append(
            "【指定报告】\n"
            f"报告时间：{format_dt(selected_report.created_at)}\n"
            f"报告内容：{(selected_report.content or '')[:3000]}\n"
            f"咨询师笔记：{note_text[:1200] if note_text else '无'}"
        )
    if knowledge_sources:
        context_blocks.append(
            "【我的知识库检索结果】\n" + "\n\n".join(
                f"{idx + 1}. {item['title']}（{item.get('category') or '未分类'}，作者：{item.get('author') or '未署名'}）\n"
                f"{item['content'][:1200]}"
                for idx, item in enumerate(knowledge_sources)
            )
        )
    if paper_sources:
        context_blocks.append(
            "【联网论文/指南检索摘要】\n" + "\n".join(
                f"{idx + 1}. {item.get('title')}\n{item.get('snippet')}\n{item.get('url')}"
                for idx, item in enumerate(paper_sources)
            )
        )
    context_text = "\n\n".join(context_blocks) or "本次未选择额外上下文，请只基于医生问题给出通用专业建议。"
    system_prompt = (
        "你是心理咨询师的临床 Copilot，只提供专业辅助、资料整理、假设生成和沟通建议。"
        "你必须明确区分事实、推断和建议；不能替代诊断、处方或危机处置。"
        "如果上下文不足，说明缺口并给出下一步需要补充的信息。"
        "遇到自杀、自伤、伤害他人、精神病性症状或急性失控风险时，优先给出安全评估、转介和应急处置建议。"
        "回答使用中文，结构清晰，避免过度确定。"
    )
    return [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                f"咨询师：{display_name(doctor)}\n"
                f"已选择上下文：\n{context_text}\n\n"
                f"医生问题：{prompt}"
            ),
        },
    ]


def fallback_copilot_answer(
    prompt: str,
    knowledge_sources: list[dict],
    paper_sources: list[dict],
    selected_patient: User | None,
    selected_report: Report | None,
    paper_error: str = "",
) -> str:
    lines = [
        "当前未配置可用的大模型 API，以下为基于已选择上下文的结构化辅助摘要。",
        "",
        "## 问题聚焦",
        prompt.strip(),
    ]
    if selected_patient:
        lines.extend([
            "",
            "## 来访者上下文",
            f"- {display_name(selected_patient)}，{selected_patient.gender or '性别未设置'}，{selected_patient.age or '年龄未设置'}岁",
        ])
    if selected_report:
        lines.extend([
            "",
            "## 指定报告",
            f"- 报告时间：{format_dt(selected_report.created_at)}",
            f"- 摘要：{(selected_report.content or '')[:420]}",
        ])
    if knowledge_sources:
        lines.extend(["", "## 知识库命中"])
        for item in knowledge_sources:
            lines.append(f"- {item['title']}：{item['content'][:180]}")
    if paper_sources:
        lines.extend(["", "## 论文/指南检索"])
        for item in paper_sources:
            lines.append(f"- {item.get('title')}：{item.get('snippet')}")
    if paper_error:
        lines.extend(["", f"论文检索提示：{paper_error}"])
    lines.extend([
        "",
        "## 建议工作流",
        "1. 先核对主诉、病程、功能受损、风险因素和保护因素。",
        "2. 将量表/报告作为线索，不单独作为诊断依据。",
        "3. 若涉及自杀、自伤或急性风险，立即完成安全评估、支持者联络和线下转介。",
    ])
    return "\n".join(lines)


def invoke_copilot_llm(messages: list[dict]) -> str | None:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return None
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("COPILOT_MODEL", "qwen-plus"),
            openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=api_key,
            temperature=0.35,
        )
        response = llm.invoke(messages)
        content = getattr(response, "content", "") or ""
        return content.strip() or None
    except Exception:
        return None


def has_bound_relation(doctor_id, patient_id):
    return exists().where(
        Relation.doctor_id == doctor_id,
        Relation.patient_id == patient_id,
        Relation.status == "bound",
    ).correlate_except(Relation)


def report_shared_with(doctor_id):
    return exists().where(
        ReportShare.doctor_id == doctor_id,
        ReportShare.patient_id == Report.patient_id,
        ReportShare.report_id == Report.id,
    ).correlate_except(ReportShare)


def doctor_can_access_report(db: Session, doctor_id: int, report: Report) -> bool:
    return db.query(Report.id).filter(
        Report.id == report.id,
        report_shared_with(doctor_id),
        has_bound_relation(doctor_id, Report.patient_id),
    ).first() is not None


# ==========================================
# 个案全周期管理：来访者主线的中心对象
# ==========================================

RISK_LEVELS = ["none", "low", "medium", "high"]
RISK_LABELS = {"none": "无明显风险", "low": "低风险", "medium": "中风险", "high": "高风险"}
CASE_STATUS_LABELS = {"intake": "建案中", "active": "进行中", "closed": "已结案"}

PHASE_ORDER = ["assessment", "intervention", "consolidation", "closing"]
PHASE_LABELS = {
    "assessment": "评估期",
    "intervention": "干预期",
    "consolidation": "巩固期",
    "closing": "结案期",
}
# 来访者侧的软化措辞（不暴露临床术语）
PATIENT_PHASE_LABELS = {
    "assessment": "了解与评估阶段",
    "intervention": "正在一起推进改变",
    "consolidation": "巩固与维持阶段",
    "closing": "准备好好告别",
}
FORMULATION_FIELDS = ["predisposing", "precipitating", "perpetuating", "protective", "summary"]
FORMULATION_LABELS = {
    "predisposing": "易感因素",
    "precipitating": "诱发因素",
    "perpetuating": "维持因素",
    "protective": "保护因素",
    "summary": "整体临床假设",
}
# 复测恶化判定：方向 +1 表示分数升高=恶化，-1 表示分数降低=恶化；阈值为触发预警的变化量
WORSENING_RULES = {
    "phq9_tool": (1, 5), "gad7_tool": (1, 5), "isi_tool": (1, 6),
    "pcl5_tool": (1, 10), "dass21_tool": (1, 6), "sds_tool": (1, 10),
    "sas_tool": (1, 10), "bdi_tool": (1, 6), "hamd_tool": (1, 6),
    "hama_tool": (1, 6), "pss_tool": (1, 6), "psqi_tool": (1, 4),
    "suicide_risk_tool": (1, 1), "self_harm_tool": (1, 1),
    "moca_tool": (-1, 3), "mmse_tool": (-1, 3),
}
DEFAULT_WORSENING = (1, 5)


def normalize_phase(value: str) -> str:
    value = (value or "").strip().lower()
    return value if value in PHASE_ORDER else "assessment"


def parse_formulation(raw: str) -> dict:
    try:
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            data = {}
    except (json.JSONDecodeError, TypeError):
        data = {}
    return {field: str(data.get(field, "") or "") for field in FORMULATION_FIELDS}


def formulation_payload(raw: str) -> list[dict]:
    data = parse_formulation(raw)
    return [{"key": field, "label": FORMULATION_LABELS[field], "value": data[field]} for field in FORMULATION_FIELDS]


def assessment_tool_options() -> list[dict]:
    names = [n for n in ASSESSMENT_FEATURED_TOOLS if n in QUESTIONNAIRES]
    names += [n for n in QUESTIONNAIRES if n not in names]
    return [{"tool_name": n, "title": QUESTIONNAIRES[n].get("title", n)} for n in names]


def case_request_payload(req: CaseAssessmentRequest) -> dict:
    questionnaire = QUESTIONNAIRES.get(req.tool_name, {})
    return {
        "id": req.id,
        "tool_name": req.tool_name,
        "title": questionnaire.get("title", req.tool_name),
        "note": req.note or "",
        "status": req.status or "pending",
        "created_at": format_dt(req.created_at),
        "completed_at": format_dt(req.completed_at),
    }


def case_knowledge_payload(db: Session, case: Case) -> list[dict]:
    rows = (
        db.query(CaseKnowledge)
        .filter(CaseKnowledge.case_id == case.id)
        .order_by(CaseKnowledge.created_at.desc())
        .all()
    )
    out = []
    for row in rows:
        item = db.query(KnowledgeItem).filter(KnowledgeItem.id == row.knowledge_item_id).first()
        if not item:
            continue
        out.append({
            "pin_id": row.id,
            "item_id": item.id,
            "title": item.title,
            "category": item.category or "未分类",
            "note": row.note or "",
            "excerpt": (item.content or "")[:160],
        })
    return out


def normalize_risk_level(value: str) -> str:
    value = (value or "").strip().lower()
    return value if value in RISK_LEVELS else "none"


def max_risk_level(levels) -> str:
    indices = [RISK_LEVELS.index(level) for level in levels if level in RISK_LEVELS]
    return RISK_LEVELS[max(indices)] if indices else "none"


def require_case(db: Session, doctor: User, case_id: int) -> Case:
    """Load a case the doctor owns and is still bound to the patient."""
    case = db.query(Case).filter(Case.id == case_id, Case.doctor_id == doctor.id).first()
    if not case:
        raise HTTPException(status_code=404, detail="个案不存在或无权访问")
    bound = db.query(Relation).filter_by(
        doctor_id=doctor.id,
        patient_id=case.patient_id,
        status="bound",
    ).first()
    if not bound:
        raise HTTPException(status_code=403, detail="与该来访者的绑定关系已解除")
    return case


def case_goal_payload(goal: CaseGoal) -> dict:
    return {
        "id": goal.id,
        "title": goal.title,
        "detail": goal.detail or "",
        "progress": int(goal.progress or 0),
        "status": goal.status or "open",
        "sort_order": goal.sort_order or 0,
        "updated_at": format_dt(goal.updated_at or goal.created_at),
    }


def case_session_payload(session: CaseSession) -> dict:
    return {
        "id": session.id,
        "session_no": session.session_no or 1,
        "session_date": format_dt(session.session_date),
        "theme": session.theme or "",
        "progress_note": session.progress_note or "",
        "risk_level": session.risk_level or "none",
        "risk_label": RISK_LABELS.get(session.risk_level or "none", ""),
        "created_at": format_dt(session.created_at),
    }


def visible_case_assessments(db: Session):
    """Resolve archived links against current binding and sharing, including older session-only links."""
    return (
        db.query(CaseAssessment, Report)
        .select_from(CaseAssessment)
        .join(Case, Case.id == CaseAssessment.case_id)
        .join(Report, or_(
            CaseAssessment.report_id == Report.id,
            and_(CaseAssessment.report_id.is_(None),
                 Report.session_id != "",
                 Report.session_id == CaseAssessment.session_id),
        ))
        .filter(
            Report.patient_id == Case.patient_id,
            report_shared_with(Case.doctor_id),
            has_bound_relation(Case.doctor_id, Case.patient_id),
        )
    )


def attached_session_ids(db: Session, case_id: int) -> list[str]:
    rows = visible_case_assessments(db).filter(
        CaseAssessment.case_id == case_id, Report.session_id != "",
    ).with_entities(Report.session_id).distinct().all()
    return [session_id for (session_id,) in rows]


def assessment_session_payload(db: Session, report: Report) -> dict:
    """一次评估会话的摘要（报告 + 其结构化量表结果），用于归档列表与待归档池。"""
    results = (
        db.query(AssessmentResult)
        .filter(
            AssessmentResult.patient_id == report.patient_id,
            AssessmentResult.session_id == report.session_id,
        )
        .order_by(AssessmentResult.created_at.asc())
        .all()
        if report.session_id else []
    )
    tools = [
        {
            "tool_name": item.tool_name,
            "title": item.title,
            "score": item.score,
            "severity": item.severity or "",
        }
        for item in results
    ]
    summary = "、".join(
        f"{item['title']}" + (f"({item['severity']})" if item["severity"] else "")
        for item in tools
    ) or "测评报告"
    return {
        "report_id": report.id,
        "session_id": report.session_id or "",
        "created_at": format_dt(report.created_at),
        "tools": tools,
        "summary": summary,
    }


def case_attached_assessments(db: Session, case: Case) -> list[dict]:
    """已归档到本个案的评估会话。"""
    links = (
        visible_case_assessments(db)
        .filter(CaseAssessment.case_id == case.id)
        .order_by(CaseAssessment.created_at.desc())
        .all()
    )
    out = []
    for link, report in links:
        item = assessment_session_payload(db, report)
        item["link_id"] = link.id
        item["source"] = link.source or "filed"
        out.append(item)
    return out


def case_fileable_assessments(db: Session, doctor: User, case: Case) -> list[dict]:
    """可归入本个案的评估：该来访者分享给本咨询师、且尚未归档到本个案的报告。"""
    attached = visible_case_assessments(db).filter(
        CaseAssessment.case_id == case.id,
    ).with_entities(Report.id)
    reports = (
        db.query(Report)
        .filter(
            Report.patient_id == case.patient_id,
            has_bound_relation(doctor.id, Report.patient_id),
            report_shared_with(doctor.id),
            Report.id.notin_(attached),
        )
        .order_by(Report.created_at.desc())
        .all()
    )
    out = []
    for report in reports:
        out.append(assessment_session_payload(db, report))
    return out


def case_trend_series(db: Session, case: Case) -> list[dict]:
    """跨次量表分数的纵向趋势，仅统计归档到本个案的会话，且只用结构化分数。"""
    session_ids = attached_session_ids(db, case.id)
    if not session_ids:
        return []
    rows = (
        db.query(AssessmentResult)
        .filter(
            AssessmentResult.patient_id == case.patient_id,
            AssessmentResult.session_id.in_(session_ids),
            AssessmentResult.score.isnot(None),
        )
        .order_by(AssessmentResult.created_at.asc())
        .all()
    )
    grouped: dict[str, dict] = {}
    for row in rows:
        bucket = grouped.setdefault(
            row.tool_name,
            {"tool_name": row.tool_name, "title": row.title or row.tool_name, "points": []},
        )
        bucket["points"].append({
            "date": format_dt(row.created_at),
            "score": float(row.score),
            "severity": row.severity or "",
        })
    # 只保留有至少一个分数的工具，按数据点多的排前（趋势更有意义）
    series = [item for item in grouped.values() if item["points"]]
    series.sort(key=lambda item: len(item["points"]), reverse=True)
    return series


def case_risk_alerts(db: Session, case: Case) -> list[dict]:
    """基于归档评估的复测对比，识别症状恶化并给出预警。"""
    alerts = []
    for series in case_trend_series(db, case):
        points = series["points"]
        if len(points) < 2:
            continue
        direction, threshold = WORSENING_RULES.get(series["tool_name"], DEFAULT_WORSENING)
        delta = points[-1]["score"] - points[-2]["score"]
        if direction * delta >= threshold:
            trend_word = "上升" if delta > 0 else "下降"
            alerts.append({
                "tool_name": series["tool_name"],
                "title": series["title"],
                "from": points[-2]["score"],
                "to": points[-1]["score"],
                "message": f"{series['title']} 较上次{trend_word} {abs(delta):g}，提示症状可能加重，建议优先复核风险与安全状况。",
            })
    return alerts


def case_timeline(db: Session, case: Case, sessions: list[CaseSession] | None = None) -> list[dict]:
    """统一时间轴：建案、量表评估、会谈记录、阶段流转按时间倒序汇合。"""
    if sessions is None:
        sessions = (
            db.query(CaseSession)
            .filter(CaseSession.case_id == case.id)
            .order_by(CaseSession.session_date.desc())
            .all()
        )
    events: list[dict] = []
    if case.created_at:
        events.append({
            "type": "case_open",
            "at": case.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "label": "建立个案档案",
            "detail": case.title,
        })
    report_by_session = dict(
        visible_case_assessments(db)
        .filter(CaseAssessment.case_id == case.id, Report.session_id != "")
        .with_entities(Report.session_id, Report.id)
        .all()
    )
    session_ids = list(report_by_session)
    assessments = (
        db.query(AssessmentResult)
        .filter(
            AssessmentResult.patient_id == case.patient_id,
            AssessmentResult.session_id.in_(session_ids),
        )
        .order_by(AssessmentResult.created_at.asc())
        .all()
    ) if session_ids else []
    for item in assessments:
        if not item.created_at:
            continue
        score_text = "" if item.score is None else f"得分 {item.score:g}"
        detail = "，".join(part for part in [score_text, item.severity or ""] if part)
        report_id = report_by_session.get(item.session_id)
        events.append({
            "type": "assessment",
            "at": item.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "label": item.title or item.tool_name,
            "detail": detail,
            "link": f"/reports/{report_id}" if report_id else "",
        })
    for session in sessions:
        when = session.session_date or session.created_at
        if not when:
            continue
        events.append({
            "type": "session",
            "at": when.strftime("%Y-%m-%d %H:%M:%S"),
            "label": f"第 {session.session_no or 1} 次会谈" + (f"·{session.theme}" if session.theme else ""),
            "detail": session.progress_note or "",
            "risk_level": session.risk_level or "none",
            "tab": "session",
        })
    phase_logs = (
        db.query(CasePhaseLog)
        .filter(CasePhaseLog.case_id == case.id)
        .order_by(CasePhaseLog.changed_at.asc())
        .all()
    )
    for log in phase_logs:
        if not log.changed_at:
            continue
        events.append({
            "type": "phase",
            "at": log.changed_at.strftime("%Y-%m-%d %H:%M:%S"),
            "label": f"进入{PHASE_LABELS.get(log.phase, log.phase)}",
            "detail": log.note or "",
        })
    if case.status == "closed" and case.closed_at:
        events.append({
            "type": "case_close",
            "at": case.closed_at.strftime("%Y-%m-%d %H:%M:%S"),
            "label": "个案结案",
            "detail": "",
        })
    events.sort(key=lambda event: event["at"], reverse=True)
    return events


def case_summary_payload(db: Session, case: Case, stats: dict | None = None, patient: User | None = None) -> dict:
    """个案摘要。stats/patient 可由批量查询预计算传入，避免 N+1。"""
    if patient is None:
        patient = db.query(User).filter(User.id == case.patient_id).first()
    if stats is None:
        stats = {
            "goal_count": db.query(CaseGoal).filter(CaseGoal.case_id == case.id).count(),
            "session_count": db.query(CaseSession).filter(CaseSession.case_id == case.id).count(),
            "assessment_count": visible_case_assessments(db).filter(CaseAssessment.case_id == case.id).count(),
            "pending_requests": db.query(CaseAssessmentRequest).filter(
                CaseAssessmentRequest.case_id == case.id,
                CaseAssessmentRequest.status == "pending",
            ).count(),
            "last_session_at": "",
        }
        last_session = (
            db.query(CaseSession)
            .filter(CaseSession.case_id == case.id)
            .order_by(CaseSession.session_date.desc())
            .first()
        )
        stats["last_session_at"] = format_dt(last_session.session_date) if last_session else ""
    return {
        "id": case.id,
        "title": case.title,
        "status": case.status or "active",
        "status_label": CASE_STATUS_LABELS.get(case.status or "active", case.status or ""),
        "phase": case.phase or "assessment",
        "phase_label": PHASE_LABELS.get(case.phase or "assessment", ""),
        "risk_level": case.risk_level or "none",
        "risk_label": RISK_LABELS.get(case.risk_level or "none", ""),
        "patient": user_payload(patient) if patient else None,
        "goal_count": stats.get("goal_count", 0),
        "session_count": stats.get("session_count", 0),
        "assessment_count": stats.get("assessment_count", 0),
        "pending_requests": stats.get("pending_requests", 0),
        "last_session_at": stats.get("last_session_at", ""),
        "created_at": format_dt(case.created_at),
        "updated_at": format_dt(case.updated_at),
    }


def doctor_cases_payload(db: Session, doctor_id: int) -> list[dict]:
    cases = (
        db.query(Case)
        .filter(Case.doctor_id == doctor_id, has_bound_relation(doctor_id, Case.patient_id))
        .order_by(Case.status.asc(), Case.updated_at.desc())
        .all()
    )
    if not cases:
        return []
    case_ids = [case.id for case in cases]

    def grouped_count(model) -> dict:
        return dict(
            db.query(model.case_id, func.count(model.id))
            .filter(model.case_id.in_(case_ids))
            .group_by(model.case_id)
            .all()
        )

    goal_counts = grouped_count(CaseGoal)
    session_counts = grouped_count(CaseSession)
    assessment_counts = dict(
        visible_case_assessments(db)
        .filter(CaseAssessment.case_id.in_(case_ids))
        .with_entities(CaseAssessment.case_id, func.count(func.distinct(CaseAssessment.id)))
        .group_by(CaseAssessment.case_id)
        .all()
    )
    pending_counts = dict(
        db.query(CaseAssessmentRequest.case_id, func.count(CaseAssessmentRequest.id))
        .filter(
            CaseAssessmentRequest.case_id.in_(case_ids),
            CaseAssessmentRequest.status == "pending",
        )
        .group_by(CaseAssessmentRequest.case_id)
        .all()
    )
    last_sessions = dict(
        db.query(CaseSession.case_id, func.max(CaseSession.session_date))
        .filter(CaseSession.case_id.in_(case_ids))
        .group_by(CaseSession.case_id)
        .all()
    )
    patient_ids = {case.patient_id for case in cases}
    patients = {u.id: u for u in db.query(User).filter(User.id.in_(patient_ids)).all()}

    payloads = []
    for case in cases:
        last = last_sessions.get(case.id)
        stats = {
            "goal_count": goal_counts.get(case.id, 0),
            "session_count": session_counts.get(case.id, 0),
            "assessment_count": assessment_counts.get(case.id, 0),
            "pending_requests": pending_counts.get(case.id, 0),
            "last_session_at": format_dt(last) if last else "",
        }
        payloads.append(case_summary_payload(db, case, stats=stats, patient=patients.get(case.patient_id)))
    return payloads


def case_detail_payload(request: Request, db: Session, doctor: User, case_id: int) -> dict:
    case = require_case(db, doctor, case_id)
    patient = db.query(User).filter(User.id == case.patient_id).first()
    goals = (
        db.query(CaseGoal)
        .filter(CaseGoal.case_id == case.id)
        .order_by(CaseGoal.sort_order.asc(), CaseGoal.created_at.asc())
        .all()
    )
    sessions = (
        db.query(CaseSession)
        .filter(CaseSession.case_id == case.id)
        .order_by(CaseSession.session_date.desc(), CaseSession.created_at.desc())
        .all()
    )
    requests = (
        db.query(CaseAssessmentRequest)
        .filter(CaseAssessmentRequest.case_id == case.id)
        .order_by(CaseAssessmentRequest.status.asc(), CaseAssessmentRequest.created_at.desc())
        .all()
    )
    return {
        "user": user_payload(doctor),
        "csrf_token": ensure_csrf_token(request),
        "case": {
            "id": case.id,
            "title": case.title,
            "presenting_problem": case.presenting_problem or "",
            "conceptualization": case.conceptualization or "",
            "status": case.status or "active",
            "status_label": CASE_STATUS_LABELS.get(case.status or "active", ""),
            "phase": case.phase or "assessment",
            "phase_label": PHASE_LABELS.get(case.phase or "assessment", ""),
            "formulation": formulation_payload(case.formulation_json),
            "risk_level": case.risk_level or "none",
            "risk_label": RISK_LABELS.get(case.risk_level or "none", ""),
            "created_at": format_dt(case.created_at),
            "updated_at": format_dt(case.updated_at),
            "closed_at": format_dt(case.closed_at),
        },
        "phases": [{"value": p, "label": PHASE_LABELS[p]} for p in PHASE_ORDER],
        "patient": user_payload(patient) if patient else None,
        "goals": [case_goal_payload(goal) for goal in goals],
        "sessions": [case_session_payload(session) for session in sessions],
        "trend": case_trend_series(db, case),
        "alerts": case_risk_alerts(db, case),
        "timeline": case_timeline(db, case, sessions),
        "attached_assessments": case_attached_assessments(db, case),
        "fileable_assessments": case_fileable_assessments(db, doctor, case),
        "requests": [case_request_payload(req) for req in requests],
        "pinned_knowledge": case_knowledge_payload(db, case),
        "assessment_tools": assessment_tool_options(),
        "next_session_no": (sessions[0].session_no + 1) if sessions else 1,
    }


def build_case_context_block(db: Session, case: Case) -> str:
    """把个案的结构化信息拼成 Copilot 上下文，刻意不包含任何会谈逐字内容。"""
    goals = (
        db.query(CaseGoal)
        .filter(CaseGoal.case_id == case.id)
        .order_by(CaseGoal.sort_order.asc(), CaseGoal.created_at.asc())
        .all()
    )
    goal_status_labels = {"open": "进行中", "achieved": "已达成", "dropped": "已搁置"}
    goal_lines = [
        f"- {goal.title}：进展 {int(goal.progress or 0)}%（{goal_status_labels.get(goal.status, goal.status or '进行中')}）"
        for goal in goals
    ] or ["- 暂未设定咨询目标"]

    trend = case_trend_series(db, case)
    trend_lines = []
    for series in trend:
        points = series["points"]
        rendered = " → ".join(
            f"{point['score']:g}" + (f"({point['severity']})" if point["severity"] else "")
            for point in points
        )
        arrow = ""
        if len(points) >= 2:
            delta = points[-1]["score"] - points[0]["score"]
            arrow = "（↓下降）" if delta < 0 else ("（↑上升）" if delta > 0 else "（持平）")
        trend_lines.append(f"- {series['title']}：{rendered}{arrow}")
    trend_text = "\n".join(trend_lines) if trend_lines else "- 暂无可对比的量表分数"

    recent_sessions = (
        db.query(CaseSession)
        .filter(CaseSession.case_id == case.id)
        .order_by(CaseSession.session_date.desc())
        .limit(4)
        .all()
    )
    session_lines = [
        f"- {format_dt(session.session_date)} 第{session.session_no or 1}次"
        + (f"·{session.theme}" if session.theme else "")
        + f"（风险：{RISK_LABELS.get(session.risk_level or 'none', '无')}）"
        for session in recent_sessions
    ] or ["- 暂无会谈记录"]

    formulation = parse_formulation(case.formulation_json)
    formulation_lines = [
        f"- {FORMULATION_LABELS[field]}：{formulation[field]}"
        for field in FORMULATION_FIELDS
        if formulation[field].strip()
    ] or ["- 暂未填写结构化概念化"]

    alerts = case_risk_alerts(db, case)
    alert_text = "\n".join(f"- {alert['message']}" for alert in alerts) if alerts else ""

    body = (
        "【个案档案（结构化，不含会谈逐字内容）】\n"
        f"个案：{case.title}（{CASE_STATUS_LABELS.get(case.status or 'active', '')}，"
        f"阶段：{PHASE_LABELS.get(case.phase or 'assessment', '')}，"
        f"当前风险：{RISK_LABELS.get(case.risk_level or 'none', '无')}）\n"
        f"主诉：{case.presenting_problem or '未填写'}\n"
        "个案概念化（5P）：\n" + "\n".join(formulation_lines) + "\n"
        f"概念化总述：{case.conceptualization or '未填写'}\n"
        "咨询目标：\n" + "\n".join(goal_lines) + "\n"
        "量表分数趋势：\n" + trend_text + "\n"
        "近期会谈主题：\n" + "\n".join(session_lines)
    )
    if alert_text:
        body += "\n⚠️ 复测预警：\n" + alert_text
    return body


def render_app(request: Request, page: str, payload: dict, title: str = "智能心理平台"):
    return templates.TemplateResponse(
        request=request,
        name="app.html",
        context={
            "title": title,
            "page": page,
            "payload": payload,
        },
    )


def render_frontend_or_app(
    request: Request,
    page: str,
    payload: dict,
    title: str = "智能心理平台",
):
    if SERVE_BUILT_FRONTEND and FRONTEND_INDEX.exists():
        return FileResponse(FRONTEND_INDEX)
    return render_app(request, page, payload, title)


def dashboard_payload(request: Request, db: Session, user: User) -> dict:
    payload = {
        "user": user_payload(user),
        "csrf_token": ensure_csrf_token(request),
        "main_app_url": os.getenv("MAIN_APP_URL", "http://127.0.0.1:8000").rstrip("/"),
    }

    if user.role == "patient":
        reports = db.query(Report).filter(Report.patient_id == user.id).order_by(Report.created_at.desc()).all()
        payload["reports"] = [report_payload_for_user(db, report, user) for report in reports]
        binds = []
        rels = db.query(Relation).filter(Relation.patient_id == user.id).all()
        for relation in rels:
            doctor = db.query(User).filter(User.id == relation.doctor_id).first()
            if doctor:
                binds.append({
                    "id": relation.id,
                    "status": relation.status,
                    "doctor": {"display_name": public_doctor_name(doctor)},
                })
        payload["binds"] = binds
        payload["pending_requests"] = patient_pending_requests(db, user.id)
        payload["progress"] = patient_progress_payload(db, user.id)

    elif user.role == "doctor":
        pending_binds = []
        bound_patients = []
        rels = db.query(Relation).filter(Relation.doctor_id == user.id).all()
        for relation in rels:
            patient = db.query(User).filter(User.id == relation.patient_id).first()
            if not patient:
                continue
            item = {
                "id": relation.id,
                "status": relation.status,
                "patient": {"display_name": display_name(patient), "account_email": patient.account_email},
            }
            if relation.status == "pending_doctor":
                pending_binds.append(item)
            elif relation.status == "bound":
                item["patient"] = user_payload(patient)
                bound_patients.append(item)
        payload["pending_binds"] = pending_binds
        payload["bound_patients"] = bound_patients
        payload["cases"] = doctor_cases_payload(db, user.id)

    elif user.role == "admin":
        payload["doctor_applicants"] = [
            user_payload(applicant)
            for applicant in db.query(User).filter(User.role_request == "doctor").all()
        ]
        payload["academy_summary"] = academy_admin_summary(db)

    return payload


def doctors_payload(request: Request, db: Session) -> dict:
    doctors = db.query(User).filter(User.role == "doctor").all()
    return {
        "doctors": [
            {
                "id": doctor.id,
                "display_name": public_doctor_name(doctor),
                "doctor_title": doctor.doctor_title or "",
                "doctor_degree": doctor.doctor_degree or "",
                "doctor_workplace": doctor.doctor_workplace or "",
                "doctor_specialty": doctor.doctor_specialty or "",
                "doctor_bio": doctor.doctor_bio or "",
            }
            for doctor in doctors
        ],
        "csrf_token": ensure_csrf_token(request),
    }


def patient_file_payload(request: Request, db: Session, doctor: User, patient_id: int) -> dict:
    relation = db.query(Relation).filter_by(
        doctor_id=doctor.id,
        patient_id=patient_id,
        status="bound",
    ).first()
    if not relation:
        raise HTTPException(status_code=403, detail="无权访问该患者档案")

    patient = db.query(User).filter(User.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="患者不存在")

    shared_reports = (
        db.query(Report)
        .filter(
            Report.patient_id == patient_id,
            report_shared_with(doctor.id),
        )
        .order_by(Report.created_at.desc())
        .all()
    )
    notes_payload = {}
    for report in shared_reports:
        note = db.query(PatientNote).filter_by(doctor_id=doctor.id, report_id=report.id).first()
        notes_payload[str(report.id)] = {
            "id": note.id if note else None,
            "note_content": note.note_content if note else "",
            "updated_at": format_dt(note.updated_at or note.created_at) if note else "",
        }

    patient_cases = (
        db.query(Case)
        .filter(Case.doctor_id == doctor.id, Case.patient_id == patient_id)
        .order_by(Case.status.asc(), Case.updated_at.desc())
        .all()
    )

    return {
        "patient": user_payload(patient),
        "reports": [report_payload(report) for report in shared_reports],
        "report_notes": notes_payload,
        "cases": [case_summary_payload(db, case) for case in patient_cases],
        "csrf_token": ensure_csrf_token(request),
    }


def report_detail_payload(request: Request, db: Session, report_id: int) -> dict:
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    user = require_user(request, db)
    allowed = report.patient_id == user.id
    if user.role == "doctor":
        allowed = bool(
            doctor_can_access_report(db, user.id, report)
        )
    if user.role == "admin":
        allowed = True
    if not allowed:
        raise HTTPException(status_code=403, detail="无权访问该报告")
    structured_results = []
    if report.session_id:
        structured_results = db.query(AssessmentResult).filter(
            AssessmentResult.patient_id == report.patient_id,
            AssessmentResult.session_id == report.session_id,
        ).order_by(AssessmentResult.created_at.asc()).all()
    return {
        "report": report_payload(report),
        "assessment_results": [assessment_result_payload(item) for item in structured_results],
    }


def knowledge_base_payload(
    request: Request,
    db: Session,
    user: User,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    source: str = "",
) -> dict:
    query = db.query(KnowledgeItem).filter(KnowledgeItem.doctor_id == user.id)
    if search:
        query = query.filter(
            or_(
                KnowledgeItem.title.contains(search),
                KnowledgeItem.content.contains(search),
                KnowledgeItem.tags.contains(search),
                KnowledgeItem.author.contains(search),
            )
        )
    if category:
        query = query.filter(KnowledgeItem.category == category)
    if source == "mine":
        query = query.filter(KnowledgeItem.source_item_id.is_(None))
    elif source == "collected":
        query = query.filter(KnowledgeItem.source_item_id.isnot(None))

    items = query.order_by(KnowledgeItem.updated_at.desc()).all()
    selected_item = None
    if article_id > 0:
        selected_item = db.query(KnowledgeItem).filter_by(id=article_id, doctor_id=user.id).first()
        if selected_item and source == "mine" and selected_item.source_item_id:
            selected_item = None
        elif selected_item and source == "collected" and not selected_item.source_item_id:
            selected_item = None
    if not selected_item and items:
        selected_item = items[0]

    all_categories = db.query(KnowledgeItem.category).filter(KnowledgeItem.doctor_id == user.id).distinct().all()
    categories_list = [item[0] for item in all_categories if item[0]]

    return {
        "user": user_payload(user),
        "items": [knowledge_item_payload(item, include_content=False) for item in items],
        "selected_item": knowledge_item_payload(selected_item) if selected_item else None,
        "categories": categories_list,
        "current_search": search,
        "current_category": category,
        "current_source": source if source in {"mine", "collected"} else "",
        "csrf_token": ensure_csrf_token(request),
    }




ACADEMY_RELEVANCE_TERMS = [
    "心理", "咨询", "治疗", "疗愈", "来访", "患者", "临床", "精神", "情绪", "认知",
    "行为", "创伤", "焦虑", "抑郁", "睡眠", "成瘾", "危机", "自杀", "自伤", "人格",
    "家庭", "关系", "青少年", "量表", "评估", "干预", "督导", "psy", "therapy",
    "counsel", "cbt", "dbt", "act", "emdr", "trauma", "depression", "anxiety",
    "依恋", "移情", "反移情", "哀伤", "正念", "边界", "伦理", "精神分析", "人本",
    "存在主义", "家庭治疗", "叙事", "沙盘", "催眠", "森田", "荣格", "弗洛伊德",
    "温尼科特", "拉康", "阿德勒", "团体", "个案", "会谈", "共情", "阻抗", "防御",
    "精神动力", "心理教育", "psychoeducation", "attachment", "mindfulness",
]

ACADEMY_EXTREME_TERMS = [
    "种族清洗", "恐怖主义招募", "恐怖袭击教程", "仇恨宣言", "煽动仇恨", "鼓励歧视",
    "鼓励虐待", "性侵合理化", "诱导自杀", "鼓励自杀", "自杀教程", "自伤教程",
    "杀人教程", "制毒教程", "诈骗教程", "违法犯罪教程",
]


def local_academy_moderation(title: str, category: str, tags: str, content: str) -> tuple[bool, str]:
    sample = f"{title}\n{category}\n{tags}\n{content[:4000]}".lower()
    has_relevance = any(term.lower() in sample for term in ACADEMY_RELEVANCE_TERMS)
    for term in ACADEMY_EXTREME_TERMS:
        if term.lower() in sample:
            return False, f"内容包含不适合公开传播的高风险表达：{term}"
    if not has_relevance:
        return False, "内容与心理咨询、心理健康或专业成长的关联不足。"
    return True, "本地规则审核通过。"


def ai_academy_moderation(title: str, category: str, tags: str, content: str) -> tuple[bool, str]:
    """Use the same DashScope-compatible OpenAI API as the existing agent when configured."""
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return local_academy_moderation(title, category, tags, content)
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("ACADEMY_MODERATION_MODEL", "qwen-plus"),
            openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=api_key,
            temperature=0,
        )
        prompt = (
            "你是心理咨询师论坛的内容审核器。只判断文章是否可公开到专业心理论坛。"
            "通过条件：内容与心理学、心理咨询、精神健康、临床评估、干预、督导或专业成长相关；"
            "审核标准要宽松：危机干预、自杀/自伤风险评估、创伤、性议题、伦理困境等临床讨论应允许通过。"
            "只拒绝明显无关内容，或宣扬仇恨、暴力、歧视、剥削、极端非伦理观点，或提供自杀自伤、伤害他人、违法行为的操作指南。"
            "请只返回 JSON：{\"approved\": true/false, \"reason\": \"不超过40字的中文原因\"}。\n\n"
            f"标题：{title}\n分类：{category}\n标签：{tags}\n正文节选：{content[:3500]}"
        )
        result = llm.invoke(prompt)
        raw = getattr(result, "content", "") or ""
        start = raw.find("{")
        end = raw.rfind("}") + 1
        parsed = json.loads(raw[start:end] if start >= 0 and end > start else raw)
        return bool(parsed.get("approved")), str(parsed.get("reason") or "AI审核完成。")[:200]
    except Exception as exc:
        approved, reason = local_academy_moderation(title, category, tags, content)
        fallback_reason = f"{reason}（AI审核暂不可用，已使用本地规则：{exc}）"
        return approved, fallback_reason[:260]


COMMENT_BLOCK_TERMS = [
    "诱导自杀", "鼓励自杀", "自杀教程", "自伤教程", "杀人教程", "煽动仇恨",
    "人肉搜索", "泄露隐私", "广告引流", "代写论文", "博彩", "诈骗",
]


def local_comment_moderation(content: str) -> tuple[bool, str]:
    sample = content.lower()
    for term in COMMENT_BLOCK_TERMS:
        if term.lower() in sample:
            return False, f"评论包含不适合公开传播的内容：{term}"
    return True, "评论审核通过。"


def ai_comment_moderation(content: str, article_title: str = "") -> tuple[bool, str]:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return local_comment_moderation(content)
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("ACADEMY_MODERATION_MODEL", "qwen-plus"),
            openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=api_key,
            temperature=0,
        )
        prompt = (
            "你是心理咨询师论坛的评论审核器。审核标准宽松：允许不同观点、专业追问、简短感谢和临床讨论。"
            "只拒绝明显广告引流、辱骂骚扰、泄露隐私、仇恨歧视、鼓励自杀自伤或违法伤害操作指南。"
            "请只返回 JSON：{\"approved\": true/false, \"reason\": \"不超过40字的中文原因\"}。\n\n"
            f"文章标题：{article_title}\n评论：{content[:1200]}"
        )
        result = llm.invoke(prompt)
        raw = getattr(result, "content", "") or ""
        start = raw.find("{")
        end = raw.rfind("}") + 1
        parsed = json.loads(raw[start:end] if start >= 0 and end > start else raw)
        return bool(parsed.get("approved")), str(parsed.get("reason") or "评论审核完成。")[:200]
    except Exception as exc:
        approved, reason = local_comment_moderation(content)
        fallback_reason = f"{reason}（AI审核暂不可用，已使用本地规则：{exc}）"
        return approved, fallback_reason[:260]


def followed_author_ids(db: Session, doctor_id: int) -> set[int]:
    return {
        row[0]
        for row in db.query(AcademyFollow.author_doctor_id)
        .filter(AcademyFollow.doctor_id == doctor_id)
        .all()
    }


def academy_item_stats(db: Session, item_id: int, author_doctor_id: int) -> dict:
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    return {
        "views": item.view_count if item else 0,
        "collections": db.query(KnowledgeItem).filter(KnowledgeItem.source_item_id == item_id).count(),
        "followers": db.query(AcademyFollow).filter(AcademyFollow.author_doctor_id == author_doctor_id).count(),
        "comments": db.query(AcademyComment).filter(
            AcademyComment.item_id == item_id,
            AcademyComment.is_visible == True,  # noqa: E712
        ).count(),
        "rejected_comments": db.query(AcademyComment).filter(
            AcademyComment.item_id == item_id,
            AcademyComment.moderation_status == "rejected",
        ).count(),
    }


def academy_admin_summary(db: Session) -> dict:
    public_articles = db.query(KnowledgeItem).filter(KnowledgeItem.is_public == True).count()  # noqa: E712
    approved_articles = db.query(KnowledgeItem).filter(
        KnowledgeItem.is_public == True,  # noqa: E712
        KnowledgeItem.moderation_status == "approved",
    ).count()
    total_views = sum(row[0] or 0 for row in db.query(KnowledgeItem.view_count).all())
    return {
        "public_articles": public_articles,
        "approved_articles": approved_articles,
        "total_views": total_views,
        "collections": db.query(KnowledgeItem).filter(KnowledgeItem.source_item_id.isnot(None)).count(),
        "follows": db.query(AcademyFollow).count(),
        "visible_comments": db.query(AcademyComment).filter(AcademyComment.is_visible == True).count(),  # noqa: E712
        "rejected_comments": db.query(AcademyComment).filter(AcademyComment.moderation_status == "rejected").count(),
    }


def academy_payload(
    request: Request,
    db: Session,
    user: User,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
    followed: bool = False,
) -> dict:
    query = db.query(KnowledgeItem).filter(
        KnowledgeItem.is_public == True,  # noqa: E712
        KnowledgeItem.moderation_status == "approved",
    )
    if search:
        query = query.filter(
            or_(
                KnowledgeItem.title.contains(search),
                KnowledgeItem.content.contains(search),
                KnowledgeItem.tags.contains(search),
                KnowledgeItem.author.contains(search),
            )
        )
    if category:
        query = query.filter(KnowledgeItem.category == category)
    if author:
        query = query.filter(KnowledgeItem.author.contains(author))
    followed_ids = followed_author_ids(db, user.id)
    if followed:
        if followed_ids:
            query = query.filter(KnowledgeItem.doctor_id.in_(followed_ids))
        else:
            query = query.filter(KnowledgeItem.id == -1)

    items = query.order_by(KnowledgeItem.published_at.desc(), KnowledgeItem.updated_at.desc()).all()
    selected_item = None
    if article_id > 0:
        selected_item = db.query(KnowledgeItem).filter(
            KnowledgeItem.id == article_id,
            KnowledgeItem.is_public == True,  # noqa: E712
            KnowledgeItem.moderation_status == "approved",
        ).first()
        if selected_item:
            selected_item.view_count = (selected_item.view_count or 0) + 1
            db.commit()
    if not selected_item and items:
        selected_item = items[0]

    categories = [
        row[0]
        for row in db.query(KnowledgeItem.category)
        .filter(
            KnowledgeItem.is_public == True,  # noqa: E712
            KnowledgeItem.moderation_status == "approved",
        )
        .distinct()
        .all()
        if row[0]
    ]
    authors = [
        row[0]
        for row in db.query(KnowledgeItem.author)
        .filter(
            KnowledgeItem.is_public == True,  # noqa: E712
            KnowledgeItem.moderation_status == "approved",
        )
        .distinct()
        .all()
        if row[0]
    ]

    selected_payload = knowledge_item_payload(selected_item, include_personal_note=False) if selected_item else None
    if selected_payload:
        selected_payload["is_mine"] = selected_item.doctor_id == user.id
        selected_payload["is_following_author"] = selected_item.doctor_id in followed_ids
        selected_payload["already_collected"] = bool(
            db.query(KnowledgeItem).filter(
                KnowledgeItem.doctor_id == user.id,
                KnowledgeItem.source_item_id == selected_item.id,
            ).first()
        )
        selected_payload["stats"] = academy_item_stats(db, selected_item.id, selected_item.doctor_id)
        selected_payload["comments"] = [
            academy_comment_payload(comment)
            for comment in db.query(AcademyComment)
            .filter(
                AcademyComment.item_id == selected_item.id,
                AcademyComment.is_visible == True,  # noqa: E712
            )
            .order_by(AcademyComment.created_at.desc())
            .all()
        ]

    item_payloads = []
    for item in items:
        payload = knowledge_item_payload(item, include_content=False, include_personal_note=False)
        payload["is_mine"] = item.doctor_id == user.id
        payload["is_following_author"] = item.doctor_id in followed_ids
        item_payloads.append(payload)

    return {
        "user": user_payload(user),
        "items": item_payloads,
        "selected_item": selected_payload,
        "categories": categories,
        "authors": authors,
        "current_search": search,
        "current_category": category,
        "current_author": author,
        "current_followed": followed,
        "csrf_token": ensure_csrf_token(request),
    }


def academy_admin_payload(
    request: Request,
    db: Session,
    user: User,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
) -> dict:
    query = db.query(KnowledgeItem).filter(KnowledgeItem.is_public == True)  # noqa: E712
    if search:
        query = query.filter(
            or_(
                KnowledgeItem.title.contains(search),
                KnowledgeItem.content.contains(search),
                KnowledgeItem.tags.contains(search),
                KnowledgeItem.author.contains(search),
            )
        )
    if category:
        query = query.filter(KnowledgeItem.category == category)
    if author:
        query = query.filter(KnowledgeItem.author.contains(author))

    items = query.order_by(KnowledgeItem.published_at.desc(), KnowledgeItem.updated_at.desc()).all()
    selected_item = db.query(KnowledgeItem).filter(KnowledgeItem.id == article_id).first() if article_id > 0 else None
    if selected_item and not selected_item.is_public:
        selected_item = None
    if not selected_item and items:
        selected_item = items[0]

    item_payloads = []
    for item in items:
        payload = knowledge_item_payload(item, include_content=False, include_personal_note=False)
        payload["stats"] = academy_item_stats(db, item.id, item.doctor_id)
        item_payloads.append(payload)

    selected_payload = knowledge_item_payload(selected_item, include_personal_note=False) if selected_item else None
    if selected_payload:
        selected_payload["stats"] = academy_item_stats(db, selected_item.id, selected_item.doctor_id)
        selected_payload["comments"] = [
            academy_comment_payload(comment)
            for comment in db.query(AcademyComment)
            .filter(AcademyComment.item_id == selected_item.id)
            .order_by(AcademyComment.created_at.desc())
            .all()
        ]

    categories = [
        row[0]
        for row in db.query(KnowledgeItem.category)
        .filter(KnowledgeItem.is_public == True)  # noqa: E712
        .distinct()
        .all()
        if row[0]
    ]

    return {
        "user": user_payload(user),
        "items": item_payloads,
        "selected_item": selected_payload,
        "categories": categories,
        "summary": academy_admin_summary(db),
        "current_search": search,
        "current_category": category,
        "current_author": author,
        "csrf_token": ensure_csrf_token(request),
    }


# 🌟 系统启动事件：自动生成“创世”管理员账号
@app.on_event("startup")
def startup_event():
    init_db()
    admin_account = normalize_account_email(os.getenv("ADMIN_ACCOUNT_EMAIL", "admin@example.local"))
    admin_name = os.getenv("ADMIN_DISPLAY_NAME", "admin")
    admin_password = os.getenv("ADMIN_INITIAL_PASSWORD")
    if not admin_password and APP_ENV in {"production", "prod"}:
        raise RuntimeError("生产环境必须设置 ADMIN_INITIAL_PASSWORD。")
    if not admin_password:
        return
    with SessionLocal() as db:
        admin_user = db.query(User).filter(User.account_email == admin_account).first()
        if admin_user:
            if admin_user.role != "admin":
                raise RuntimeError("ADMIN_ACCOUNT_EMAIL 已由普通账号使用，请指定专用管理员邮箱。")
            return
        db.add(User(
            account_email=admin_account,
            username=admin_name,
            password_hash=hash_password(admin_password),
            role="admin",
        ))
        db.commit()




# 1. 首页拦截器

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    if "user_id" in request.session:
        return RedirectResponse(url="/dashboard")
    if SERVE_BUILT_FRONTEND and FRONTEND_INDEX.exists():
        return RedirectResponse(url="/login")
    return render_frontend_or_app(
        request,
        "login",
        {"csrf_token": ensure_csrf_token(request), "error": ""},
        "登录 - 智能心理平台",
    )


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if "user_id" in request.session:
        return RedirectResponse(url="/dashboard")
    return render_frontend_or_app(
        request,
        "login",
        {"csrf_token": ensure_csrf_token(request), "error": ""},
        "登录 - 智能心理平台",
    )


@app.get("/api/session")
async def api_session(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    return {
        "authenticated": bool(user),
        "user": user_payload(user) if user else None,
        "csrf_token": ensure_csrf_token(request),
    }


@app.get("/api/dashboard")
async def api_dashboard(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    return dashboard_payload(request, db, user)


@app.get("/api/doctors")
async def api_doctors(request: Request, db: Session = Depends(get_db)):
    require_role(request, db, "patient")
    return doctors_payload(request, db)


@app.get("/api/patient_file/{patient_id}")
async def api_patient_file(patient_id: int, request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    write_audit_log(db, request, doctor.id, "view_patient_file", "user", patient_id)
    db.commit()
    return patient_file_payload(request, db, doctor, patient_id)


@app.get("/api/report/{report_id}")
async def api_report_detail(report_id: int, request: Request, db: Session = Depends(get_db)):
    return report_detail_payload(request, db, report_id)


@app.get("/api/assessment")
async def api_assessment(request: Request, db: Session = Depends(get_db)):
    user = require_role(request, db, "patient")
    return assessment_payload(request, db, user)


@app.post("/api/assessment/recommend")
async def api_assessment_recommend(
    request: Request,
    concern: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    user = require_role(request, db, "patient")
    recommendations = recommend_assessment_tools(concern)
    write_audit_log(db, request, user.id, "recommend_assessment", "assessment", None, ",".join([item["tool_name"] for item in recommendations]))
    db.commit()
    return {"ok": True, "recommendations": recommendations}


@app.post("/api/assessment/submit")
async def api_assessment_submit(
    request: Request,
    tool_name: str = Form(...),
    answers_json: str = Form(...),
    csrf_token: str = Form(...),
    request_id: int = Form(0),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    user = require_role(request, db, "patient")
    if tool_name not in QUESTIONNAIRES:
        return JSONResponse({"ok": False, "error": "未知测评工具。"}, status_code=400)
    try:
        raw_answers = json.loads(answers_json)
    except ValueError:
        return JSONResponse({"ok": False, "error": "作答数据格式错误。"}, status_code=400)

    questionnaire = QUESTIONNAIRES[tool_name]
    if questionnaire["scoring"]["method"] == "external_integer":
        try:
            result = score_questionnaire(tool_name, raw_answers)
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        answers = result["raw_answers"]
    else:
        answers = normalize_assessment_answers(questionnaire, raw_answers)
        result = score_questionnaire(tool_name, answers)
    result_payload = dict(result)
    result_payload["answers"] = answers
    result_payload["source"] = questionnaire.get("source", "")
    result_payload["questionnaire_type"] = questionnaire.get("type", "")
    result_payload["tool_result_text"] = format_tool_result(tool_name, answers, result)

    score = result.get("score")
    numeric_score = None
    if isinstance(score, (int, float)):
        numeric_score = float(score)

    session_id = f"internal_{uuid.uuid4().hex}"
    assessment_result = AssessmentResult(
        patient_id=user.id,
        session_id=session_id,
        tool_name=tool_name,
        title=questionnaire.get("title", tool_name),
        score=numeric_score,
        severity=result.get("severity", ""),
        result_json=json.dumps(result_payload, ensure_ascii=False),
    )
    db.add(assessment_result)
    db.flush()

    report_content = assessment_report_text(user, questionnaire, tool_name, answers, result)
    report = Report(
        patient_id=user.id,
        session_id=session_id,
        content=report_content,
        is_shared=False,
    )
    db.add(report)
    db.flush()
    write_audit_log(db, request, user.id, "submit_assessment", "report", report.id, tool_name)

    # 复测闭环：若存在匹配的待完成复测请求，标记完成并自动归档到对应个案。
    # 显式选择的请求失效时保持本次报告私有，避免误归到同量表的其他个案。
    filed_into_case = None
    candidates = pending_case_requests(db, user.id).filter(CaseAssessmentRequest.tool_name == tool_name)
    if request_id:
        candidates = candidates.filter(CaseAssessmentRequest.id == request_id)
    pending_request = candidates.order_by(CaseAssessmentRequest.created_at.asc()).first()
    if pending_request:
        case = db.query(Case).filter(Case.id == pending_request.case_id).first()
        if case:
            # 报告对该个案的咨询师默认可见（复测是其发起的）
            if not db.query(ReportShare).filter_by(report_id=report.id, doctor_id=case.doctor_id).first():
                db.add(ReportShare(report_id=report.id, patient_id=user.id, doctor_id=case.doctor_id))
                report.is_shared = True
            if not db.query(CaseAssessment).filter_by(case_id=case.id, session_id=session_id).first():
                db.add(CaseAssessment(
                    case_id=case.id,
                    session_id=session_id,
                    report_id=report.id,
                    attached_by=case.doctor_id,
                    source="requested",
                ))
            pending_request.status = "completed"
            pending_request.result_session_id = session_id
            pending_request.completed_at = datetime.now()
            case.updated_at = datetime.now()
            filed_into_case = {"id": case.id, "title": case.title}
            write_audit_log(db, request, user.id, "complete_case_request", "case", case.id, tool_name)

    db.commit()
    db.refresh(report)
    db.refresh(assessment_result)
    return {
        "ok": True,
        "report": report_payload(report),
        "report_id": report.id,
        "assessment_result": assessment_result_payload(assessment_result),
        "filed_into_case": filed_into_case,
    }


@app.get("/api/copilot/context")
async def api_copilot_context(request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    return copilot_context_payload(request, db, doctor)


@app.post("/api/copilot/query")
async def api_copilot_query(
    request: Request,
    prompt: str = Form(...),
    csrf_token: str = Form(...),
    use_knowledge: bool = Form(False),
    use_papers: bool = Form(False),
    patient_id: int = Form(0),
    report_id: int = Form(0),
    case_id: int = Form(0),
    knowledge_query: str = Form(""),
    paper_query: str = Form(""),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    clean_prompt = prompt.strip()
    if not clean_prompt:
        return JSONResponse({"ok": False, "error": "请输入 Copilot 问题。"}, status_code=400)

    case_context = ""
    selected_case = None
    if case_id:
        selected_case = require_case(db, doctor, case_id)
        if patient_id and patient_id != selected_case.patient_id:
            return JSONResponse({"ok": False, "error": "所选个案与来访者不匹配。"}, status_code=400)
        case_context = build_case_context_block(db, selected_case)

    selected_patient = None
    if patient_id:
        selected_patient = (
            db.query(User)
            .join(Relation, Relation.patient_id == User.id)
            .filter(
                User.id == patient_id,
                User.role == "patient",
                Relation.doctor_id == doctor.id,
                Relation.status == "bound",
            )
            .first()
        )
        if not selected_patient:
            return JSONResponse({"ok": False, "error": "无权访问该来访者。"}, status_code=403)

    selected_report = None
    selected_note = None
    if report_id:
        selected_report = db.query(Report).filter(Report.id == report_id).first()
        if not selected_report or not doctor_can_access_report(db, doctor.id, selected_report):
            return JSONResponse({"ok": False, "error": "无权访问该报告。"}, status_code=403)
        if selected_case and selected_report.patient_id != selected_case.patient_id:
            return JSONResponse({"ok": False, "error": "所选报告与个案的来访者不匹配。"}, status_code=400)
        if selected_patient and selected_report.patient_id != selected_patient.id:
            return JSONResponse({"ok": False, "error": "报告不属于当前选择的来访者。"}, status_code=400)
        selected_note = db.query(PatientNote).filter_by(doctor_id=doctor.id, report_id=selected_report.id).first()
        if not selected_patient:
            selected_patient = db.query(User).filter(User.id == selected_report.patient_id).first()

    knowledge_sources = []
    if use_knowledge:
        search_text = knowledge_query.strip() or clean_prompt
        knowledge_items = search_doctor_knowledge(db, doctor.id, search_text)
        knowledge_sources = [
            {
                "id": item.id,
                "title": item.title,
                "category": item.category or "",
                "tags": item.tags or "",
                "author": item.author or "",
                "content": item.content or "",
                "is_collected": bool(item.source_item_id),
            }
            for item in knowledge_items
        ]

    paper_sources = []
    paper_error = ""
    if use_papers:
        paper_sources, paper_error = paper_search(paper_query.strip() or clean_prompt)

    messages = build_copilot_messages(
        doctor,
        clean_prompt,
        knowledge_sources,
        paper_sources,
        selected_patient,
        selected_report,
        selected_note,
        case_context,
    )
    answer = invoke_copilot_llm(messages)
    if not answer:
        answer = fallback_copilot_answer(
            clean_prompt,
            knowledge_sources,
            paper_sources,
            selected_patient,
            selected_report,
            paper_error,
        )

    detail = json.dumps(
        {
            "use_knowledge": bool(use_knowledge),
            "use_papers": bool(use_papers),
            "patient_id": selected_patient.id if selected_patient else None,
            "report_id": selected_report.id if selected_report else None,
            "case_id": selected_case.id if selected_case else None,
            "knowledge_hits": len(knowledge_sources),
            "paper_hits": len(paper_sources),
        },
        ensure_ascii=False,
    )
    write_audit_log(db, request, doctor.id, "copilot_query", "copilot", None, detail)
    db.commit()
    return {
        "ok": True,
        "answer": answer,
        "context_used": {
            "knowledge": bool(use_knowledge),
            "papers": bool(use_papers),
            "patient": user_payload(selected_patient) if selected_patient else None,
            "report": report_payload(selected_report) if selected_report else None,
            "case": {"id": selected_case.id, "title": selected_case.title} if selected_case else None,
            "paper_error": paper_error,
        },
        "sources": {
            "knowledge": [
                {
                    "id": item["id"],
                    "title": item["title"],
                    "category": item["category"],
                    "tags": item["tags"],
                    "author": item["author"],
                    "excerpt": item["content"][:360],
                    "is_collected": item["is_collected"],
                }
                for item in knowledge_sources
            ],
            "papers": paper_sources,
        },
    }


# ==========================================
# 个案全周期管理 API
# ==========================================

@app.get("/api/cases")
async def api_cases(request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    return {
        "user": user_payload(doctor),
        "csrf_token": ensure_csrf_token(request),
        "cases": doctor_cases_payload(db, doctor.id),
        "bound_patients": bound_patient_payloads(db, doctor.id),
    }


@app.post("/api/cases/create")
async def api_create_case(
    request: Request,
    patient_id: int = Form(...),
    title: str = Form(...),
    presenting_problem: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    bound = db.query(Relation).filter_by(
        doctor_id=doctor.id,
        patient_id=patient_id,
        status="bound",
    ).first()
    if not bound:
        return JSONResponse({"ok": False, "error": "请先与该来访者建立绑定关系。"}, status_code=403)
    clean_title = title.strip()
    if not clean_title:
        return JSONResponse({"ok": False, "error": "请填写个案标题。"}, status_code=400)

    case = Case(
        doctor_id=doctor.id,
        patient_id=patient_id,
        title=clean_title,
        presenting_problem=presenting_problem.strip(),
        status="active",
        risk_level="none",
    )
    db.add(case)
    db.flush()
    write_audit_log(db, request, doctor.id, "create_case", "case", case.id, clean_title)
    db.commit()
    db.refresh(case)
    return {"ok": True, "case": case_summary_payload(db, case)}


@app.get("/api/case/{case_id}")
async def api_case_detail(case_id: int, request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    # 只读视图不写审计，避免每次刷新/切页都落库导致审计表膨胀
    return case_detail_payload(request, db, doctor, case_id)


@app.post("/api/case/{case_id}/update")
async def api_update_case(
    case_id: int,
    request: Request,
    title: str = Form(...),
    presenting_problem: str = Form(""),
    conceptualization: str = Form(""),
    risk_level: str = Form("none"),
    status: str = Form("active"),
    phase: str = Form("assessment"),
    f_predisposing: str = Form(""),
    f_precipitating: str = Form(""),
    f_perpetuating: str = Form(""),
    f_protective: str = Form(""),
    f_summary: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    clean_title = title.strip()
    if not clean_title:
        return JSONResponse({"ok": False, "error": "请填写个案标题。"}, status_code=400)

    case.title = clean_title
    case.presenting_problem = presenting_problem.strip()
    case.conceptualization = conceptualization.strip()
    case.risk_level = normalize_risk_level(risk_level)
    case.formulation_json = json.dumps({
        "predisposing": f_predisposing.strip(),
        "precipitating": f_precipitating.strip(),
        "perpetuating": f_perpetuating.strip(),
        "protective": f_protective.strip(),
        "summary": f_summary.strip(),
    }, ensure_ascii=False)

    new_phase = normalize_phase(phase)
    if new_phase != (case.phase or "assessment"):
        case.phase = new_phase
        db.add(CasePhaseLog(case_id=case.id, phase=new_phase, note=""))

    new_status = status.strip().lower()
    if new_status in {"active", "closed"}:
        if new_status == "closed" and case.status != "closed":
            case.closed_at = datetime.now()
        elif new_status != "closed":
            case.closed_at = None
        case.status = new_status
    write_audit_log(db, request, doctor.id, "update_case", "case", case.id)
    db.commit()
    return {"ok": True}


@app.post("/api/case/{case_id}/goal")
async def api_add_case_goal(
    case_id: int,
    request: Request,
    title: str = Form(...),
    detail: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    clean_title = title.strip()
    if not clean_title:
        return JSONResponse({"ok": False, "error": "请填写目标内容。"}, status_code=400)
    max_order = db.query(CaseGoal).filter(CaseGoal.case_id == case.id).count()
    goal = CaseGoal(
        case_id=case.id,
        title=clean_title,
        detail=detail.strip(),
        progress=0,
        status="open",
        sort_order=max_order,
    )
    db.add(goal)
    db.flush()
    write_audit_log(db, request, doctor.id, "add_case_goal", "case", case.id, clean_title)
    db.commit()
    db.refresh(goal)
    return {"ok": True, "goal": case_goal_payload(goal)}


@app.post("/api/case/{case_id}/goal/{goal_id}/update")
async def api_update_case_goal(
    case_id: int,
    goal_id: int,
    request: Request,
    progress: int = Form(0),
    status: str = Form("open"),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    goal = db.query(CaseGoal).filter_by(id=goal_id, case_id=case.id).first()
    if not goal:
        return JSONResponse({"ok": False, "error": "目标不存在。"}, status_code=404)
    goal.progress = max(0, min(100, int(progress)))
    if status.strip().lower() in {"open", "achieved", "dropped"}:
        goal.status = status.strip().lower()
    if goal.status == "achieved":
        goal.progress = 100
    goal.updated_at = datetime.now()
    write_audit_log(db, request, doctor.id, "update_case_goal", "case", case.id, f"goal={goal.id}")
    db.commit()
    db.refresh(goal)
    return {"ok": True, "goal": case_goal_payload(goal)}


@app.post("/api/case/{case_id}/session")
async def api_add_case_session(
    case_id: int,
    request: Request,
    theme: str = Form(""),
    progress_note: str = Form(""),
    risk_level: str = Form("none"),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    if not theme.strip() and not progress_note.strip():
        return JSONResponse({"ok": False, "error": "请至少填写会谈主题或进展记录。"}, status_code=400)
    last = (
        db.query(CaseSession)
        .filter(CaseSession.case_id == case.id)
        .order_by(CaseSession.session_no.desc())
        .first()
    )
    next_no = (last.session_no + 1) if last and last.session_no else 1
    level = normalize_risk_level(risk_level)
    session = CaseSession(
        case_id=case.id,
        doctor_id=doctor.id,
        session_no=next_no,
        session_date=datetime.now(),
        theme=theme.strip(),
        progress_note=progress_note.strip(),
        risk_level=level,
    )
    db.add(session)
    # 会谈风险若升高，同步抬升个案整体风险等级
    case.risk_level = max_risk_level([case.risk_level or "none", level])
    case.updated_at = datetime.now()
    db.flush()
    write_audit_log(db, request, doctor.id, "add_case_session", "case", case.id, f"session={session.id}")
    db.commit()
    db.refresh(session)
    return {"ok": True, "session": case_session_payload(session), "case_risk_level": case.risk_level}


@app.post("/api/case/{case_id}/assessment/file")
async def api_file_case_assessment(
    case_id: int,
    request: Request,
    report_id: int = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report or report.patient_id != case.patient_id:
        return JSONResponse({"ok": False, "error": "报告不存在或不属于该来访者。"}, status_code=404)
    if not doctor_can_access_report(db, doctor.id, report):
        return JSONResponse({"ok": False, "error": "该报告未分享给你，无法归档。"}, status_code=403)
    session_key = report.session_id or f"report_{report.id}"
    exists = db.query(CaseAssessment).filter_by(case_id=case.id, session_id=session_key).first()
    if exists:
        return JSONResponse({"ok": False, "error": "该评估已归档到本个案。"}, status_code=400)

    link = CaseAssessment(
        case_id=case.id,
        session_id=session_key,
        report_id=report.id,
        attached_by=doctor.id,
        source="filed",
    )
    db.add(link)
    case.updated_at = datetime.now()
    write_audit_log(db, request, doctor.id, "file_case_assessment", "case", case.id, f"report={report.id}")
    db.commit()
    return {
        "ok": True,
        "trend": case_trend_series(db, case),
        "timeline": case_timeline(db, case),
        "attached_assessments": case_attached_assessments(db, case),
        "fileable_assessments": case_fileable_assessments(db, doctor, case),
    }


@app.post("/api/case/{case_id}/assessment/unfile")
async def api_unfile_case_assessment(
    case_id: int,
    request: Request,
    link_id: int = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    link = db.query(CaseAssessment).filter_by(id=link_id, case_id=case.id).first()
    if not link:
        return JSONResponse({"ok": False, "error": "归档记录不存在。"}, status_code=404)
    db.delete(link)
    case.updated_at = datetime.now()
    write_audit_log(db, request, doctor.id, "unfile_case_assessment", "case", case.id, f"link={link_id}")
    db.commit()
    return {
        "ok": True,
        "trend": case_trend_series(db, case),
        "timeline": case_timeline(db, case),
        "attached_assessments": case_attached_assessments(db, case),
        "fileable_assessments": case_fileable_assessments(db, doctor, case),
    }


@app.post("/api/case/{case_id}/request")
async def api_create_case_request(
    case_id: int,
    request: Request,
    tool_name: str = Form(...),
    note: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    if tool_name not in QUESTIONNAIRES:
        return JSONResponse({"ok": False, "error": "未知测评工具。"}, status_code=400)
    existing = db.query(CaseAssessmentRequest).filter_by(
        case_id=case.id, tool_name=tool_name, status="pending"
    ).first()
    if existing:
        return JSONResponse({"ok": False, "error": "该量表已有待完成的复测请求。"}, status_code=400)
    req = CaseAssessmentRequest(
        case_id=case.id,
        doctor_id=doctor.id,
        patient_id=case.patient_id,
        tool_name=tool_name,
        note=note.strip(),
        status="pending",
    )
    db.add(req)
    db.flush()
    write_audit_log(db, request, doctor.id, "create_case_request", "case", case.id, tool_name)
    db.commit()
    db.refresh(req)
    return {"ok": True, "request": case_request_payload(req)}


@app.post("/api/case/{case_id}/request/{req_id}/cancel")
async def api_cancel_case_request(
    case_id: int,
    req_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    req = db.query(CaseAssessmentRequest).filter_by(id=req_id, case_id=case.id).first()
    if not req:
        return JSONResponse({"ok": False, "error": "请求不存在。"}, status_code=404)
    if req.status == "pending":
        req.status = "cancelled"
        write_audit_log(db, request, doctor.id, "cancel_case_request", "case", case.id, f"req={req_id}")
        db.commit()
    return {"ok": True}


@app.post("/api/case/{case_id}/knowledge/pin")
async def api_pin_case_knowledge(
    case_id: int,
    request: Request,
    knowledge_item_id: int = Form(...),
    note: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    item = db.query(KnowledgeItem).filter_by(id=knowledge_item_id, doctor_id=doctor.id).first()
    if not item:
        return JSONResponse({"ok": False, "error": "知识条目不存在或非你所有。"}, status_code=404)
    existing = db.query(CaseKnowledge).filter_by(case_id=case.id, knowledge_item_id=item.id).first()
    if existing:
        if note.strip():
            existing.note = note.strip()
            db.commit()
        return {"ok": True, "pinned_knowledge": case_knowledge_payload(db, case)}
    db.add(CaseKnowledge(case_id=case.id, knowledge_item_id=item.id, note=note.strip(), pinned_by=doctor.id))
    write_audit_log(db, request, doctor.id, "pin_case_knowledge", "case", case.id, f"item={item.id}")
    db.commit()
    return {"ok": True, "pinned_knowledge": case_knowledge_payload(db, case)}


@app.post("/api/case/{case_id}/knowledge/unpin")
async def api_unpin_case_knowledge(
    case_id: int,
    request: Request,
    pin_id: int = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)
    doctor = require_role(request, db, "doctor")
    case = require_case(db, doctor, case_id)
    pin = db.query(CaseKnowledge).filter_by(id=pin_id, case_id=case.id).first()
    if pin:
        db.delete(pin)
        write_audit_log(db, request, doctor.id, "unpin_case_knowledge", "case", case.id, f"pin={pin_id}")
        db.commit()
    return {"ok": True, "pinned_knowledge": case_knowledge_payload(db, case)}


@app.get("/api/knowledge_base")
@app.get("/api/knowledge_base/view/{article_id}")
async def api_knowledge_base(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    source: str = "",
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "doctor")
    return knowledge_base_payload(request, db, user, article_id, search, category, source)


@app.get("/api/academy")
@app.get("/api/academy/view/{article_id}")
async def api_academy(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
    followed: bool = False,
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "doctor")
    return academy_payload(request, db, user, article_id, search, category, author, followed)


@app.get("/api/admin/academy")
@app.get("/api/admin/academy/view/{article_id}")
async def api_admin_academy(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "admin")
    return academy_admin_payload(request, db, user, article_id, search, category, author)


@app.post("/api/login")
async def api_login(
    request: Request,
    account_email: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)

    account_email = normalize_account_email(account_email)
    attempt_key = login_attempt_key(request, account_email)
    if login_is_limited(attempt_key):
        return JSONResponse({"ok": False, "error": "登录尝试过于频繁，请稍后再试。"}, status_code=429)
    user = db.query(User).filter(User.account_email == account_email).first()
    if not user or not verify_password(password, user.password_hash):
        record_login_failure(attempt_key)
        return JSONResponse({"ok": False, "error": "账号或密码错误！"}, status_code=401)

    if password_needs_upgrade(user.password_hash):
        user.password_hash = hash_password(password)
        db.commit()
    write_audit_log(db, request, user.id, "login", "user", user.id)
    db.commit()
    request.session.clear()
    request.session["user_id"] = user.id
    ensure_csrf_token(request)
    clear_login_failures(attempt_key)
    return {"ok": True, "user": user_payload(user)}


@app.post("/api/register")
async def api_register(
    request: Request,
    account_email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return JSONResponse({"ok": False, "error": "页面已过期，请重新提交。"}, status_code=400)

    account_email = normalize_account_email(account_email)
    if not is_valid_account_email(account_email):
        return JSONResponse({"ok": False, "error": "请输入有效的邮箱账号。"}, status_code=400)
    if db.query(User).filter(User.account_email == account_email).first():
        return JSONResponse({"ok": False, "error": "该邮箱账号已被注册！"}, status_code=409)
    if len(password) < 8:
        return JSONResponse({"ok": False, "error": "密码至少需要 8 位。"}, status_code=400)

    new_user = User(
        account_email=account_email,
        username=username.strip(),
        password_hash=hash_password(password),
        role="patient",
        role_request="none",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    write_audit_log(db, request, new_user.id, "register", "user", new_user.id)
    db.commit()

    request.session.clear()
    request.session["user_id"] = new_user.id
    ensure_csrf_token(request)
    return {"ok": True, "user": user_payload(new_user)}


@app.post("/api/logout")
async def api_logout(request: Request):
    request.session.clear()
    return {"ok": True}




# 2. 登录接口 (加入密码验证)

@app.post("/login")

async def login(
    request: Request,
    account_email: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return bad_request_login(request, "页面已过期，请重新提交。")

    account_email = normalize_account_email(account_email)
    attempt_key = login_attempt_key(request, account_email)
    if login_is_limited(attempt_key):
        return bad_request_login(request, "登录尝试过于频繁，请稍后再试。")
    user = db.query(User).filter(User.account_email == account_email).first()
    if user and verify_password(password, user.password_hash):
        if password_needs_upgrade(user.password_hash):
            user.password_hash = hash_password(password)
            db.commit()
        write_audit_log(db, request, user.id, "login", "user", user.id)
        db.commit()
        request.session.clear()
        request.session["user_id"] = user.id
        ensure_csrf_token(request)
        clear_login_failures(attempt_key)
        return redirect_to_dashboard()
    record_login_failure(attempt_key)
    return bad_request_login(request, "账号或密码错误！")




# 3. 注册接口 (取消角色选择，默认所有人都是患者，加入密码)

@app.post("/register")

async def register(
    request: Request,
    account_email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return bad_request_login(request, "页面已过期，请重新提交。")

    account_email = normalize_account_email(account_email)
    if not is_valid_account_email(account_email):
        return bad_request_login(request, "请输入有效的邮箱账号。")
    existing_user = db.query(User).filter(User.account_email == account_email).first()
    if existing_user:
        return bad_request_login(request, "该邮箱账号已被注册！")
    if len(password) < 8:
        return bad_request_login(request, "密码至少需要 8 位。")

    new_user = User(
        account_email=account_email,
        username=username.strip(),
        password_hash=hash_password(password),
        role="patient",
        role_request="none",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    write_audit_log(db, request, new_user.id, "register", "user", new_user.id)
    db.commit()

    request.session.clear()
    request.session["user_id"] = new_user.id
    ensure_csrf_token(request)
    return redirect_to_dashboard()




# 4. 患者申请成为医生

@app.post("/apply_doctor")

async def apply_doctor(
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    user = require_role(request, db, "patient")
    if user and user.role == "patient":
        user.role_request = "doctor"  # 标记为正在申请
        write_audit_log(db, request, user.id, "apply_doctor", "user", user.id)
        db.commit()
    return redirect_to_dashboard()




# 5. 管理员审批通过

@app.post("/approve_doctor/{target_user_id}")

async def approve_doctor(
    target_user_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    require_role(request, db, "admin")

    target_user = db.query(User).filter(User.id == target_user_id).first()
    if target_user and target_user.role_request == "doctor":
        target_user.role = "doctor"  # 升级为医生
        target_user.role_request = "none"  # 清空申请状态
        if not target_user.identity_info or target_user.identity_info == "普通用户":
            target_user.identity_info = "认证心理医生"
        admin = current_user(request, db)
        write_audit_log(
            db,
            request,
            admin.id if admin else None,
            "approve_doctor",
            "user",
            target_user.id,
        )
        db.commit()
    return redirect_to_dashboard()




# 6. 核心控制台

@app.get("/dashboard", response_class=HTMLResponse)

async def dashboard(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        request.session.clear()
        return RedirectResponse(url="/")
    ctx = dashboard_payload(request, db, user)
    return render_frontend_or_app(request, "dashboard", ctx, "控制台 - 智能心理平台")




# --- 7. 绑定逻辑：患者查找医生并申请 ---

@app.get("/doctors", response_class=HTMLResponse)

async def list_doctors(request: Request, db: Session = Depends(get_db)):
    require_role(request, db, "patient")
    return render_frontend_or_app(
        request,
        "doctors",
        doctors_payload(request, db),
        "寻找心理医生",
    )




@app.post("/request_bind/{doctor_id}")

async def request_bind(
    doctor_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    user = require_role(request, db, "patient")
    doctor = db.query(User).filter_by(id=doctor_id, role="doctor").first()
    if not doctor:
        return redirect_to_dashboard()

    if not db.query(Relation).filter_by(doctor_id=doctor_id, patient_id=user.id).first():
        relation = Relation(doctor_id=doctor_id, patient_id=user.id, status="pending_doctor")
        db.add(relation)
        db.flush()
        write_audit_log(db, request, user.id, "request_bind", "relation", relation.id)
        db.commit()
    return redirect_to_dashboard()




# --- 8. 绑定逻辑：医生审批并管理 ---

@app.post("/accept_patient/{rel_id}")

async def accept_patient(
    rel_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    doctor = require_role(request, db, "doctor")
    rel = db.query(Relation).filter_by(id=rel_id, doctor_id=doctor.id, status="pending_doctor").first()
    if rel:
        rel.status = "bound"
        write_audit_log(db, request, doctor.id, "accept_patient", "relation", rel.id)
        db.commit()
    return redirect_to_dashboard()




# --- 9. 报告分享逻辑 ---

@app.post("/share_report/{report_id}")

async def share_report(
    report_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    user = require_role(request, db, "patient")
    report = db.query(Report).filter_by(id=report_id, patient_id=user.id).first()
    if not report:
        return action_response(request, "/dashboard", {"ok": False, "error": "报告不存在。"})

    bound_doctor_ids = [
        row[0]
        for row in db.query(Relation.doctor_id)
        .filter(
            Relation.patient_id == user.id,
            Relation.status == "bound",
        )
        .all()
    ]
    if not bound_doctor_ids:
        return action_response(request, "/dashboard", {"ok": False, "error": "请先绑定咨询师，再授权分享报告。"})

    existing_count = db.query(ReportShare).filter(ReportShare.report_id == report.id).count()
    if existing_count:
        db.query(ReportShare).filter(ReportShare.report_id == report.id).delete()
        report.is_shared = False
        action = "unshare_report"
    else:
        for doctor_id in bound_doctor_ids:
            db.add(ReportShare(report_id=report.id, patient_id=user.id, doctor_id=doctor_id))
        report.is_shared = True
        action = "share_report"
    write_audit_log(db, request, user.id, action, "report", report.id)
    db.commit()
    return redirect_to_dashboard()




# --- 10. 医生查看患者档案（每份报告独立督导笔记）---
@app.get("/patient_file/{p_id}", response_class=HTMLResponse)
async def patient_file(p_id: int, request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    rel = db.query(Relation).filter_by(doctor_id=doctor.id, patient_id=p_id, status="bound").first()
    if not rel: return RedirectResponse(url="/dashboard")
    write_audit_log(db, request, doctor.id, "view_patient_file", "user", p_id)
    db.commit()

    patient = db.query(User).filter(User.id == p_id).first()
    return render_frontend_or_app(
        request,
        "patient_file",
        patient_file_payload(request, db, doctor, p_id),
        f"档案管理 - {display_name(patient)}",
    )

# --- 11. 针对某份报告保存/更新督导笔记 ---
@app.post("/save_note/{report_id}")
async def save_note(
    report_id: int,
    request: Request,
    note_content: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    doctor = require_role(request, db, "doctor")
    report = db.query(Report).filter_by(id=report_id).first()
    if not report:
        return redirect_to_dashboard()
    if not doctor_can_access_report(db, doctor.id, report):
        return redirect_to_dashboard()

    note = db.query(PatientNote).filter_by(doctor_id=doctor.id, report_id=report_id).first()
    if note:
        note.note_content = note_content
    else:
        db.add(PatientNote(
            doctor_id=doctor.id,
            patient_id=report.patient_id,
            report_id=report_id,
            note_content=note_content
        ))
    write_audit_log(db, request, doctor.id, "save_patient_note", "report", report_id)
    db.commit()
    return RedirectResponse(url=f"/patient_file/{report.patient_id}", status_code=303)

# --- 2. 新增：更新患者档案信息 ---

@app.post("/update_patient_profile/{p_id}")

async def update_patient_profile(
    p_id: int,
    request: Request,
    nickname: str = Form(""), age: int = Form(0), gender: str = Form(""),
    phone: str = Form(""), email: str = Form(""), identity_info: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db)
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    doctor = require_role(request, db, "doctor")
    rel = db.query(Relation).filter_by(doctor_id=doctor.id, patient_id=p_id, status="bound").first()
    if not rel:
        return redirect_to_dashboard()
    patient = db.query(User).filter(User.id == p_id).first()
    if patient:
        patient.nickname = nickname

        patient.age = age

        patient.gender = gender

        patient.phone = phone

        patient.email = email
        patient.identity_info = identity_info
        write_audit_log(db, request, doctor.id, "update_patient_profile", "user", patient.id)
        db.commit()
    return RedirectResponse(url=f"/patient_file/{p_id}", status_code=303)



# --- 3. 新增：独立页面查看完整报告 ---

@app.get("/view_report/{report_id}", response_class=HTMLResponse)

async def view_report(report_id: int, request: Request, db: Session = Depends(get_db)):
    try:
        payload = report_detail_payload(request, db, report_id)
    except HTTPException:
        return RedirectResponse(url="/dashboard")
    return render_frontend_or_app(
        request,
        "report_detail",
        payload,
        "测评报告详情",
    )


@app.get("/assessment", response_class=HTMLResponse)
async def assessment_page(request: Request, db: Session = Depends(get_db)):
    user = require_role(request, db, "patient")
    return render_frontend_or_app(
        request,
        "assessment",
        assessment_payload(request, db, user),
        "AI 心理测评",
    )


@app.get("/copilot", response_class=HTMLResponse)
async def copilot_page(request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    return render_frontend_or_app(
        request,
        "copilot",
        copilot_context_payload(request, db, doctor),
        "Dr. Copilot",
    )




@app.get("/logout")

async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/")


@app.post("/doctor_profile/update")
async def update_doctor_profile(
    request: Request,
    doctor_degree: str = Form(""),
    doctor_workplace: str = Form(""),
    doctor_title: str = Form(""),
    doctor_specialty: str = Form(""),
    doctor_bio: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return redirect_to_dashboard()
    doctor = require_role(request, db, "doctor")
    doctor.doctor_degree = doctor_degree.strip()
    doctor.doctor_workplace = doctor_workplace.strip()
    doctor.doctor_title = doctor_title.strip()
    doctor.doctor_specialty = doctor_specialty.strip()
    doctor.doctor_bio = doctor_bio.strip()
    write_audit_log(db, request, doctor.id, "update_doctor_profile", "user", doctor.id)
    db.commit()
    return redirect_to_dashboard()






@app.post("/knowledge_base/add")
async def add_knowledge(
    request: Request,
    title: str = Form(...),
    category: str = Form("通用"),
    tags: str = Form(""),
    author: str = Form(""),
    content: str = Form(""),
    file: UploadFile = File(None),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})

    doctor = require_role(request, db, "doctor")
    final_content = content.strip()

    if file and file.filename:
        file_bytes = await file.read()
        if len(file_bytes) > MAX_KNOWLEDGE_UPLOAD_BYTES:
            return action_response(request, "/knowledge_base", {
                "ok": False,
                "error": f"文件过大，请上传不超过 {MAX_KNOWLEDGE_UPLOAD_BYTES // (1024 * 1024)}MB 的文件。",
            })
        ext = file.filename.split(".")[-1].lower()
        extracted_text = ""
        try:
            if ext in ["txt", "md", "csv"]:
                extracted_text = file_bytes.decode("utf-8")
            elif ext in ["doc", "docx"]:
                doc = docx.Document(io.BytesIO(file_bytes))
                extracted_text = "\n".join([para.text for para in doc.paragraphs])
            elif ext == "pdf":
                with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                    extracted_text = "\n".join([page.extract_text() for page in pdf.pages if page.extract_text()])
            else:
                extracted_text = f"[系统提示：暂不支持 .{ext} 格式的全文自动解析，请手动补充内容]"
            final_content += f"\n\n---\n[来源文件: {file.filename} 的解析内容]\n\n" + extracted_text
        except Exception as exc:
            final_content += f"\n\n[文件解析失败: {str(exc)}]"

    if not final_content.strip():
        return action_response(request, "/knowledge_base", {"ok": False, "error": "请提供正文或可解析文件。"})

    new_item = KnowledgeItem(
        doctor_id=doctor.id,
        title=title.strip(),
        category=category.strip() or "通用",
        tags=tags.strip(),
        author=author.strip() or display_name(doctor),
        content=final_content,
    )
    db.add(new_item)
    db.flush()
    write_audit_log(db, request, doctor.id, "add_knowledge", "knowledge_item", new_item.id)
    db.commit()
    return action_response(request, "/knowledge_base", {"ok": True, "item": knowledge_item_payload(new_item)})



@app.post("/knowledge_base/delete/{item_id}")
async def delete_knowledge(
    item_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    item = db.query(KnowledgeItem).filter_by(id=item_id, doctor_id=doctor.id).first()
    if item:
        write_audit_log(db, request, doctor.id, "delete_knowledge", "knowledge_item", item.id)
        db.delete(item)
        db.commit()
    return action_response(request, "/knowledge_base", {"ok": True})


@app.post("/knowledge_base/update/{item_id}")
async def update_knowledge(
    item_id: int,
    request: Request,
    title: str = Form(...),
    category: str = Form("通用"),
    tags: str = Form(""),
    author: str = Form(""),
    content: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    item = db.query(KnowledgeItem).filter_by(id=item_id, doctor_id=doctor.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    if item.source_item_id:
        return action_response(request, f"/knowledge_base/view/{item.id}", {
            "ok": False,
            "error": "学堂收录文章不可修改原文，可编辑个人批注。",
        })

    item.title = title.strip()
    item.category = category.strip() or "通用"
    item.tags = tags.strip()
    item.author = author.strip() or display_name(doctor)
    item.content = content.strip()
    item.updated_at = datetime.now()
    if item.is_public:
        item.is_public = False
        item.published_at = None
        item.moderation_status = "not_reviewed"
        item.moderation_reason = "文章已编辑，请重新公开后触发审核。"
    write_audit_log(db, request, doctor.id, "update_knowledge", "knowledge_item", item.id)
    db.commit()
    return action_response(request, f"/knowledge_base/view/{item.id}", {"ok": True, "item": knowledge_item_payload(item)})


@app.post("/knowledge_base/annotation/{item_id}")
async def update_knowledge_annotation(
    item_id: int,
    request: Request,
    personal_note: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    item = db.query(KnowledgeItem).filter_by(id=item_id, doctor_id=doctor.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    if not item.source_item_id:
        return action_response(request, f"/knowledge_base/view/{item.id}", {
            "ok": False,
            "error": "只有从心智书院收录的文章支持个人批注。",
        })

    item.personal_note = personal_note.strip()
    item.updated_at = datetime.now()
    write_audit_log(db, request, doctor.id, "update_collected_annotation", "knowledge_item", item.id)
    db.commit()
    return action_response(request, f"/knowledge_base/view/{item.id}", {"ok": True, "item": knowledge_item_payload(item)})


@app.post("/knowledge_base/publish/{item_id}")
async def publish_knowledge(
    item_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    item = db.query(KnowledgeItem).filter_by(id=item_id, doctor_id=doctor.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    if item.source_item_id:
        return action_response(request, f"/knowledge_base/view/{item.id}", {
            "ok": False,
            "approved": False,
            "reason": "学堂收录文章不可再次公开发布。",
            "item": knowledge_item_payload(item),
        })

    approved, reason = ai_academy_moderation(item.title, item.category or "", item.tags or "", item.content or "")
    item.moderation_status = "approved" if approved else "rejected"
    item.moderation_reason = reason
    if approved:
        item.is_public = True
        item.published_at = datetime.now()
        action = "publish_knowledge"
    else:
        item.is_public = False
        item.published_at = None
        action = "reject_knowledge_publish"
    write_audit_log(db, request, doctor.id, action, "knowledge_item", item.id, reason)
    db.commit()
    return action_response(request, f"/knowledge_base/view/{item.id}", {
        "ok": approved,
        "approved": approved,
        "reason": reason,
        "item": knowledge_item_payload(item),
    })


@app.post("/knowledge_base/unpublish/{item_id}")
async def unpublish_knowledge(
    item_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/knowledge_base", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    item = db.query(KnowledgeItem).filter_by(id=item_id, doctor_id=doctor.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    item.is_public = False
    item.published_at = None
    write_audit_log(db, request, doctor.id, "unpublish_knowledge", "knowledge_item", item.id)
    db.commit()
    return action_response(request, f"/knowledge_base/view/{item.id}", {"ok": True, "item": knowledge_item_payload(item)})


@app.post("/academy/collect/{item_id}")
async def collect_academy_item(
    item_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/academy", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    source = db.query(KnowledgeItem).filter(
        KnowledgeItem.id == item_id,
        KnowledgeItem.is_public == True,
        KnowledgeItem.moderation_status == "approved",
    ).first()
    if not source:
        raise HTTPException(status_code=404, detail="文章不存在或未公开")
    if source.doctor_id == doctor.id:
        return action_response(request, f"/academy/view/{item_id}", {"ok": False, "error": "这是你自己的文章，无需收录。"})
    existing = db.query(KnowledgeItem).filter_by(doctor_id=doctor.id, source_item_id=source.id).first()
    if existing:
        return action_response(request, f"/knowledge_base/view/{existing.id}", {"ok": True, "item": knowledge_item_payload(existing)})

    copied = KnowledgeItem(
        doctor_id=doctor.id,
        title=source.title,
        category=source.category or "通用",
        tags=source.tags or "",
        author=source.author or display_name(doctor),
        content=source.content or "",
        source_item_id=source.id,
        source_doctor_id=source.doctor_id,
        is_public=False,
        moderation_status="not_reviewed",
        personal_note="",
    )
    db.add(copied)
    db.flush()
    write_audit_log(db, request, doctor.id, "collect_academy_item", "knowledge_item", copied.id, f"source={source.id}")
    db.commit()
    return action_response(request, f"/knowledge_base/view/{copied.id}", {"ok": True, "item": knowledge_item_payload(copied)})


@app.post("/academy/comment/{item_id}")
async def add_academy_comment(
    item_id: int,
    request: Request,
    content: str = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, f"/academy/view/{item_id}", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    source = db.query(KnowledgeItem).filter(
        KnowledgeItem.id == item_id,
        KnowledgeItem.is_public == True,  # noqa: E712
        KnowledgeItem.moderation_status == "approved",
    ).first()
    if not source:
        raise HTTPException(status_code=404, detail="文章不存在或未公开")

    clean_content = content.strip()
    if not clean_content:
        return action_response(request, f"/academy/view/{item_id}", {"ok": False, "error": "评论不能为空。"})

    approved, reason = ai_comment_moderation(clean_content, source.title)
    comment = AcademyComment(
        item_id=source.id,
        doctor_id=doctor.id,
        author_name=display_name(doctor),
        content=clean_content,
        moderation_status="approved" if approved else "rejected",
        moderation_reason=reason,
        is_visible=approved,
    )
    db.add(comment)
    db.flush()
    write_audit_log(
        db,
        request,
        doctor.id,
        "add_academy_comment" if approved else "reject_academy_comment",
        "academy_comment",
        comment.id,
        reason,
    )
    db.commit()
    return action_response(request, f"/academy/view/{item_id}", {
        "ok": approved,
        "approved": approved,
        "reason": reason,
        "comment": academy_comment_payload(comment),
    })


@app.post("/academy/follow/{author_doctor_id}")
async def follow_academy_author(
    author_doctor_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/academy", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    if author_doctor_id != doctor.id and not db.query(AcademyFollow).filter_by(
        doctor_id=doctor.id,
        author_doctor_id=author_doctor_id,
    ).first():
        db.add(AcademyFollow(doctor_id=doctor.id, author_doctor_id=author_doctor_id))
        write_audit_log(db, request, doctor.id, "follow_academy_author", "user", author_doctor_id)
        db.commit()
    return action_response(request, "/academy", {"ok": True})


@app.post("/academy/unfollow/{author_doctor_id}")
async def unfollow_academy_author(
    author_doctor_id: int,
    request: Request,
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/academy", {"ok": False, "error": "页面已过期，请重新提交。"})
    doctor = require_role(request, db, "doctor")
    follow = db.query(AcademyFollow).filter_by(
        doctor_id=doctor.id,
        author_doctor_id=author_doctor_id,
    ).first()
    if follow:
        db.delete(follow)
        write_audit_log(db, request, doctor.id, "unfollow_academy_author", "user", author_doctor_id)
        db.commit()
    return action_response(request, "/academy", {"ok": True})


@app.post("/admin/academy/remove/{item_id}")
async def admin_remove_academy_item(
    item_id: int,
    request: Request,
    reason: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/admin/academy", {"ok": False, "error": "页面已过期，请重新提交。"})
    admin = require_role(request, db, "admin")
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="文章不存在")
    item.is_public = False
    item.published_at = None
    item.moderation_status = "removed_by_admin"
    item.moderation_reason = reason.strip() or "管理员根据心智书院管理规则移除公开文章。"
    write_audit_log(db, request, admin.id, "admin_remove_academy_item", "knowledge_item", item.id, item.moderation_reason)
    db.commit()
    return action_response(request, "/admin/academy", {"ok": True})


@app.post("/admin/academy/comment/delete/{comment_id}")
async def admin_delete_academy_comment(
    comment_id: int,
    request: Request,
    reason: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    if not validate_csrf(request, csrf_token):
        return action_response(request, "/admin/academy", {"ok": False, "error": "页面已过期，请重新提交。"})
    admin = require_role(request, db, "admin")
    comment = db.query(AcademyComment).filter(AcademyComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="评论不存在")
    comment.is_visible = False
    comment.moderation_status = "removed_by_admin"
    comment.moderation_reason = reason.strip() or "管理员根据评论管理规则移除评论。"
    write_audit_log(db, request, admin.id, "admin_remove_academy_comment", "academy_comment", comment.id, comment.moderation_reason)
    db.commit()
    return action_response(request, f"/admin/academy/view/{comment.item_id}", {"ok": True})



@app.get("/knowledge_base", response_class=HTMLResponse)

@app.get("/knowledge_base/view/{article_id}", response_class=HTMLResponse)

async def knowledge_base(

        request: Request,

        article_id: int = 0,     # 🌟 无论是列表还是详情页，统一入口

        search: str = "",

        category: str = "",

        source: str = "",

        db: Session = Depends(get_db)

):

    user = require_role(request, db, "doctor")

    # 1. 查询左侧基础列表
    query = db.query(KnowledgeItem).filter(KnowledgeItem.doctor_id == user.id)
    if search:

        query = query.filter(

            or_(

                KnowledgeItem.title.contains(search),

                KnowledgeItem.content.contains(search),

                KnowledgeItem.tags.contains(search)

            )

        )

    if category:

        query = query.filter(KnowledgeItem.category == category)
    if source == "mine":

        query = query.filter(KnowledgeItem.source_item_id.is_(None))
    elif source == "collected":

        query = query.filter(KnowledgeItem.source_item_id.isnot(None))



    items = query.order_by(KnowledgeItem.updated_at.desc()).all()



    # 2. 确定“当前右侧阅读”的文章

    selected_item = None

    if article_id > 0:

        # 🌟 精确查找用户点击的独立路径 ID

        selected_item = db.query(KnowledgeItem).filter_by(id=article_id, doctor_id=user.id).first()


    if not selected_item and items:

        # 如果没有传 ID，或者传的 ID 没找到，才默认显示第一篇

        selected_item = items[0]



    all_categories = db.query(KnowledgeItem.category).filter(KnowledgeItem.doctor_id == user.id).distinct().all()
    categories_list = [c[0] for c in all_categories if c[0]]

    return render_frontend_or_app(
        request,
        "knowledge_base",
        knowledge_base_payload(request, db, user, article_id, search, category, source),
        "临床知识库",
    )


@app.get("/academy", response_class=HTMLResponse)
@app.get("/academy/view/{article_id}", response_class=HTMLResponse)
@app.get("/academy/{article_id}", response_class=HTMLResponse)
async def academy(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
    followed: bool = False,
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "doctor")
    return render_frontend_or_app(
        request,
        "academy",
        academy_payload(request, db, user, article_id, search, category, author, followed),
        "心智书院",
    )


@app.get("/admin/academy", response_class=HTMLResponse)
@app.get("/admin/academy/view/{article_id}", response_class=HTMLResponse)
async def admin_academy(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    author: str = "",
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "admin")
    return render_frontend_or_app(
        request,
        "admin_academy",
        academy_admin_payload(request, db, user, article_id, search, category, author),
        "心智书院管理",
    )


@app.get("/reports/{report_id}", response_class=HTMLResponse)
async def react_report_detail(report_id: int, request: Request, db: Session = Depends(get_db)):
    try:
        payload = report_detail_payload(request, db, report_id)
    except HTTPException:
        return RedirectResponse(url="/dashboard")
    return render_frontend_or_app(
        request,
        "report_detail",
        payload,
        "测评报告详情",
    )


@app.get("/cases", response_class=HTMLResponse)
async def react_cases(request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    return render_frontend_or_app(
        request,
        "dashboard",
        dashboard_payload(request, db, doctor),
        "个案管理",
    )


@app.get("/cases/{case_id}", response_class=HTMLResponse)
async def react_case_detail(case_id: int, request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    try:
        payload = case_detail_payload(request, db, doctor, case_id)
    except HTTPException:
        return RedirectResponse(url="/dashboard")
    return render_frontend_or_app(
        request,
        "case_detail",
        payload,
        f"个案 - {payload['case']['title']}",
    )


@app.get("/patients/{patient_id}", response_class=HTMLResponse)
async def react_patient_file(patient_id: int, request: Request, db: Session = Depends(get_db)):
    doctor = require_role(request, db, "doctor")
    try:
        payload = patient_file_payload(request, db, doctor, patient_id)
    except HTTPException:
        return RedirectResponse(url="/dashboard")
    write_audit_log(db, request, doctor.id, "view_patient_file", "user", patient_id)
    db.commit()
    return render_frontend_or_app(
        request,
        "patient_file",
        payload,
        "档案管理",
    )


@app.get("/knowledge-base", response_class=HTMLResponse)
@app.get("/knowledge-base/{article_id}", response_class=HTMLResponse)
async def react_knowledge_base(
    request: Request,
    article_id: int = 0,
    search: str = "",
    category: str = "",
    source: str = "",
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "doctor")
    return render_frontend_or_app(
        request,
        "knowledge_base",
        knowledge_base_payload(request, db, user, article_id, search, category, source),
        "临床知识库",
    )


@app.get("/admin/academy/{article_id}", response_class=HTMLResponse)
async def react_admin_academy_detail(
    article_id: int,
    request: Request,
    search: str = "",
    category: str = "",
    author: str = "",
    db: Session = Depends(get_db),
):
    user = require_role(request, db, "admin")
    return render_frontend_or_app(
        request,
        "admin_academy",
        academy_admin_payload(request, db, user, article_id, search, category, author),
        "心智书院管理",
    )




if __name__ == "__main__":

    uvicorn.run("src.main:app", host="127.0.0.1", port=8000, reload=True)

# src/database.py
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Float, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import datetime


# Resolve app configuration before constructing the engine.
load_dotenv()
load_dotenv(Path(__file__).with_name(".env"))
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./psychology_platform.db")
connect_args = {"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    account_email = Column(String(120), unique=True, index=True, nullable=True)
    username = Column(String(50), index=True)
    password_hash = Column(String(255))
    role = Column(String(20), default="patient")  # admin, doctor, patient
    role_request = Column(String(20), default="none")  # none, doctor

    # 用户画像字段
    nickname = Column(String(50), default="")
    age = Column(Integer, default=0)
    gender = Column(String(10), default="未设置")
    phone = Column(String(20), default="")
    email = Column(String(50), default="")
    identity_info = Column(String(100), default="普通用户")  # 身份备注

    # 医生公开展示字段
    doctor_degree = Column(String(100), default="")
    doctor_workplace = Column(String(150), default="")
    doctor_title = Column(String(100), default="")
    doctor_specialty = Column(String(200), default="")
    doctor_bio = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.now)
    reports = relationship("Report", back_populates="patient")


class Relation(Base):
    __tablename__ = "relations"
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"))
    patient_id = Column(Integer, ForeignKey("users.id"))
    # status: 'pending_doctor' (患者申请), 'bound' (已绑定)
    status = Column(String(30), nullable=False)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    session_id = Column(String(120), index=True, default="")
    content = Column(Text)
    is_shared = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    patient = relationship("User", back_populates="reports")


class ReportShare(Base):
    """Per-doctor authorization for a patient's assessment report."""
    __tablename__ = "report_shares"
    __table_args__ = (
        UniqueConstraint("report_id", "doctor_id", name="uq_report_share_doctor"),
    )

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class AssessmentResult(Base):
    """Structured scored result for one questionnaire within an assessment session."""
    __tablename__ = "assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(String(120), index=True, nullable=False)
    tool_name = Column(String(80), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    score = Column(Float, nullable=True)
    severity = Column(String(120), default="")
    result_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class PatientNote(Base):
    """📝 医生针对某份测评报告撰写的临床督导笔记（医生-报告 1:N）"""
    __tablename__ = "patient_notes"
    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, unique=True)  # 每份报告最多一条笔记
    note_content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class KnowledgeItem(Base):
    """ 医生独家临床知识库表 ( RAG )"""
    __tablename__ = "knowledge_items"

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    title = Column(String(200), nullable=False)  # 知识点标题
    category = Column(String(50), default="未分类")  # 大类，例如：CBT疗法、失眠干预、危机话术
    tags = Column(String(200), default="")  # 细分标签，逗号分隔，方便未来做 RAG 混合检索
    author = Column(String(100), default="")  # 展示作者，默认导入该文章的咨询师，可手动修改
    content = Column(Text, nullable=False)  # 核心正文 (支持 Markdown)
    personal_note = Column(Text, default="")  # 从心智书院收录后的个人批注
    source_item_id = Column(Integer, nullable=True)  # 从心智书院收录时记录原文章
    source_doctor_id = Column(Integer, nullable=True)
    is_public = Column(Boolean, default=False)  # 是否公开到心智书院
    published_at = Column(DateTime, nullable=True)
    view_count = Column(Integer, default=0)
    moderation_status = Column(String(30), default="not_reviewed")  # not_reviewed / approved / rejected
    moderation_reason = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class AcademyFollow(Base):
    """Consultant follows another consultant's public academy articles."""
    __tablename__ = "academy_follows"
    __table_args__ = (
        UniqueConstraint("doctor_id", "author_doctor_id", name="uq_academy_follow_pair"),
    )

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    author_doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class AcademyComment(Base):
    """Comments under public academy articles, reviewed before publication."""
    __tablename__ = "academy_comments"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("knowledge_items.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    author_name = Column(String(100), default="")
    content = Column(Text, nullable=False)
    moderation_status = Column(String(30), default="pending")  # approved / rejected
    moderation_reason = Column(Text, default="")
    is_visible = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)


class Case(Base):
    """个案：来访者全周期管理主线的中心对象。

    一个绑定关系下可以开一个或多个个案档案，来访者之后产生的所有评估、目标、
    会谈记录都挂在这条个案时间轴上。咨询师用得越久，档案越厚，平台越不可替代。
    """
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    title = Column(String(200), nullable=False)  # 个案标题，例如：焦虑与睡眠困扰
    presenting_problem = Column(Text, default="")  # 主诉（咨询师整理，非逐字）
    conceptualization = Column(Text, default="")  # 个案概念化 / 临床假设（咨询师撰写）
    status = Column(String(20), default="active", index=True)  # active / closed（生命周期归档态）
    phase = Column(String(20), default="assessment")  # 临床阶段：assessment/intervention/consolidation/closing
    formulation_json = Column(Text, default="")  # 5P 结构化个案概念化（JSON 文本）
    risk_level = Column(String(20), default="none")  # none / low / medium / high

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    closed_at = Column(DateTime, nullable=True)


class CaseGoal(Base):
    """咨询目标：个案下的阶段目标，进展以低敏感的百分比/状态结构化记录。"""
    __tablename__ = "case_goals"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    detail = Column(Text, default="")
    progress = Column(Integer, default=0)  # 0-100，咨询师对目标进展的评估
    status = Column(String(20), default="open")  # open / achieved / dropped
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class CaseSession(Base):
    """会谈记录：每次会谈的结构化条目（主题 + 进展 + 风险），不存逐字内容，规避隐私风险。"""
    __tablename__ = "case_sessions"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_no = Column(Integer, default=1)  # 第几次会谈
    session_date = Column(DateTime, default=datetime.now)
    theme = Column(String(200), default="")  # 会谈主题（简短，非逐字）
    progress_note = Column(Text, default="")  # 结构化进展记录（咨询师自填）
    risk_level = Column(String(20), default="none")  # none / low / medium / high
    created_at = Column(DateTime, default=datetime.now)


class CaseAssessment(Base):
    """个案 ↔ 评估会话的归属关系（多对多）。

    报告归来访者所有、可经 ReportShare 同时分享给多名咨询师；个案归咨询师私有。
    因此归属必须用关联表，而不能在 Report 上加 case_id，否则多咨询师会互相覆盖。
    个案的趋势图与时间轴只统计挂到本个案的评估会话，从而隔离信息边界。
    """
    __tablename__ = "case_assessments"
    __table_args__ = (
        UniqueConstraint("case_id", "session_id", name="uq_case_assessment_session"),
    )

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    session_id = Column(String(120), index=True, nullable=False)  # Report/AssessmentResult 的连接键
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=True)
    attached_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    source = Column(String(20), default="filed")  # filed（手动归档）/ requested（复测自动归档）
    created_at = Column(DateTime, default=datetime.now)


class CaseAssessmentRequest(Base):
    """复测请求：咨询师从个案发起，来访者侧出现待办，完成后自动归档到个案。"""
    __tablename__ = "case_assessment_requests"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    tool_name = Column(String(80), nullable=False)
    note = Column(Text, default="")  # 给来访者的说明 / 医嘱
    status = Column(String(20), default="pending", index=True)  # pending / completed / cancelled
    result_session_id = Column(String(120), default="")  # 完成时回填的评估会话
    created_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)


class CasePhaseLog(Base):
    """治疗阶段流转记录，汇入个案时间轴。"""
    __tablename__ = "case_phase_logs"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    phase = Column(String(20), nullable=False)
    note = Column(Text, default="")
    changed_at = Column(DateTime, default=datetime.now)


class CaseKnowledge(Base):
    """把知识库的干预方案/文章钉到个案，让知识沉淀进主线。"""
    __tablename__ = "case_knowledge"
    __table_args__ = (
        UniqueConstraint("case_id", "knowledge_item_id", name="uq_case_knowledge_pair"),
    )

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False, index=True)
    knowledge_item_id = Column(Integer, ForeignKey("knowledge_items.id"), nullable=False)
    note = Column(Text, default="")  # 在本个案语境下的应用批注
    pinned_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class AuditLog(Base):
    """Security audit trail for sensitive user and clinical-data operations."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(80), nullable=False)
    target_type = Column(String(80), default="")
    target_id = Column(Integer, nullable=True)
    detail = Column(Text, default="")
    ip_address = Column(String(80), default="")
    created_at = Column(DateTime, default=datetime.now)


def _sqlite_path() -> str:
    prefix = "sqlite:///"
    if SQLALCHEMY_DATABASE_URL.startswith(prefix):
        return SQLALCHEMY_DATABASE_URL[len(prefix):]
    return "psychology_platform.db"


def _is_sqlite_url() -> bool:
    return SQLALCHEMY_DATABASE_URL.startswith("sqlite")


def _table_columns(cursor, table_name: str) -> set[str]:
    rows = cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {row[1] for row in rows}


def _table_indexes(cursor, table_name: str) -> list[tuple]:
    return cursor.execute(f"PRAGMA index_list({table_name})").fetchall()


def _generate_account_email(user_id: int, username: str, role: str) -> str:
    if role == "admin":
        return "admin@example.local"
    if role == "doctor":
        return f"doctor{user_id}@example.local"
    if role == "patient":
        return f"patient{user_id}@example.local"
    return f"user{user_id}@example.local"


def _fill_missing_account_emails(cursor):
    used_accounts = {
        row[0]
        for row in cursor.execute(
            "SELECT account_email FROM users WHERE account_email IS NOT NULL AND account_email != ''"
        ).fetchall()
    }
    rows = cursor.execute(
        "SELECT id, username, role FROM users WHERE account_email IS NULL OR account_email = '' ORDER BY id"
    ).fetchall()
    for user_id, username, role in rows:
        account_email = _generate_account_email(user_id, username or "", role or "user")
        if account_email in used_accounts:
            account_email = f"user{user_id}@example.local"
        used_accounts.add(account_email)
        cursor.execute(
            "UPDATE users SET account_email = ? WHERE id = ?",
            (account_email, user_id),
        )


def _display_name_from_row(row) -> str:
    if not row:
        return "未知咨询师"
    nickname, username, account_email = row
    return nickname or username or account_email or "未知咨询师"


def _fill_missing_knowledge_authors(cursor):
    rows = cursor.execute(
        "SELECT id, doctor_id FROM knowledge_items WHERE author IS NULL OR author = '' ORDER BY id"
    ).fetchall()
    for item_id, doctor_id in rows:
        doctor_row = cursor.execute(
            "SELECT nickname, username, account_email FROM users WHERE id = ?",
            (doctor_id,),
        ).fetchone()
        cursor.execute(
            "UPDATE knowledge_items SET author = ? WHERE id = ?",
            (_display_name_from_row(doctor_row), item_id),
        )


def migrate_db():
    """Small SQLite migration for the local demo database."""
    if not _is_sqlite_url():
        return

    conn = sqlite3.connect(_sqlite_path())
    cursor = conn.cursor()
    try:
        tables = {
            row[0]
            for row in cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "users" not in tables:
            conn.commit()
            return

        columns = _table_columns(cursor, "users")
        if "account_email" not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN account_email VARCHAR(120)")

        _fill_missing_account_emails(cursor)

        for column_name, column_type in [
            ("doctor_degree", "VARCHAR(100)"),
            ("doctor_workplace", "VARCHAR(150)"),
            ("doctor_title", "VARCHAR(100)"),
            ("doctor_specialty", "VARCHAR(200)"),
            ("doctor_bio", "TEXT"),
        ]:
            if column_name not in _table_columns(cursor, "users"):
                cursor.execute(f"ALTER TABLE users ADD COLUMN {column_name} {column_type}")

        for index_info in _table_indexes(cursor, "users"):
            index_name = index_info[1]
            is_unique = bool(index_info[2])
            if not is_unique:
                continue
            indexed_columns = [
                row[2] for row in cursor.execute(f"PRAGMA index_info({index_name})").fetchall()
            ]
            if indexed_columns == ["username"]:
                cursor.execute(f"DROP INDEX {index_name}")

        cursor.execute("CREATE INDEX IF NOT EXISTS ix_users_username ON users (username)")
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_account_email ON users (account_email)"
        )

        if "reports" in tables and "session_id" not in _table_columns(cursor, "reports"):
            cursor.execute("ALTER TABLE reports ADD COLUMN session_id VARCHAR(120) DEFAULT ''")
            cursor.execute("CREATE INDEX IF NOT EXISTS ix_reports_session_id ON reports (session_id)")

        if "report_shares" not in tables:
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS report_shares ("
                "id INTEGER PRIMARY KEY, "
                "report_id INTEGER NOT NULL, "
                "patient_id INTEGER NOT NULL, "
                "doctor_id INTEGER NOT NULL, "
                "created_at DATETIME, "
                "FOREIGN KEY(report_id) REFERENCES reports(id), "
                "FOREIGN KEY(patient_id) REFERENCES users(id), "
                "FOREIGN KEY(doctor_id) REFERENCES users(id))"
            )
            cursor.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_report_shares_report_doctor "
                "ON report_shares (report_id, doctor_id)"
            )
            if "reports" in tables and "relations" in tables:
                cursor.execute(
                    "INSERT OR IGNORE INTO report_shares (report_id, patient_id, doctor_id, created_at) "
                    "SELECT reports.id, reports.patient_id, relations.doctor_id, CURRENT_TIMESTAMP "
                    "FROM reports "
                    "JOIN relations ON relations.patient_id = reports.patient_id "
                    "WHERE reports.is_shared = 1 AND relations.status = 'bound'"
                )
        else:
            cursor.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_report_shares_report_doctor "
                "ON report_shares (report_id, doctor_id)"
            )

        if "cases" in tables:
            case_columns = _table_columns(cursor, "cases")
            for column_name, column_type in [
                ("phase", "VARCHAR(20) DEFAULT 'assessment'"),
                ("formulation_json", "TEXT DEFAULT ''"),
            ]:
                if column_name not in case_columns:
                    cursor.execute(f"ALTER TABLE cases ADD COLUMN {column_name} {column_type}")
            cursor.execute("UPDATE cases SET phase = 'assessment' WHERE phase IS NULL OR phase = ''")
            cursor.execute("UPDATE cases SET formulation_json = '' WHERE formulation_json IS NULL")

        if "knowledge_items" in tables:
            knowledge_columns = _table_columns(cursor, "knowledge_items")
            for column_name, column_type in [
                ("author", "VARCHAR(100) DEFAULT ''"),
                ("personal_note", "TEXT DEFAULT ''"),
                ("source_item_id", "INTEGER"),
                ("source_doctor_id", "INTEGER"),
                ("is_public", "BOOLEAN DEFAULT 0"),
                ("published_at", "DATETIME"),
                ("view_count", "INTEGER DEFAULT 0"),
                ("moderation_status", "VARCHAR(30) DEFAULT 'not_reviewed'"),
                ("moderation_reason", "TEXT DEFAULT ''"),
            ]:
                if column_name not in knowledge_columns:
                    cursor.execute(f"ALTER TABLE knowledge_items ADD COLUMN {column_name} {column_type}")
            cursor.execute(
                "UPDATE knowledge_items SET is_public = 0 WHERE is_public IS NULL"
            )
            cursor.execute(
                "UPDATE knowledge_items SET moderation_status = 'not_reviewed' "
                "WHERE moderation_status IS NULL OR moderation_status = ''"
            )
            cursor.execute(
                "UPDATE knowledge_items SET moderation_reason = '' WHERE moderation_reason IS NULL"
            )
            cursor.execute(
                "UPDATE knowledge_items SET personal_note = '' WHERE personal_note IS NULL"
            )
            cursor.execute(
                "UPDATE knowledge_items SET view_count = 0 WHERE view_count IS NULL"
            )
            _fill_missing_knowledge_authors(cursor)

        if "academy_follows" in tables:
            cursor.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_academy_follows_pair "
                "ON academy_follows (doctor_id, author_doctor_id)"
            )

        if "academy_comments" in tables:
            comment_columns = _table_columns(cursor, "academy_comments")
            for column_name, column_type in [
                ("author_name", "VARCHAR(100) DEFAULT ''"),
                ("moderation_status", "VARCHAR(30) DEFAULT 'pending'"),
                ("moderation_reason", "TEXT DEFAULT ''"),
                ("is_visible", "BOOLEAN DEFAULT 0"),
            ]:
                if column_name not in comment_columns:
                    cursor.execute(f"ALTER TABLE academy_comments ADD COLUMN {column_name} {column_type}")
            cursor.execute(
                "UPDATE academy_comments SET moderation_status = 'pending' "
                "WHERE moderation_status IS NULL OR moderation_status = ''"
            )
            cursor.execute(
                "UPDATE academy_comments SET moderation_reason = '' WHERE moderation_reason IS NULL"
            )
            cursor.execute(
                "UPDATE academy_comments SET is_visible = 0 WHERE is_visible IS NULL"
            )
        conn.commit()
    finally:
        conn.close()


def init_db():
    migrate_db()
    Base.metadata.create_all(bind=engine)
    print("Database schema is ready.")


if __name__ == "__main__":
    init_db()

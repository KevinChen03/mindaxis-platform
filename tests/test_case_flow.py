"""个案主线核心逻辑回归测试（自包含，无需 pytest 也可运行）。

运行：
    python -m tests.test_case_flow      # 或： python tests/test_case_flow.py

使用独立的临时 SQLite 数据库，不污染开发库。覆盖：信息边界隔离、
趋势归档、复测恶化预警、复测请求→自动归档闭环、Copilot 上下文拼装。
"""
import asyncio
import json
import os
import sys
import tempfile
import pathlib
import secrets

# 必须在导入 src.* 之前设置，指向独立临时库
_TMP = tempfile.mkdtemp(prefix="case_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{pathlib.Path(_TMP) / 'test.db'}".replace("\\", "/")
os.environ["SESSION_SECRET_KEY"] = secrets.token_urlsafe(48)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import types  # noqa: E402
from src.database import (  # noqa: E402
    init_db, SessionLocal, User, Relation, Case, CaseGoal, CaseSession,
    CaseAssessment, CaseAssessmentRequest, Report, ReportShare, AssessmentResult, KnowledgeItem,
)
from src.security import hash_password  # noqa: E402
import src.main as m  # noqa: E402


def _fake_request():
    return types.SimpleNamespace(
        session={"csrf_token": "x"},
        client=types.SimpleNamespace(host="127.0.0.1"),
        url=types.SimpleNamespace(path="/api/test"),
        headers={},
    )


def _seed():
    init_db()
    db = SessionLocal()
    tag = secrets.token_hex(8)
    doc = User(account_email=f"doctor-{tag}@example.invalid", username="医生", password_hash=hash_password("pw"), role="doctor")
    pat = User(account_email=f"patient-{tag}@example.invalid", username="来访者", password_hash=hash_password("pw"), role="patient")
    db.add_all([doc, pat]); db.flush()
    db.add(Relation(doctor_id=doc.id, patient_id=pat.id, status="bound"))
    db.commit()
    return db, doc, pat


def _add_report_with_score(db, doc, pat, session_id, tool, title, score, severity):
    rep = Report(patient_id=pat.id, session_id=session_id, content="r", is_shared=True)
    db.add(rep); db.flush()
    db.add(ReportShare(report_id=rep.id, doctor_id=doc.id, patient_id=pat.id))
    db.add(AssessmentResult(patient_id=pat.id, session_id=session_id, tool_name=tool,
                            title=title, score=score, severity=severity, result_json="{}"))
    db.commit()
    return rep


def test_boundary_isolation():
    db, doc, pat = _seed()
    a = Case(doctor_id=doc.id, patient_id=pat.id, title="个案A", status="active"); db.add(a)
    b = Case(doctor_id=doc.id, patient_id=pat.id, title="个案B", status="active"); db.add(b); db.flush()
    rep = _add_report_with_score(db, doc, pat, "s1", "gad7_tool", "GAD-7", 9.0, "轻度")
    db.add(CaseAssessment(case_id=a.id, session_id="s1", report_id=rep.id, attached_by=doc.id, source="filed"))
    db.commit()
    assert len(m.case_trend_series(db, a)) == 1, "A 应有一条趋势"
    assert len(m.case_trend_series(db, b)) == 0, "B 不应串到 A 的评估"
    db.close()
    print("ok: boundary isolation")


def test_worsening_alert():
    db, doc, pat = _seed()
    c = Case(doctor_id=doc.id, patient_id=pat.id, title="个案", status="active"); db.add(c); db.flush()
    for sid, sc in [("s1", 8.0), ("s2", 15.0)]:  # GAD-7 +7 >= 阈值5 → 预警
        rep = _add_report_with_score(db, doc, pat, sid, "gad7_tool", "GAD-7", sc, "中度")
        db.add(CaseAssessment(case_id=c.id, session_id=sid, report_id=rep.id, attached_by=doc.id, source="filed"))
    db.commit()
    alerts = m.case_risk_alerts(db, c)
    assert len(alerts) == 1, f"应触发一条预警，实际 {len(alerts)}"
    assert alerts[0]["from"] == 8.0 and alerts[0]["to"] == 15.0
    db.close()
    print("ok: worsening alert")


def _submit_retest(db, patient, req):
    request = _fake_request()
    request.session["user_id"] = patient.id
    questions = m.QUESTIONNAIRES[req.tool_name]["questions"]
    answers = {question["id"]: 1 for question in questions}
    return asyncio.run(m.api_assessment_submit(
        request, req.tool_name, json.dumps(answers), request.session["csrf_token"], req.id, db,
    ))


def test_request_completion_autofile():
    db, doc, pat = _seed()
    c = Case(doctor_id=doc.id, patient_id=pat.id, title="个案", status="active"); db.add(c); db.flush()
    req = CaseAssessmentRequest(case_id=c.id, doctor_id=doc.id, patient_id=pat.id,
                               tool_name="phq9_tool", note="复测", status="pending")
    db.add(req); db.commit()
    # 来访者待办应能看到（带 case_title）
    todos = m.patient_pending_requests(db, pat.id)
    assert any(t["case_title"] == "个案" and t["tool_name"] == "phq9_tool" for t in todos)
    response = _submit_retest(db, pat, req)
    assert response["filed_into_case"]["id"] == c.id
    assert req.status == "completed"
    assert db.query(ReportShare).filter_by(report_id=response["report_id"], doctor_id=doc.id).count() == 1
    attached = m.case_attached_assessments(db, c)
    assert len(attached) == 1 and attached[0]["source"] == "requested"
    assert m.patient_pending_requests(db, pat.id) == [], "完成后不应再有待办"
    db.close()
    print("ok: request completion auto-file")


def test_context_block_has_5p_and_phase():
    import json
    db, doc, pat = _seed()
    c = Case(doctor_id=doc.id, patient_id=pat.id, title="个案", status="active", phase="intervention",
             formulation_json=json.dumps({"predisposing": "童年高压", "precipitating": "失业",
                                          "perpetuating": "回避", "protective": "家人", "summary": "假设"}, ensure_ascii=False))
    db.add(c); db.flush()
    rep = _add_report_with_score(db, doc, pat, "s1", "gad7_tool", "GAD-7", 9.0, "轻度")
    db.add(CaseAssessment(case_id=c.id, session_id="s1", report_id=rep.id, attached_by=doc.id, source="filed"))
    db.commit()
    ctx = m.build_case_context_block(db, c)
    assert "干预期" in ctx and "易感因素" in ctx and "失业" in ctx, "上下文应含阶段与5P"
    assert "会谈逐字" in ctx, "应声明不含逐字内容"
    db.close()
    print("ok: copilot context has 5P + phase")


def test_batched_cases_payload():
    db, doc, pat = _seed()
    for i in range(3):
        db.add(Case(doctor_id=doc.id, patient_id=pat.id, title=f"个案{i}", status="active"))
    db.commit()
    payloads = m.doctor_cases_payload(db, doc.id)
    assert len(payloads) == 3
    assert all({"goal_count", "session_count", "assessment_count", "pending_requests"} <= set(p) for p in payloads)
    db.close()
    print("ok: batched cases payload")


def test_revoked_archive_visibility():
    db, doc, pat = _seed()
    case = Case(doctor_id=doc.id, patient_id=pat.id, title="Case")
    db.add(case)
    db.flush()
    rep = _add_report_with_score(db, doc, pat, "archive", "gad7_tool", "Synthetic score", 7, "")
    db.add(CaseAssessment(case_id=case.id, session_id=rep.session_id, attached_by=doc.id))
    db.commit()
    # Older links that only recorded a session must work while the report is shared.
    assert m.case_attached_assessments(db, case)[0]["report_id"] == rep.id
    assert m.case_fileable_assessments(db, doc, case) == []
    assert m.doctor_cases_payload(db, doc.id)[0]["assessment_count"] == 1
    db.query(ReportShare).filter_by(report_id=rep.id).delete()
    db.commit()
    assert m.case_attached_assessments(db, case) == []
    assert m.case_trend_series(db, case) == []
    assert not any(event["type"] == "assessment" for event in m.case_timeline(db, case))
    assert "Synthetic score" not in m.build_case_context_block(db, case)
    assert m.doctor_cases_payload(db, doc.id)[0]["assessment_count"] == 0
    db.close()


def test_reports_require_exact_session():
    db, doc, pat = _seed()
    scored = _add_report_with_score(db, doc, pat, "scored", "gad7_tool", "GAD-7", 7, "")
    request = _fake_request()
    request.session["user_id"] = doc.id
    assert len(m.report_detail_payload(request, db, scored.id)["assessment_results"]) == 1
    for session_id in ["", "without-score"]:
        report = Report(patient_id=pat.id, session_id=session_id, content="Archived narrative")
        db.add(report)
        db.flush()
        db.add(ReportShare(report_id=report.id, patient_id=pat.id, doctor_id=doc.id))
        db.commit()
        payload = m.report_detail_payload(request, db, report.id)
        assert payload["report"]["content"] == "Archived narrative"
        assert payload["assessment_results"] == []
    db.close()


def test_unbound_request_stays_private():
    db, doc, pat = _seed()
    case = Case(doctor_id=doc.id, patient_id=pat.id, title="Case")
    db.add(case)
    db.flush()
    req = CaseAssessmentRequest(case_id=case.id, doctor_id=doc.id, patient_id=pat.id,
                                tool_name="gad7_tool", status="pending")
    db.add(req)
    db.query(Relation).filter_by(doctor_id=doc.id, patient_id=pat.id).delete()
    db.commit()
    assert m.doctor_cases_payload(db, doc.id) == []
    assert m.patient_pending_requests(db, pat.id) == []
    other = User(role="doctor", username="Other")
    db.add(other)
    db.flush()
    db.add(Relation(doctor_id=other.id, patient_id=pat.id, status="bound"))
    other_case = Case(doctor_id=other.id, patient_id=pat.id, title="Other case")
    db.add(other_case)
    db.flush()
    other_req = CaseAssessmentRequest(case_id=other_case.id, doctor_id=other.id, patient_id=pat.id,
                                      tool_name=req.tool_name, status="pending")
    db.add(other_req)
    db.commit()
    response = _submit_retest(db, pat, req)
    assert response["filed_into_case"] is None
    assert req.status == other_req.status == "pending"
    assert not db.query(ReportShare).filter_by(report_id=response["report_id"]).count()
    request = _fake_request()
    request.session["user_id"] = doc.id
    try:
        asyncio.run(m.api_copilot_query(request, "test", "x", False, False, 0, 0,
                                        case.id, "", "", db))
    except m.HTTPException as error:
        assert error.status_code == 403
    else:
        raise AssertionError("Copilot requires the current patient binding")
    db.close()


def test_directory_and_academy_privacy():
    db, doc, pat = _seed()
    request = _fake_request()
    doc.nickname = doc.username = ""
    db.query(Relation).filter_by(doctor_id=doc.id, patient_id=pat.id).update({"status": "pending_doctor"})
    item = KnowledgeItem(doctor_id=doc.id, title="Test article", content="Body", is_public=True,
                         moderation_status="approved", personal_note="Test private note")
    db.add(item)
    db.commit()

    directory = m.doctors_payload(request, db)["doctors"]
    card = next(entry for entry in directory if entry["id"] == doc.id)
    assert set(card) == {"id", "display_name", "doctor_title", "doctor_degree", "doctor_workplace",
                         "doctor_specialty", "doctor_bio"}
    assert card["display_name"] != doc.account_email
    assert m.dashboard_payload(request, db, pat)["binds"][0]["doctor"] == {"display_name": card["display_name"]}
    applicant = m.dashboard_payload(request, db, doc)["pending_binds"][0]["patient"]
    assert applicant == {"display_name": m.display_name(pat), "account_email": pat.account_email}
    for builder in (m.academy_payload, m.academy_admin_payload):
        result = builder(request, db, doc, item.id)
        assert all("personal_note" not in entry for entry in result["items"])
        assert "personal_note" not in result["selected_item"]
    assert m.knowledge_base_payload(request, db, doc, item.id)["selected_item"]["personal_note"] == item.personal_note
    db.close()


ALL = [
    test_boundary_isolation,
    test_worsening_alert,
    test_request_completion_autofile,
    test_context_block_has_5p_and_phase,
    test_batched_cases_payload,
    test_revoked_archive_visibility,
    test_reports_require_exact_session,
    test_unbound_request_stays_private,
    test_directory_and_academy_privacy,
]


def _run_all():
    failed = 0
    for fn in ALL:
        # 每个用例用全新库，避免相互污染
        for tbl in ["case_assessments", "case_assessment_requests", "case_goals", "case_sessions",
                    "cases", "assessment_results", "report_shares", "reports", "relations", "users"]:
            try:
                db = SessionLocal(); db.execute(__import__("sqlalchemy").text(f"DELETE FROM {tbl}")); db.commit(); db.close()
            except Exception:
                pass
        try:
            fn()
        except AssertionError as e:
            failed += 1; print(f"FAIL: {fn.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"ERROR: {fn.__name__}: {e}")
    print(f"\n{len(ALL) - failed}/{len(ALL)} passed")
    return failed


if __name__ == "__main__":
    sys.exit(1 if _run_all() else 0)

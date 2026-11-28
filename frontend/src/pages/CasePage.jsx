import { useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity, Target, CalendarClock, Bot, PencilLine, X, ArrowLeft, FileBarChart,
  Plus, Unlink, ClipboardList, AlertTriangle, BookMarked, Send, LayoutDashboard,
  History, Brain
} from "lucide-react";
import {
  getCase, updateCase, addCaseGoal, updateCaseGoal, addCaseSession, fileCaseAssessment,
  unfileCaseAssessment, createCaseRequest, cancelCaseRequest, unpinCaseKnowledge
} from "../api";
import { useAsyncData } from "../hooks";
import { AppFrame, Button, Card, EmptyState, ErrorPanel, Input, LoadingScreen, TextArea, AnchorButton, cx } from "../ui";
import { TrendChart } from "../charts";

const RISK_OPTIONS = [
  { value: "none", label: "无明显风险" },
  { value: "low", label: "低风险" },
  { value: "medium", label: "中风险" },
  { value: "high", label: "高风险" }
];

const STATUS_OPTIONS = [
  { value: "active", label: "进行中" },
  { value: "closed", label: "已结案" }
];

const REQUEST_STATUS = {
  pending: { label: "等待来访者完成", cls: "bg-amber-50 text-amber-700" },
  completed: { label: "已完成并归档", cls: "bg-emerald-100 text-emerald-700" },
  cancelled: { label: "已取消", cls: "bg-ink/10 text-muted" }
};

const GOAL_STATUS = {
  open: { label: "进行中", cls: "bg-blue/10 text-blue" },
  achieved: { label: "已达成", cls: "bg-emerald-100 text-emerald-700" },
  dropped: { label: "已搁置", cls: "bg-ink/10 text-muted" }
};

const RISK_BADGE = {
  none: "bg-emerald-50 text-emerald-700",
  low: "bg-amber-50 text-amber-700",
  medium: "bg-orange-100 text-orange-700",
  high: "bg-red-100 text-red-700"
};

const TIMELINE_STYLE = {
  case_open: { dot: "bg-ink", label: "建案" },
  assessment: { dot: "bg-blue", label: "评估" },
  session: { dot: "bg-copper", label: "会谈" },
  phase: { dot: "bg-emerald-500", label: "阶段" },
  case_close: { dot: "bg-muted", label: "结案" }
};

const TABS = [
  { id: "overview", label: "概览", icon: LayoutDashboard },
  { id: "assessment", label: "评估与复测", icon: FileBarChart },
  { id: "session", label: "会谈记录", icon: CalendarClock },
  { id: "formulation", label: "概念化", icon: Brain },
  { id: "timeline", label: "时间轴", icon: History }
];

function PhaseStepper({ phase, phases }) {
  const currentIdx = phases.findIndex((p) => p.value === phase);
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {phases.map((p, i) => {
        const done = i < currentIdx;
        const active = i === currentIdx;
        return (
          <div key={p.value} className="flex items-center gap-1.5">
            <span className={cx(
              "rounded-full px-3 py-1 text-xs font-medium transition",
              active ? "bg-copper text-white shadow-soft" : done ? "bg-copper/15 text-copper" : "bg-ink/8 text-muted"
            )}>
              {p.label}
            </span>
            {i < phases.length - 1 && <span className={cx("h-px w-5", done ? "bg-copper/40" : "bg-ink/15")} />}
          </div>
        );
      })}
    </div>
  );
}

function StatChip({ label, value }) {
  return (
    <div className="rounded-lg border border-ink/10 bg-white/50 px-3 py-2 text-center">
      <p className="text-lg font-semibold leading-none text-ink">{value}</p>
      <p className="mt-1 text-[11px] text-muted">{label}</p>
    </div>
  );
}

export default function CasePage() {
  const { caseId } = useParams();
  const navigate = useNavigate();
  const { loading, data, error } = useAsyncData(() => getCase(caseId), [caseId]);
  const [editorOpen, setEditorOpen] = useState(false);
  const [banner, setBanner] = useState("");
  const [tab, setTab] = useState("overview");

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  const csrf = data.csrf_token;
  const c = data.case;
  const patient = data.patient;
  const fval = (key) => c.formulation.find((f) => f.key === key)?.value || "";

  function reload() {
    navigate(0);
  }

  async function saveCase(event) {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    formData.set("csrf_token", csrf);
    await updateCase(caseId, formData);
    setEditorOpen(false);
    reload();
  }

  async function submitGoal(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    formData.set("csrf_token", csrf);
    await addCaseGoal(caseId, formData);
    form.reset();
    reload();
  }

  async function changeGoal(goalId, progress, status) {
    const formData = new FormData();
    formData.set("csrf_token", csrf);
    formData.set("progress", String(progress));
    formData.set("status", status);
    await updateCaseGoal(caseId, goalId, formData);
    reload();
  }

  async function fileAssessment(reportId) {
    const formData = new FormData();
    formData.set("csrf_token", csrf);
    formData.set("report_id", String(reportId));
    await fileCaseAssessment(caseId, formData);
    reload();
  }

  async function unfileAssessment(linkId) {
    const formData = new FormData();
    formData.set("csrf_token", csrf);
    formData.set("link_id", String(linkId));
    await unfileCaseAssessment(caseId, formData);
    reload();
  }

  async function submitSession(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    formData.set("csrf_token", csrf);
    const result = await addCaseSession(caseId, formData);
    form.reset();
    if (result.case_risk_level && result.case_risk_level !== c.risk_level) {
      setBanner("已记录本次会谈，个案整体风险等级已同步更新。");
    }
    reload();
  }

  async function submitRequest(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    formData.set("csrf_token", csrf);
    try {
      await createCaseRequest(caseId, formData);
      form.reset();
      reload();
    } catch (err) {
      setBanner(err.message || "发起复测请求失败");
    }
  }

  async function cancelRequest(reqId) {
    const formData = new FormData();
    formData.set("csrf_token", csrf);
    await cancelCaseRequest(caseId, reqId, formData);
    reload();
  }

  async function unpinKnowledge(pinId) {
    const formData = new FormData();
    formData.set("csrf_token", csrf);
    formData.set("pin_id", String(pinId));
    await unpinCaseKnowledge(caseId, formData);
    reload();
  }

  /* ---------- 各板块（在标签页中复用） ---------- */

  const trendCard = (
    <Card>
      <div className="flex items-center gap-2">
        <Activity size={18} className="text-blue" />
        <h2 className="text-2xl font-semibold">量表分数趋势</h2>
      </div>
      <p className="mt-2 text-sm text-muted">仅统计已归档到本个案的测评——同一来访者的不同个案互不串台。</p>
      <div className="mt-5"><TrendChart series={data.trend} /></div>
    </Card>
  );

  const goalsCard = (
    <Card>
      <div className="flex items-center gap-2">
        <Target size={18} className="text-emerald-600" />
        <h2 className="text-2xl font-semibold">咨询目标</h2>
      </div>
      <div className="mt-4 grid grid-cols-1 gap-3">
        {data.goals.length ? data.goals.map((goal) => {
          const meta = GOAL_STATUS[goal.status] || GOAL_STATUS.open;
          return (
            <div key={goal.id} className="rounded-lg border border-ink/10 bg-white/50 p-4">
              <div className="flex items-start justify-between gap-2">
                <p className="font-medium leading-6">{goal.title}</p>
                <span className={cx("shrink-0 rounded-full px-2.5 py-0.5 text-xs", meta.cls)}>{meta.label}</span>
              </div>
              {goal.detail && <p className="mt-1 text-sm text-muted">{goal.detail}</p>}
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-ink/10">
                <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${goal.progress}%` }} />
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <input
                  type="range" min="0" max="100" defaultValue={goal.progress}
                  onMouseUp={(e) => changeGoal(goal.id, e.target.value, goal.status)}
                  onTouchEnd={(e) => changeGoal(goal.id, e.target.value, goal.status)}
                  className="flex-1 accent-emerald-500"
                />
                <span className="w-10 text-right text-xs text-muted">{goal.progress}%</span>
                {goal.status !== "achieved" ? (
                  <Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={() => changeGoal(goal.id, 100, "achieved")}>标记达成</Button>
                ) : (
                  <Button variant="secondary" className="px-3 py-1.5 text-xs" onClick={() => changeGoal(goal.id, goal.progress, "open")}>重新开启</Button>
                )}
              </div>
            </div>
          );
        }) : <EmptyState>还没有设定咨询目标。</EmptyState>}
      </div>
      <form onSubmit={submitGoal} className="mt-4 grid gap-3 rounded-lg border border-dashed border-ink/15 bg-white/40 p-4">
        <Input label="新增目标" name="title" placeholder="例如：将 PHQ-9 降至轻度区间" required />
        <Input label="说明（可选）" name="detail" placeholder="目标的可衡量标准或干预策略" />
        <Button type="submit" variant="secondary">添加目标</Button>
      </form>
    </Card>
  );

  const copilotCard = (
    <Card className="bg-ink text-paper">
      <div className="flex items-center gap-2">
        <Bot size={18} />
        <h2 className="text-xl font-semibold">个案感知 Copilot</h2>
      </div>
      <p className="mt-2 text-sm leading-6 text-paper/70">带着这个个案的目标、分数趋势和会谈进展去提问，Copilot 会基于结构化档案给出建议。</p>
      <AnchorButton to={`/copilot?case_id=${c.id}`} className="mt-5 !bg-paper !text-black hover:!bg-white">带本个案进入 Copilot</AnchorButton>
    </Card>
  );

  const knowledgeCard = (
    <Card>
      <div className="flex items-center gap-2">
        <BookMarked size={18} className="text-copper" />
        <h2 className="text-2xl font-semibold">本个案的干预方案</h2>
      </div>
      <p className="mt-2 text-sm text-muted">在 Copilot 里把引用到的知识「存入本个案」，干预策略就会沉淀在这里。</p>
      <div className="mt-4 grid grid-cols-1 gap-2">
        {data.pinned_knowledge.length ? data.pinned_knowledge.map((k) => (
          <div key={k.pin_id} className="rounded-lg border border-ink/10 bg-white/50 p-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <Link to={`/knowledge-base/${k.item_id}`} className="text-sm font-medium leading-5 hover:underline">{k.title}</Link>
                <p className="mt-0.5 text-xs text-muted">{k.category}</p>
              </div>
              <button onClick={() => unpinKnowledge(k.pin_id)} title="移出" className="shrink-0 text-muted transition hover:text-red-600"><X size={15} /></button>
            </div>
            {k.note && <p className="mt-1 text-xs text-muted">批注：{k.note}</p>}
          </div>
        )) : <EmptyState>还没有钉入干预方案。</EmptyState>}
      </div>
    </Card>
  );

  const assessmentCard = (
    <Card>
      <div className="flex items-center gap-2">
        <FileBarChart size={18} className="text-blue" />
        <h2 className="text-2xl font-semibold">本个案的评估</h2>
      </div>
      <p className="mt-2 text-sm text-muted">把来访者分享给你的测评报告归入本个案，它们才会进入趋势与时间轴。</p>
      <div className="mt-5 grid grid-cols-1 gap-3">
        {data.attached_assessments.length ? data.attached_assessments.map((a) => (
          <div key={a.link_id} className="flex items-start justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
            <div className="min-w-0 flex-1">
              <p className="font-medium leading-6 break-words" title={a.summary}>{a.summary}</p>
              <p className="mt-1 break-words text-xs text-muted">
                {a.created_at}
                {a.source === "requested" ? " · 复测自动归档" : " · 手动归档"}
                {a.tools.length ? ` · ${a.tools.filter((t) => t.score !== null).map((t) => `${t.tool_name} ${t.score}`).join("，")}` : ""}
              </p>
            </div>
            <button onClick={() => unfileAssessment(a.link_id)} title="移出本个案" className="inline-flex shrink-0 items-center gap-1 rounded-full border border-ink/15 px-3 py-1.5 text-xs text-muted transition hover:border-red-300 hover:text-red-600">
              <Unlink size={13} /> 移出
            </button>
          </div>
        )) : <EmptyState>还没有归档评估。从下方把相关测评归入本个案。</EmptyState>}
      </div>
      {data.fileable_assessments.length > 0 && (
        <div className="mt-5 rounded-lg border border-dashed border-ink/15 bg-white/40 p-4">
          <p className="text-sm font-medium">待归档（已分享给你，尚未归入本个案）</p>
          <div className="mt-3 grid grid-cols-1 gap-2">
            {data.fileable_assessments.map((a) => (
              <div key={a.report_id} className="flex items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/55 p-3">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium" title={a.summary}>{a.summary}</p>
                  <p className="mt-0.5 text-xs text-muted">{a.created_at}</p>
                </div>
                <button onClick={() => fileAssessment(a.report_id)} className="inline-flex shrink-0 items-center gap-1 rounded-full bg-ink px-3 py-1.5 text-xs text-paper transition hover:bg-ink/90">
                  <Plus size={13} /> 归入个案
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  );

  const requestCard = (
    <Card>
      <div className="flex items-center gap-2">
        <ClipboardList size={18} className="text-copper" />
        <h2 className="text-2xl font-semibold">复测请求</h2>
      </div>
      <p className="mt-2 text-sm text-muted">请来访者完成指定量表，TA 在「我的咨询进程」看到待办，完成后自动归档到本个案。</p>
      <form onSubmit={submitRequest} className="mt-4 grid gap-3 rounded-lg border border-dashed border-ink/15 bg-white/40 p-4">
        <label className="block text-sm text-muted">
          <span className="mb-2 block">选择量表</span>
          <select name="tool_name" defaultValue="" required className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
            <option value="" disabled>请选择复测量表</option>
            {data.assessment_tools.map((t) => <option key={t.tool_name} value={t.tool_name}>{t.title}</option>)}
          </select>
        </label>
        <Input label="给来访者的说明（可选）" name="note" placeholder="例如：我们隔两周复测一次，看看最近的变化" />
        <Button type="submit" variant="copper" className="gap-2"><Send size={14} /> 发起复测请求</Button>
      </form>
      <div className="mt-4 grid grid-cols-1 gap-2">
        {data.requests.length ? data.requests.map((r) => {
          const meta = REQUEST_STATUS[r.status] || REQUEST_STATUS.pending;
          return (
            <div key={r.id} className="rounded-lg border border-ink/10 bg-white/50 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-medium">{r.title}</p>
                <span className={cx("rounded-full px-2.5 py-0.5 text-xs", meta.cls)}>{meta.label}</span>
              </div>
              {r.note && <p className="mt-1 text-xs text-muted">{r.note}</p>}
              <div className="mt-1 flex items-center justify-between">
                <p className="text-xs text-muted/70">{r.completed_at || r.created_at}</p>
                {r.status === "pending" && (
                  <button onClick={() => cancelRequest(r.id)} className="text-xs text-muted underline hover:text-red-600">取消</button>
                )}
              </div>
            </div>
          );
        }) : <EmptyState>还没有复测请求。</EmptyState>}
      </div>
    </Card>
  );

  const sessionCard = (
    <Card>
      <div className="flex items-center gap-2">
        <CalendarClock size={18} className="text-copper" />
        <h2 className="text-2xl font-semibold">会谈记录</h2>
      </div>
      <p className="mt-2 text-sm text-muted">每次会谈后记录主题、进展与风险——只存结构化信息，不存逐字内容。</p>
      <form onSubmit={submitSession} className="mt-5 grid gap-3 rounded-lg border border-ink/10 bg-white/45 p-4">
        <p className="text-sm font-medium">记录第 {data.next_session_no} 次会谈</p>
        <Input label="会谈主题" name="theme" placeholder="例如：暴露练习复盘 / 睡眠卫生" />
        <TextArea label="进展记录" name="progress_note" rows={3} placeholder="目标进展、家庭作业完成度、下一步计划（避免记录敏感原话）" />
        <label className="block text-sm text-muted">
          <span className="mb-2 block">本次风险评估</span>
          <select name="risk_level" defaultValue="none" className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
            {RISK_OPTIONS.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
          </select>
        </label>
        <Button type="submit" variant="copper">保存会谈记录</Button>
      </form>
      <div className="mt-5 grid grid-cols-1 gap-3">
        {data.sessions.length ? data.sessions.map((s) => (
          <div key={s.id} className="rounded-lg border border-ink/10 bg-white/50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-medium">第 {s.session_no} 次会谈{s.theme ? ` · ${s.theme}` : ""}</p>
              <div className="flex items-center gap-2">
                <span className={cx("rounded-full px-2.5 py-0.5 text-xs", RISK_BADGE[s.risk_level])}>{s.risk_label}</span>
                <span className="text-xs text-muted">{s.session_date}</span>
              </div>
            </div>
            {s.progress_note && <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-muted">{s.progress_note}</p>}
          </div>
        )) : <EmptyState>还没有会谈记录。</EmptyState>}
      </div>
    </Card>
  );

  const formulationCard = (
    <Card>
      <h2 className="text-2xl font-semibold">主诉与个案概念化（5P）</h2>
      <p className="mt-2 text-sm text-muted">结构化的临床假设，也是 Copilot 推理的依据。点击右上角「编辑个案」维护。</p>
      <div className="mt-4">
        <p className="text-xs uppercase tracking-[0.16em] text-copper">主诉 Presenting</p>
        <p className="mt-1 whitespace-pre-wrap text-sm leading-7 text-ink/85">{c.presenting_problem || "—— 尚未填写"}</p>
      </div>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        {c.formulation.filter((f) => f.key !== "summary").map((f) => (
          <div key={f.key} className="rounded-lg border border-ink/10 bg-white/45 p-3">
            <p className="text-xs uppercase tracking-[0.14em] text-copper">{f.label}</p>
            <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-ink/85">{f.value || "——"}</p>
          </div>
        ))}
      </div>
      {fval("summary") && (
        <div className="mt-4 rounded-lg border border-copper/25 bg-copper/5 p-3">
          <p className="text-xs uppercase tracking-[0.14em] text-copper">整体临床假设</p>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-7 text-ink/85">{fval("summary")}</p>
        </div>
      )}
    </Card>
  );

  function onTimelineEvent(event) {
    if (event.link) {
      navigate(event.link);
    } else if (event.tab) {
      setTab(event.tab);
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  const timelineCard = (
    <Card>
      <div className="flex items-center gap-2">
        <History size={18} className="text-ink" />
        <h2 className="text-2xl font-semibold">个案时间轴</h2>
      </div>
      <p className="mt-2 text-sm text-muted">点击评估可查看完整报告，点击会谈可跳转到会谈记录。</p>
      <div className="mt-5 grid grid-cols-1 gap-0">
        {data.timeline.length ? data.timeline.map((event, idx) => {
          const style = TIMELINE_STYLE[event.type] || TIMELINE_STYLE.assessment;
          const clickable = Boolean(event.link || event.tab);
          return (
            <div key={idx} className="grid grid-cols-[auto_1fr] gap-3">
              <div className="flex flex-col items-center">
                <span className={cx("mt-1.5 h-2.5 w-2.5 rounded-full", style.dot)} />
                {idx < data.timeline.length - 1 && <span className="w-px flex-1 bg-ink/10" />}
              </div>
              <div className="pb-5">
                <div
                  role={clickable ? "button" : undefined}
                  tabIndex={clickable ? 0 : undefined}
                  onClick={clickable ? () => onTimelineEvent(event) : undefined}
                  onKeyDown={clickable ? (e) => { if (e.key === "Enter") onTimelineEvent(event); } : undefined}
                  className={cx(
                    "rounded-lg px-3 py-2 -mx-3 transition",
                    clickable && "cursor-pointer hover:bg-ink/5"
                  )}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[10px] uppercase tracking-wider text-copper">{style.label}</span>
                    <p className="text-sm font-medium leading-5">{event.label}</p>
                    {clickable && <span className="text-xs text-blue">查看 →</span>}
                  </div>
                  {event.detail && <p className="mt-1 text-sm text-muted">{event.detail}</p>}
                  <p className="mt-1 text-xs text-muted/70">{event.at}</p>
                </div>
              </div>
            </div>
          );
        }) : <EmptyState>暂无时间轴事件。</EmptyState>}
      </div>
    </Card>
  );

  return (
    <AppFrame user={data.user}>
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <button onClick={() => navigate("/dashboard")} className="inline-flex items-center gap-2 rounded-full border border-ink/15 px-4 py-2 text-sm text-ink transition hover:border-ink/40">
          <ArrowLeft size={16} /> 返回工作台
        </button>
        {patient && <AnchorButton to={`/patients/${patient.id}`} variant="secondary">来访者档案</AnchorButton>}
      </div>

      {/* 个案头部 */}
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <Card className="p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="mb-2 text-sm font-medium uppercase tracking-[0.22em] text-copper">Case File</p>
              <h1 className="text-balance text-3xl font-semibold tracking-tight text-ink sm:text-4xl">{c.title}</h1>
              <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-muted">
                {patient && <span>来访者：{patient.display_name}</span>}
                <span>·</span>
                <span>建案于 {c.created_at}</span>
                <span className={cx("rounded-full px-3 py-1", RISK_BADGE[c.risk_level])}>{c.risk_label}</span>
                <span className="rounded-full bg-ink/10 px-3 py-1 text-ink">{c.status_label}</span>
              </div>
            </div>
            <Button variant="secondary" className="gap-2" onClick={() => setEditorOpen(true)}>
              <PencilLine size={15} /> 编辑个案
            </Button>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-4 border-t border-ink/10 pt-5">
            <PhaseStepper phase={c.phase} phases={data.phases} />
            <div className="grid grid-cols-4 gap-2">
              <StatChip label="评估" value={data.attached_assessments.length} />
              <StatChip label="目标" value={data.goals.length} />
              <StatChip label="会谈" value={data.sessions.length} />
              <StatChip label="待复测" value={data.requests.filter((r) => r.status === "pending").length} />
            </div>
          </div>
        </Card>
      </motion.div>

      {banner && (
        <div className="mt-5 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">{banner}</div>
      )}

      {/* 风险预警常驻 */}
      {data.alerts.length > 0 && (
        <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4">
          <div className="flex items-center gap-2 text-red-700">
            <AlertTriangle size={18} />
            <p className="font-semibold">复测预警</p>
          </div>
          <ul className="mt-2 grid gap-1 text-sm text-red-700">
            {data.alerts.map((a) => <li key={a.tool_name}>· {a.message}（{a.from} → {a.to}）</li>)}
          </ul>
        </div>
      )}

      {/* 粘性标签栏 */}
      <div className="sticky top-16 z-30 -mx-2 mt-6 mb-6 rounded-full border border-ink/10 bg-paper/85 px-2 py-1.5 backdrop-blur-xl">
        <div className="flex gap-1 overflow-x-auto scrollbar-thin">
          {TABS.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            const badge = t.id === "assessment" && data.requests.filter((r) => r.status === "pending").length > 0
              ? data.requests.filter((r) => r.status === "pending").length : null;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={cx(
                  "inline-flex shrink-0 items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition",
                  active ? "bg-ink text-paper" : "text-muted hover:bg-ink/5 hover:text-ink"
                )}
              >
                <Icon size={15} />
                {t.label}
                {badge && <span className="rounded-full bg-amber-400 px-1.5 text-[10px] text-ink">{badge}</span>}
              </button>
            );
          })}
        </div>
      </div>

      {/* 标签页内容 */}
      {tab === "overview" && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,0.65fr)]">
          <div className="grid content-start gap-6">
            {trendCard}
            {goalsCard}
          </div>
          <div className="grid content-start gap-6">
            {copilotCard}
            {knowledgeCard}
          </div>
        </div>
      )}

      {tab === "assessment" && (
        <div className="grid gap-6 lg:grid-cols-2">
          {assessmentCard}
          {requestCard}
        </div>
      )}

      {tab === "session" && (
        <div className="mx-auto w-full max-w-3xl">{sessionCard}</div>
      )}

      {tab === "formulation" && (
        <div className="mx-auto w-full max-w-3xl">{formulationCard}</div>
      )}

      {tab === "timeline" && (
        <div className="mx-auto w-full max-w-3xl">{timelineCard}</div>
      )}

      {/* 编辑个案弹窗 */}
      {editorOpen && (
        <div className="fixed inset-0 z-[90] bg-ink/40 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setEditorOpen(false); }}>
          <div className="mx-auto flex min-h-screen w-full max-w-2xl items-center px-4 py-10">
            <Card className="w-full border-ink/15 bg-paper p-0 shadow-lift">
              <div className="flex items-start justify-between gap-4 border-b border-ink/10 px-6 py-5">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">Edit Case</p>
                  <h2 className="mt-2 text-2xl font-semibold">编辑个案</h2>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <Button type="submit" form="case-edit-form">保存</Button>
                  <Button variant="secondary" className="gap-2" onClick={() => setEditorOpen(false)}><X size={16} /> 关闭</Button>
                </div>
              </div>
              <form id="case-edit-form" onSubmit={saveCase} className="max-h-[70vh] overflow-y-auto grid gap-4 px-6 py-6">
                <Input label="个案标题" name="title" defaultValue={c.title} required />
                <TextArea label="主诉 Presenting" name="presenting_problem" defaultValue={c.presenting_problem} rows={2} />
                <div className="grid gap-4 sm:grid-cols-3">
                  <label className="block text-sm text-muted">
                    <span className="mb-2 block">治疗阶段</span>
                    <select name="phase" defaultValue={c.phase} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
                      {data.phases.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                    </select>
                  </label>
                  <label className="block text-sm text-muted">
                    <span className="mb-2 block">个案状态</span>
                    <select name="status" defaultValue={c.status} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
                      {STATUS_OPTIONS.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                    </select>
                  </label>
                  <label className="block text-sm text-muted">
                    <span className="mb-2 block">整体风险等级</span>
                    <select name="risk_level" defaultValue={c.risk_level} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
                      {RISK_OPTIONS.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
                    </select>
                  </label>
                </div>
                <p className="text-xs uppercase tracking-[0.16em] text-copper">5P 个案概念化</p>
                <div className="grid gap-4 sm:grid-cols-2">
                  <TextArea label="易感因素 Predisposing" name="f_predisposing" defaultValue={fval("predisposing")} rows={2} />
                  <TextArea label="诱发因素 Precipitating" name="f_precipitating" defaultValue={fval("precipitating")} rows={2} />
                  <TextArea label="维持因素 Perpetuating" name="f_perpetuating" defaultValue={fval("perpetuating")} rows={2} />
                  <TextArea label="保护因素 Protective" name="f_protective" defaultValue={fval("protective")} rows={2} />
                </div>
                <TextArea label="整体临床假设 Summary" name="f_summary" defaultValue={fval("summary")} rows={3} />
              </form>
            </Card>
          </div>
        </div>
      )}
    </AppFrame>
  );
}

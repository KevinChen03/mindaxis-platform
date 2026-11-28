import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { useState } from "react";
import { PencilLine, X, FolderPlus, ChevronRight, Activity, ClipboardList } from "lucide-react";
import { submitForm, createCase } from "../api";
import { useAsyncData } from "../hooks";
import { getDashboard } from "../api";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, Input, LoadingScreen, SectionTitle, TextArea, roleLabel, stagger } from "../ui";

export default function DashboardPage() {
  const navigate = useNavigate();
  const { loading, data, error } = useAsyncData(getDashboard, []);

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  const user = data.user;
  return (
    <AppFrame user={user}>
      {user.role !== "doctor" && (
        <SectionTitle
        eyebrow={roleLabel(user.role)}
        title={`${user.display_name} 的工作台`}
        subtitle="查看待办事项，进入对应工作区。"
        />
      )}
      {user.role === "patient" && <PatientDashboard data={data} navigate={navigate} />}
      {user.role === "doctor" && <DoctorDashboard data={data} navigate={navigate} />}
      {user.role === "admin" && <AdminDashboard data={data} navigate={navigate} />}
    </AppFrame>
  );
}

function addCsrf(formData, token) {
  formData.set("csrf_token", token);
  return formData;
}

async function postAction(path, token, navigate, redirect = "/dashboard") {
  const formData = addCsrf(new FormData(), token);
  await submitForm(path, formData);
  navigate(redirect, { replace: true });
  navigate(0);
}

function PatientDashboard({ data, navigate }) {
  const [roleRequest, setRoleRequest] = useState(data.user.role_request);

  async function applyDoctor() {
    await postAction("/apply_doctor", data.csrf_token, navigate);
    setRoleRequest("doctor");
  }

  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-2xl font-semibold">我的心理医生</h2>
              <p className="mt-2 text-sm text-muted">绑定后，医生只能看到你授权分享的报告。</p>
            </div>
            <AnchorButton to="/doctors" variant="secondary">寻找医生</AnchorButton>
          </div>
          <div className="mt-6 grid grid-cols-1 gap-3">
            {data.binds?.length ? data.binds.map((bind) => (
              <div key={bind.id} className="rounded-lg border border-ink/10 bg-paper/60 p-4">
                <p className="font-medium">{bind.doctor.display_name}</p>
                <p className="text-sm text-muted">{bind.status === "bound" ? "已绑定" : "等待医生确认"}</p>
              </div>
            )) : <EmptyState>还没有绑定医生。</EmptyState>}
          </div>
        </Card>
        <Card className="bg-ink text-paper">
          <p className="text-sm uppercase tracking-[0.2em] text-paper/50">Assessment</p>
          <h2 className="mt-3 text-3xl font-semibold">患者 AI Agent</h2>
          <p className="mt-3 text-sm leading-6 text-paper/70">先由 AI 推荐量表，再完成作答、计分与报告生成，报告默认仅自己可见。</p>
          <AnchorButton to="/assessment" className="mt-6 !bg-paper !text-black hover:!bg-white">
            启动患者 AI Agent
          </AnchorButton>
        </Card>
      </div>
      {((data.progress || []).length > 0 || (data.pending_requests || []).length > 0) && (
        <Card className="border-copper/25 bg-copper/5">
          <div className="flex items-center gap-2">
            <Activity size={18} className="text-copper" />
            <h2 className="text-2xl font-semibold">我的咨询进程</h2>
          </div>
          <p className="mt-2 text-sm text-muted">这是你和咨询师正在一起推进的工作概览。</p>

          {(data.pending_requests || []).length > 0 && (
            <div className="mt-5 rounded-lg border border-copper/30 bg-white/55 p-4">
              <div className="flex items-center gap-2 text-sm font-medium text-copper">
                <ClipboardList size={16} /> 咨询师请你完成的复测
              </div>
              <div className="mt-3 grid gap-2">
                {data.pending_requests.map((r) => (
                  <div key={r.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/60 p-3">
                    <div className="min-w-0 flex-1">
                      <p className="break-words text-sm font-medium">{r.title}</p>
                      <p className="mt-0.5 break-words text-xs text-muted">来自 {r.doctor_name}{r.case_title ? ` · 个案「${r.case_title}」` : ""}{r.note ? ` · ${r.note}` : ""}</p>
                    </div>
                    <AnchorButton to="/assessment" variant="copper" className="shrink-0 px-3 py-1.5 text-xs">去完成</AnchorButton>
                  </div>
                ))}
              </div>
            </div>
          )}

          {(data.progress || []).length > 0 && (
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {data.progress.map((p, idx) => (
                <div key={idx} className="rounded-lg border border-ink/10 bg-white/55 p-4">
                  <p className="font-medium">{p.title}</p>
                  <p className="mt-1 text-xs text-muted">咨询师 {p.doctor_name} · {p.phase_label}</p>
                  {p.goal_total > 0 && (
                    <>
                      <div className="mt-3 h-2 overflow-hidden rounded-full bg-ink/10">
                        <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${p.goal_progress}%` }} />
                      </div>
                      <p className="mt-1 text-xs text-muted">目标整体进展 {p.goal_progress}%</p>
                    </>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      <Card>
        <h2 className="text-2xl font-semibold">历史报告</h2>
        <div className="mt-6 overflow-hidden rounded-lg border border-ink/10">
          {(data.reports || []).length ? data.reports.map((report) => (
            <div key={report.id} className="grid gap-4 border-b border-ink/10 bg-white/45 p-4 last:border-b-0 md:grid-cols-[1fr_auto_auto] md:items-center">
              <div>
                <p className="font-medium">{report.created_at}</p>
                <p className="text-sm text-muted">{report.is_shared ? "已向医生公开" : "仅自己可见"}</p>
              </div>
              <AnchorButton to={`/reports/${report.id}`} variant="secondary">查看</AnchorButton>
              <Button type="button" variant={report.is_shared ? "secondary" : "copper"} onClick={() => postAction(`/share_report/${report.id}`, data.csrf_token, navigate)}>
                {report.is_shared ? "取消分享" : "授权分享"}
              </Button>
            </div>
          )) : <p className="p-4 text-sm text-muted">暂无报告。</p>}
        </div>
      </Card>
      <Card>
        {roleRequest !== "doctor" ? (
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-semibold">我是执业咨询师</h2>
              <p className="mt-1 text-sm text-muted">成为平台认证的心理咨询师，在这座港湾，用你的专业作舟，渡人，亦渡己。</p>
            </div>
            <Button type="button" variant="secondary" onClick={applyDoctor}>申请认证</Button>
          </div>
        ) : <p className="text-sm text-muted">心理咨询师资质审核中。</p>}
      </Card>
    </motion.div>
  );
}

function DoctorDashboard({ data, navigate }) {
  const user = data.user;
  const [profileEditorOpen, setProfileEditorOpen] = useState(false);
  const [profileError, setProfileError] = useState("");

  async function saveProfile(event) {
    event.preventDefault();
    const formData = addCsrf(new FormData(event.currentTarget), data.csrf_token);
    setProfileError("");
    try {
      await submitForm("/doctor_profile/update", formData);
      setProfileEditorOpen(false);
      navigate(0);
    } catch (error) {
      setProfileError(error.message || "资料保存失败");
    }
  }

  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="mb-1 grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(460px,540px)] lg:items-start">
        <div className="max-w-3xl">
          <p className="mb-3 text-sm font-medium uppercase tracking-[0.22em] text-copper">{roleLabel(user.role)}</p>
          <h1 className="text-balance text-4xl font-semibold tracking-tight text-ink sm:text-6xl">{user.display_name} 的工作台</h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-muted sm:text-lg">在这里处理绑定申请、查看来访者档案和跟进个案。</p>
        </div>
        <Card className="p-4">
          <div className="flex items-start justify-between gap-3 border-b border-ink/10 pb-3">
            <div className="min-w-0">
              <p className="text-[10px] uppercase tracking-[0.18em] text-copper">Profile</p>
              <h2 className="mt-1 text-lg font-semibold">公开资料</h2>
              <p className="mt-1 text-xs leading-5 text-muted">来访者可见的咨询师展示页。</p>
            </div>
            <Button
              type="button"
              variant="secondary"
              className="shrink-0 gap-2 px-3 py-2 text-xs"
              onClick={() => {
                setProfileError("");
                setProfileEditorOpen(true);
              }}
            >
              <PencilLine size={15} />
              编辑资料
            </Button>
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            <ProfileField label="学位" value={user.doctor_degree} />
            <ProfileField label="工作地点" value={user.doctor_workplace} />
            <ProfileField label="头衔" value={user.doctor_title} />
            <ProfileField label="擅长方向" value={user.doctor_specialty} />
            <div className="sm:col-span-2 xl:col-span-4">
              <ProfileField label="简介" value={user.doctor_bio} multiline />
            </div>
          </div>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[.86fr_1.14fr]">
        <div className="grid content-start gap-6">
          <Card className="bg-ink text-paper">
            <p className="text-sm uppercase tracking-[0.2em] text-paper/50">Copilot</p>
            <h2 className="mt-3 text-3xl font-semibold">您的AI助理</h2>
            <p className="mt-3 text-sm leading-6 text-paper/70">按需选择知识库、论文检索、来访者和报告上下文，生成可审计的临床辅助建议。</p>
            <AnchorButton to="/copilot" className="mt-6 !bg-paper !text-black hover:!bg-white">
              启动 Copilot
            </AnchorButton>
          </Card>
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-semibold">我的知识库</h2>
                <p className="mt-2 text-sm text-muted">沉淀个人临床经验，供 AI 助理检索和日常复盘使用。</p>
              </div>
              <AnchorButton to="/knowledge-base" variant="secondary">进入知识库</AnchorButton>
            </div>
          </Card>
          <Card className="border-copper/25 bg-copper/5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-sm uppercase tracking-[0.2em] text-copper">Mind Academy</p>
                <h2 className="mt-2 text-2xl font-semibold">心智书院</h2>
                <p className="mt-2 text-sm text-muted">阅读同行公开文章，关注作者，并将有价值内容收录回自己的知识库。</p>
              </div>
              <AnchorButton to="/academy" variant="copper">进入书院</AnchorButton>
            </div>
          </Card>
        </div>
        <CaseBoard data={data} navigate={navigate} />
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-2xl font-semibold">待处理申请</h2>
          <div className="mt-6 grid grid-cols-1 gap-3">
            {(data.pending_binds || []).length ? data.pending_binds.map((bind) => (
              <div key={bind.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{bind.patient.display_name}</p>
                  <p className="break-all text-sm text-muted">{bind.patient.account_email}</p>
                </div>
                <Button type="button" variant="copper" onClick={() => postAction(`/accept_patient/${bind.id}`, data.csrf_token, navigate)}>同意</Button>
              </div>
            )) : <EmptyState>暂无新的申请。</EmptyState>}
          </div>
        </Card>
        <Card>
          <h2 className="text-2xl font-semibold">我的来访者</h2>
          <div className="mt-6 grid grid-cols-1 gap-3">
            {(data.bound_patients || []).length ? data.bound_patients.map((bind) => (
              <div key={bind.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{bind.patient.display_name}</p>
                  <p className="break-all text-sm text-muted">{bind.patient.account_email}</p>
                </div>
                <AnchorButton to={`/patients/${bind.patient.id}`} variant="secondary">查看档案</AnchorButton>
              </div>
            )) : <EmptyState>暂无绑定患者。</EmptyState>}
          </div>
        </Card>
      </div>

      {profileEditorOpen && (
        <div
          className="fixed inset-0 z-[90] bg-ink/40 backdrop-blur-sm"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setProfileEditorOpen(false);
            }
          }}
        >
          <div className="mx-auto flex min-h-screen w-full max-w-3xl items-center px-4 py-10">
            <Card className="w-full border-ink/15 bg-paper p-0 shadow-lift">
              <div className="flex items-start justify-between gap-4 border-b border-ink/10 px-6 py-5">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">Edit Profile</p>
                  <h2 className="mt-2 text-2xl font-semibold">编辑公开资料</h2>
                  <p className="mt-2 text-sm text-muted">修改后会同步到患者可见的医生资料页。</p>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <Button type="submit" form="doctor-profile-form">保存资料</Button>
                  <Button type="button" variant="secondary" className="gap-2" onClick={() => setProfileEditorOpen(false)}>
                    <X size={16} />
                    关闭
                  </Button>
                </div>
              </div>
              {profileError && (
                <div className="mx-6 mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                  {profileError}
                </div>
              )}
              <form id="doctor-profile-form" onSubmit={saveProfile} className="grid gap-4 px-6 py-6">
                <Input label="学位" name="doctor_degree" defaultValue={user.doctor_degree} placeholder="应用心理学硕士" />
                <Input label="工作地点" name="doctor_workplace" defaultValue={user.doctor_workplace} placeholder="医院心理科 / 咨询中心" />
                <Input label="头衔" name="doctor_title" defaultValue={user.doctor_title} placeholder="心理咨询师 / 主治医师" />
                <Input label="擅长方向" name="doctor_specialty" defaultValue={user.doctor_specialty} placeholder="焦虑、抑郁、睡眠问题" />
                <TextArea label="简介" name="doctor_bio" defaultValue={user.doctor_bio} placeholder="用于患者选择医生时展示" />
              </form>
            </Card>
          </div>
        </div>
      )}
    </motion.div>
  );
}

const CASE_RISK_BADGE = {
  none: "bg-emerald-50 text-emerald-700",
  low: "bg-amber-50 text-amber-700",
  medium: "bg-orange-100 text-orange-700",
  high: "bg-red-100 text-red-700"
};

function CaseBoard({ data, navigate }) {
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState("");
  const cases = data.cases || [];
  const boundPatients = data.bound_patients || [];
  const activeCases = cases.filter((item) => item.status !== "closed");
  const closedCount = cases.length - activeCases.length;

  async function submitCase(event) {
    event.preventDefault();
    setFormError("");
    const formData = new FormData(event.currentTarget);
    formData.set("csrf_token", data.csrf_token);
    if (!formData.get("patient_id")) {
      setFormError("请选择来访者。");
      return;
    }
    try {
      const result = await createCase(formData);
      setCreating(false);
      navigate(`/cases/${result.case.id}`);
    } catch (err) {
      setFormError(err.message || "创建个案失败");
    }
  }

  return (
    <Card className="min-h-[24rem]">
      <div className="flex flex-col h-full min-h-[20rem]">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-sm uppercase tracking-[0.2em] text-copper">Case Tracking</p>
            <h2 className="mt-2 text-2xl font-semibold">个案跟踪</h2>
            <p className="mt-2 text-sm leading-6 text-muted">从建案到结案的全周期主线，量表、目标、会谈与风险都汇入同一条时间轴。</p>
          </div>
          <Button type="button" variant="copper" className="shrink-0 gap-2" onClick={() => { setFormError(""); setCreating(true); }}>
            <FolderPlus size={16} /> 新建个案
          </Button>
        </div>

        <div className="mt-5 grid grid-cols-1 flex-1 content-start gap-3">
          {activeCases.length ? activeCases.map((item) => (
            <button
              key={item.id}
              onClick={() => navigate(`/cases/${item.id}`)}
              className="group flex items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/55 p-4 text-left transition hover:border-ink/30 hover:bg-white/80"
            >
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="truncate font-medium">{item.title}</p>
                  <span className={`rounded-full px-2 py-0.5 text-xs ${CASE_RISK_BADGE[item.risk_level] || CASE_RISK_BADGE.none}`}>{item.risk_label}</span>
                </div>
                <p className="mt-1 text-xs text-muted">
                  {item.patient?.display_name || "未知来访者"} · {item.status_label} · 评估 {item.assessment_count ?? 0} · 目标 {item.goal_count} · 会谈 {item.session_count}
                  {item.last_session_at ? ` · 最近 ${item.last_session_at}` : ""}
                </p>
              </div>
              <ChevronRight size={18} className="shrink-0 text-muted transition group-hover:translate-x-0.5 group-hover:text-ink" />
            </button>
          )) : <EmptyState>还没有进行中的个案。点击右上角，为一位来访者建立第一个个案档案。</EmptyState>}
        </div>
        {closedCount > 0 && <p className="mt-3 text-xs text-muted">另有 {closedCount} 个已结案个案。</p>}
      </div>

      {creating && (
        <div className="fixed inset-0 z-[90] bg-ink/40 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setCreating(false); }}>
          <div className="mx-auto flex min-h-screen w-full max-w-xl items-center px-4 py-10">
            <Card className="w-full border-ink/15 bg-paper p-0 shadow-lift">
              <div className="flex items-start justify-between gap-4 border-b border-ink/10 px-6 py-5">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">New Case</p>
                  <h2 className="mt-2 text-2xl font-semibold">新建个案</h2>
                </div>
                <Button type="button" variant="secondary" className="gap-2" onClick={() => setCreating(false)}><X size={16} /> 关闭</Button>
              </div>
              {formError && <div className="mx-6 mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{formError}</div>}
              <form onSubmit={submitCase} className="grid gap-4 px-6 py-6">
                <label className="block text-sm text-muted">
                  <span className="mb-2 block">选择来访者</span>
                  <select name="patient_id" defaultValue="" className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none focus:border-ink/40">
                    <option value="" disabled>请选择已绑定的来访者</option>
                    {boundPatients.map((bind) => (
                      <option key={bind.patient.id} value={bind.patient.id}>{bind.patient.display_name} · {bind.patient.account_email}</option>
                    ))}
                  </select>
                </label>
                {!boundPatients.length && <p className="text-xs text-muted">暂无绑定来访者，请先在「我的来访者」中接受绑定申请。</p>}
                <Input label="个案标题" name="title" placeholder="例如：焦虑与睡眠困扰" required />
                <TextArea label="主诉（可选）" name="presenting_problem" rows={3} placeholder="来访者本次寻求帮助的核心困扰" />
                <Button type="submit" variant="copper" disabled={!boundPatients.length}>建立个案</Button>
              </form>
            </Card>
          </div>
        </div>
      )}
    </Card>
  );
}

function ProfileField({ label, value, multiline = false }) {
  return (
    <div className="min-w-0 rounded-lg border border-ink/10 bg-white/45 px-3 py-2.5">
      <p className="text-[10px] uppercase tracking-[0.16em] text-copper">{label}</p>
      <p
        className={`mt-1 min-w-0 text-sm leading-5 text-ink ${multiline ? "line-clamp-2" : "line-clamp-1"}`}
        title={value || "未填写"}
      >
        {value || "未填写"}
      </p>
    </div>
  );
}

function AdminDashboard({ data, navigate }) {
  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-[1.1fr_.9fr]">
        <Card>
          <h2 className="text-2xl font-semibold">咨询师资质审批</h2>
          <div className="mt-6 grid grid-cols-1 gap-3">
            {(data.doctor_applicants || []).length ? data.doctor_applicants.map((applicant) => (
              <div key={applicant.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{applicant.display_name}</p>
                  <p className="break-all text-sm text-muted">{applicant.account_email}</p>
                </div>
                <Button type="button" variant="copper" onClick={() => postAction(`/approve_doctor/${applicant.id}`, data.csrf_token, navigate)}>予以通过</Button>
              </div>
            )) : <EmptyState>暂无待审批申请。</EmptyState>}
          </div>
        </Card>
        <Card className="border-copper/25 bg-copper/5">
          <p className="text-sm uppercase tracking-[0.2em] text-copper">Academy Ops</p>
          <h2 className="mt-2 text-2xl font-semibold">心智书院管理</h2>
          <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg border border-ink/10 bg-white/45 p-3">
              <p className="text-muted">公开文章</p>
              <p className="mt-1 text-xl font-semibold">{data.academy_summary?.approved_articles || 0}</p>
            </div>
            <div className="rounded-lg border border-ink/10 bg-white/45 p-3">
              <p className="text-muted">访问量</p>
              <p className="mt-1 text-xl font-semibold">{data.academy_summary?.total_views || 0}</p>
            </div>
            <div className="rounded-lg border border-ink/10 bg-white/45 p-3">
              <p className="text-muted">收录量</p>
              <p className="mt-1 text-xl font-semibold">{data.academy_summary?.collections || 0}</p>
            </div>
            <div className="rounded-lg border border-ink/10 bg-white/45 p-3">
              <p className="text-muted">关注量</p>
              <p className="mt-1 text-xl font-semibold">{data.academy_summary?.follows || 0}</p>
            </div>
          </div>
          <p className="mt-4 text-sm leading-6 text-muted">管理规则：仅管理公开空间；移除文章会从书院下架并保留审计记录，不删除咨询师私人知识库原文。</p>
          <AnchorButton to="/admin/academy" variant="copper" className="mt-5">进入管理</AnchorButton>
        </Card>
      </div>
    </motion.div>
  );
}

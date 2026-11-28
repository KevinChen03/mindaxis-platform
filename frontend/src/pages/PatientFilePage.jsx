import { useNavigate, useParams, Link } from "react-router-dom";
import { getPatientFile, submitForm } from "../api";
import { formDataFromEvent, useAsyncData } from "../hooks";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, Input, LoadingScreen, SectionTitle, TextArea } from "../ui";

export default function PatientFilePage() {
  const { patientId } = useParams();
  const navigate = useNavigate();
  const { loading, data, error } = useAsyncData(() => getPatientFile(patientId), [patientId]);

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  async function updateProfile(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    await submitForm(`/update_patient_profile/${data.patient.id}`, formData);
    navigate(0);
  }

  async function saveNote(event, reportId) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    await submitForm(`/save_note/${reportId}`, formData);
    navigate(0);
  }

  return (
    <AppFrame>
      <SectionTitle eyebrow="Patient File" title={data.patient.display_name} subtitle="患者资料、授权报告和医生督导笔记集中维护。" />

      <Card className="mb-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-semibold">该来访者的个案</h2>
            <p className="mt-2 text-sm text-muted">以个案为主线组织评估、目标、会谈与风险。</p>
          </div>
          <AnchorButton to="/dashboard" variant="secondary">在工作台新建个案</AnchorButton>
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {(data.cases || []).length ? data.cases.map((item) => (
            <Link key={item.id} to={`/cases/${item.id}`} className="rounded-lg border border-ink/10 bg-white/55 p-4 transition hover:border-ink/30 hover:bg-white/80">
              <div className="flex items-center justify-between gap-2">
                <p className="font-medium">{item.title}</p>
                <span className="rounded-full bg-ink/10 px-2 py-0.5 text-xs text-ink">{item.status_label}</span>
              </div>
              <p className="mt-1 text-xs text-muted">{item.phase_label} · 评估 {item.assessment_count ?? 0} · 目标 {item.goal_count} · 会谈 {item.session_count}</p>
            </Link>
          )) : <EmptyState>该来访者还没有个案，去工作台为 TA 建立第一个个案档案。</EmptyState>}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[.9fr_1.1fr]">
        <Card>
          <h2 className="text-2xl font-semibold">基础资料</h2>
          <form onSubmit={updateProfile} className="mt-6 grid gap-4">
            <Input label="昵称" name="nickname" defaultValue={data.patient.nickname} />
            <Input label="年龄" name="age" type="number" defaultValue={data.patient.age} />
            <Input label="性别" name="gender" defaultValue={data.patient.gender} />
            <Input label="电话" name="phone" type="tel" defaultValue={data.patient.phone} />
            <Input label="邮箱" name="email" type="email" defaultValue={data.patient.email} />
            <Input label="身份备注" name="identity_info" defaultValue={data.patient.identity_info} />
            <Button type="submit" variant="secondary">更新资料</Button>
          </form>
        </Card>
        <Card>
          <h2 className="text-2xl font-semibold">测评报告与督导笔记</h2>
          <div className="mt-6 grid gap-4">
            {(data.reports || []).length ? data.reports.map((report) => {
              const note = data.report_notes?.[String(report.id)] || {};
              return (
                <div key={report.id} className="rounded-lg border border-ink/10 bg-white/50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="font-medium">{report.created_at} 测评报告</p>
                      <p className="text-sm text-muted">{note.note_content ? "已有笔记" : "待记录"}</p>
                    </div>
                    <AnchorButton to={`/reports/${report.id}`} variant="secondary">全屏查看</AnchorButton>
                  </div>
                  <p className="mt-4 max-h-44 overflow-y-auto whitespace-pre-wrap rounded-lg bg-paper/70 p-4 text-sm leading-6 text-muted scrollbar-thin">
                    {report.excerpt}{report.content.length > 800 ? "..." : ""}
                  </p>
                  <form onSubmit={(event) => saveNote(event, report.id)} className="mt-4 grid gap-3">
                    {note.updated_at && <p className="text-xs text-muted">最后更新：{note.updated_at}</p>}
                    <TextArea label="临床督导笔记" name="note_content" defaultValue={note.note_content || ""} rows={5} />
                    <Button type="submit" variant="secondary">保存笔记</Button>
                  </form>
                </div>
              );
            }) : <EmptyState>暂无授权分享的报告。</EmptyState>}
          </div>
        </Card>
      </div>
    </AppFrame>
  );
}

import { BookOpen, Database, FileText, Send, UserRound, FolderKanban, BookmarkPlus } from "lucide-react";
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { getCopilotContext, queryCopilot, pinCaseKnowledge } from "../api";
import { useAsyncData } from "../hooks";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, LoadingScreen, SectionTitle, TextArea, cx } from "../ui";

function SourceList({ title, items, kind, onPin, pinnedIds }) {
  if (!items?.length) return null;
  return (
    <Card>
      <h3 className="text-xl font-semibold">{title}</h3>
      <div className="mt-4 grid grid-cols-1 gap-3">
        {items.map((item, index) => (
          <div key={item.id || item.url || index} className="rounded-lg border border-ink/10 bg-white/45 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="min-w-0 break-words font-medium">{item.title || "未命名资料"}</p>
              {kind === "knowledge" && <span className="rounded-full bg-blue/10 px-2 py-1 text-xs text-blue">{item.category || "知识库"}</span>}
            </div>
            {kind === "knowledge" && (
              <p className="mt-1 text-xs text-muted">{item.author || "未署名"} · {item.tags || "未打标签"}</p>
            )}
            <p className="mt-3 text-sm leading-6 text-muted">{item.excerpt || item.snippet}</p>
            {item.url && (
              <a className="mt-3 inline-block text-sm text-blue underline" href={item.url} target="_blank" rel="noreferrer">
                打开来源
              </a>
            )}
            {kind === "knowledge" && onPin && item.id && (
              <button
                onClick={() => onPin(item.id)}
                disabled={pinnedIds.has(item.id)}
                className="mt-3 inline-flex items-center gap-1 rounded-full border border-copper/40 px-3 py-1.5 text-xs text-copper transition hover:bg-copper/10 disabled:opacity-50"
              >
                <BookmarkPlus size={13} /> {pinnedIds.has(item.id) ? "已存入个案" : "存入本个案"}
              </button>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
}

export default function CopilotPage() {
  const { loading, data, error } = useAsyncData(getCopilotContext, []);
  const [searchParams] = useSearchParams();
  const [prompt, setPrompt] = useState("");
  const [useKnowledge, setUseKnowledge] = useState(false);
  const [usePapers, setUsePapers] = useState(false);
  const [caseId, setCaseId] = useState(searchParams.get("case_id") || "");
  const [patientId, setPatientId] = useState("");
  const [reportId, setReportId] = useState("");
  const [knowledgeQuery, setKnowledgeQuery] = useState("");
  const [paperQuery, setPaperQuery] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState({ knowledge: [], papers: [] });
  const [contextUsed, setContextUsed] = useState(null);
  const [pinnedIds, setPinnedIds] = useState(new Set());

  const patients = data?.patients || [];
  const cases = data?.cases || [];
  const selectedCase = useMemo(
    () => cases.find((item) => String(item.id) === String(caseId)),
    [cases, caseId]
  );
  const selectedPatient = useMemo(
    () => patients.find((patient) => String(patient.id) === String(patientId)),
    [patients, patientId]
  );
  const reports = selectedPatient?.reports || [];

  async function pinKnowledge(itemId) {
    if (!caseId) return;
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("knowledge_item_id", String(itemId));
    try {
      await pinCaseKnowledge(caseId, formData);
      setPinnedIds((prev) => new Set(prev).add(itemId));
    } catch (err) {
      setMessage(err.message);
    }
  }

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    if (!prompt.trim()) {
      setMessage("请输入需要 Copilot 协助的问题。");
      return;
    }
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("prompt", prompt);
    formData.set("use_knowledge", useKnowledge ? "true" : "false");
    formData.set("use_papers", usePapers ? "true" : "false");
    formData.set("patient_id", patientId || "0");
    formData.set("report_id", reportId || "0");
    formData.set("case_id", caseId || "0");
    formData.set("knowledge_query", knowledgeQuery);
    formData.set("paper_query", paperQuery);

    setSubmitting(true);
    try {
      const result = await queryCopilot(formData);
      setAnswer(result.answer || "");
      setSources(result.sources || { knowledge: [], papers: [] });
      setContextUsed(result.context_used || null);
      setMessage("Copilot 已完成本次分析。");
    } catch (err) {
      setMessage(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle
        eyebrow="Dr. Copilot"
        title="临床 Copilot"
        subtitle="由咨询师显式选择上下文来源后生成辅助建议，所有患者和报告访问都会走平台授权与审计。"
      />

      <div className="mb-6 flex flex-wrap gap-3">
        <AnchorButton to="/dashboard" variant="secondary">返回工作台</AnchorButton>
        <AnchorButton to="/knowledge-base" variant="secondary">我的知识库</AnchorButton>
      </div>

      {message && (
        <div className="mb-5 rounded-lg border border-ink/10 bg-white/65 px-4 py-3 text-sm text-muted">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[390px_1fr]">
        <div className="grid content-start gap-6">
          <Card>
            <h2 className="text-xl font-semibold">上下文选项</h2>
            <div className="mt-5 grid gap-3">
              <label className={cx("flex items-start gap-3 rounded-lg border p-4 transition", useKnowledge ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45")}>
                <input type="checkbox" checked={useKnowledge} onChange={(event) => setUseKnowledge(event.target.checked)} className="mt-1" />
                <span>
                  <span className="flex items-center gap-2 font-medium"><Database size={16} /> 检索我的知识库</span>
                  <span className="mt-1 block text-xs leading-5 text-muted">只检索你自己的知识条目和已收录文章。</span>
                </span>
              </label>
              {useKnowledge && (
                <input
                  value={knowledgeQuery}
                  onChange={(event) => setKnowledgeQuery(event.target.value)}
                  placeholder="知识库关键词，留空则使用医生问题"
                  className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-sm text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                />
              )}

              <label className={cx("flex items-start gap-3 rounded-lg border p-4 transition", usePapers ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45")}>
                <input type="checkbox" checked={usePapers} onChange={(event) => setUsePapers(event.target.checked)} className="mt-1" />
                <span>
                  <span className="flex items-center gap-2 font-medium"><BookOpen size={16} /> 查询论文/指南</span>
                  <span className="mt-1 block text-xs leading-5 text-muted">用于补充外部研究线索，网络不可用时会自动降级。</span>
                </span>
              </label>
              {usePapers && (
                <input
                  value={paperQuery}
                  onChange={(event) => setPaperQuery(event.target.value)}
                  placeholder="论文或指南关键词，留空则使用医生问题"
                  className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-sm text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                />
              )}
            </div>
          </Card>

          <Card>
            <h2 className="text-xl font-semibold">个案档案</h2>
            <p className="mt-2 text-xs leading-5 text-muted">选定个案后，Copilot 会带上它的目标、分数趋势与会谈进展（结构化信息，不含逐字内容）。</p>
            <label className="mt-4 block text-sm text-muted">
              <span className="mb-2 flex items-center gap-2"><FolderKanban size={16} /> 指定个案</span>
              <select
                value={caseId}
                onChange={(event) => setCaseId(event.target.value)}
                className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
              >
                <option value="">不指定</option>
                {cases.map((item) => (
                  <option key={item.id} value={item.id}>{item.title} · {item.patient?.display_name || ""}（{item.status_label}）</option>
                ))}
              </select>
            </label>
            {selectedCase && (
              <div className="mt-3 rounded-lg border border-copper/30 bg-copper/5 px-3 py-2 text-xs text-ink">
                已挂载个案「{selectedCase.title}」：目标 {selectedCase.goal_count} · 会谈 {selectedCase.session_count} · 风险 {selectedCase.risk_label}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="text-xl font-semibold">来访者与报告</h2>
            <div className="mt-5 grid gap-4">
              <label className="block text-sm text-muted">
                <span className="mb-2 flex items-center gap-2"><UserRound size={16} /> 指定来访者</span>
                <select
                  value={patientId}
                  onChange={(event) => {
                    setPatientId(event.target.value);
                    setReportId("");
                  }}
                  className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                >
                  <option value="">不指定</option>
                  {patients.map((patient) => (
                    <option key={patient.id} value={patient.id}>{patient.display_name} · {patient.account_email}</option>
                  ))}
                </select>
              </label>
              <label className="block text-sm text-muted">
                <span className="mb-2 flex items-center gap-2"><FileText size={16} /> 指定报告</span>
                <select
                  value={reportId}
                  onChange={(event) => setReportId(event.target.value)}
                  disabled={!selectedPatient}
                  className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition disabled:opacity-60 focus:border-ink/40 focus:bg-white"
                >
                  <option value="">不指定</option>
                  {reports.map((report) => (
                    <option key={report.id} value={report.id}>{report.created_at_full || report.created_at} 测评报告</option>
                  ))}
                </select>
              </label>
            </div>
          </Card>

          <Card>
            <h2 className="text-xl font-semibold">最近知识</h2>
            <div className="mt-4 grid gap-2">
              {(data.recent_knowledge || []).length ? data.recent_knowledge.map((item) => (
                <div key={item.id} className="rounded-lg border border-ink/10 bg-white/45 p-3">
                  <p className="text-sm font-medium">{item.title}</p>
                  <p className="mt-1 text-xs text-muted">{item.category} · {item.updated_at}</p>
                </div>
              )) : <EmptyState>暂无知识条目。</EmptyState>}
            </div>
          </Card>
        </div>

        <div className="grid gap-6">
          <Card>
            <form onSubmit={handleSubmit} className="grid gap-4">
              <TextArea
                label="医生问题"
                name="prompt"
                rows={7}
                value={prompt}
                onChange={(event) => setPrompt(event.target.value)}
                placeholder="例如：结合这份报告，下一次咨询应优先评估哪些风险和治疗目标？"
              />
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm text-muted">
                  当前选择：{selectedCase ? "个案 " : ""}{useKnowledge ? "知识库 " : ""}{usePapers ? "论文/指南 " : ""}{selectedPatient ? "来访者 " : ""}{reportId ? "报告" : ""}{(!selectedCase && !useKnowledge && !usePapers && !selectedPatient && !reportId) ? "仅通用问题" : ""}
                </p>
                <Button type="submit" disabled={submitting} className="gap-2">
                  <Send size={16} />
                  {submitting ? "分析中..." : "发送给 Copilot"}
                </Button>
              </div>
            </form>
          </Card>

          {answer ? (
            <Card>
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-4">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">Answer</p>
                  <h2 className="mt-2 text-2xl font-semibold">辅助建议</h2>
                </div>
                {contextUsed?.paper_error && <span className="rounded-full bg-red-50 px-3 py-1 text-xs text-red-700">论文检索降级</span>}
              </div>
              <article className="mt-5 whitespace-pre-wrap text-base leading-8 text-ink/85">{answer}</article>
            </Card>
          ) : (
            <EmptyState>选择需要的上下文并输入问题后，Copilot 会在这里返回结果。</EmptyState>
          )}

          <SourceList title="知识库来源" items={sources.knowledge} kind="knowledge" onPin={caseId ? pinKnowledge : null} pinnedIds={pinnedIds} />
          <SourceList title="论文/指南来源" items={sources.papers} kind="paper" />
        </div>
      </div>
    </AppFrame>
  );
}

import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Brain, CheckCircle2, ClipboardList, Layers3, MessageSquareText, Sparkles } from "lucide-react";
import { getAssessment, recommendAssessment, submitAssessment } from "../api";
import { useAsyncData } from "../hooks";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, LoadingScreen, SectionTitle, cx } from "../ui";

function fieldValue(field, value) {
  if (field.type === "number") {
    if (value === "" || value === undefined || value === null) return "";
    const number = Number(value);
    return Number.isFinite(number) ? number : "";
  }
  return value || "";
}

function ResultSummary({ result, onViewReport }) {
  if (!result) return null;
  const details = result.details || {};
  return (
    <Card className="border-moss/25 bg-moss/5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.2em] text-moss">Result</p>
          <h2 className="mt-2 text-2xl font-semibold">{result.title}</h2>
          <p className="mt-2 text-sm text-muted">{result.severity || "已完成计分"}</p>
        </div>
        {result.score !== null && result.score !== undefined && (
          <span className="rounded-full bg-ink px-4 py-2 text-sm text-paper">
            {Number.isInteger(result.score) ? result.score : Number(result.score).toFixed(1)}
          </span>
        )}
      </div>
      {details.recommendation && <p className="mt-4 text-sm leading-6 text-muted">{details.recommendation}</p>}
      {(details.alerts || []).length > 0 && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm leading-6 text-red-700">
          {details.alerts.join("；")}
        </div>
      )}
      <Button type="button" onClick={onViewReport} className="mt-5">查看完整报告</Button>
    </Card>
  );
}

export default function AssessmentPage() {
  const navigate = useNavigate();
  const { loading, data, error } = useAsyncData(getAssessment, []);
  const [selectedTool, setSelectedTool] = useState("");
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [lastResult, setLastResult] = useState(null);
  const [lastReportId, setLastReportId] = useState(null);
  const [concern, setConcern] = useState("");
  const [recommendations, setRecommendations] = useState([]);
  const [activeRequestId, setActiveRequestId] = useState("");

  const questionnaires = data?.questionnaires || [];
  const featuredTools = data?.featured_tools || [];
  const selected = useMemo(() => {
    if (!questionnaires.length) return null;
    return questionnaires.find((item) => item.tool_name === selectedTool) || questionnaires[0];
  }, [questionnaires, selectedTool]);

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  const activeTool = selected?.tool_name || "";
  const isManual = selected?.type === "manual_score" || selected?.type === "manual_domains";
  const activeAnswers = answers[activeTool] || {};

  function updateQuestion(questionId, value) {
    setAnswers((current) => ({
      ...current,
      [activeTool]: {
        ...(current[activeTool] || {}),
        [questionId]: { value }
      }
    }));
  }

  function updateField(fieldId, value) {
    setAnswers((current) => ({
      ...current,
      [activeTool]: {
        ...(current[activeTool] || {}),
        [fieldId]: value
      }
    }));
  }

  function validateAnswers() {
    if (!selected) return false;
    if (isManual) {
      const missing = (selected.fields || []).some((field) => field.required !== false && fieldValue(field, activeAnswers[field.id]) === "");
      if (missing) {
        setMessage("请先完成必填结果录入。");
        return false;
      }
      return true;
    }
    const missing = (selected.questions || []).some((question) => activeAnswers[question.id]?.value === undefined);
    if (missing) {
      setMessage("请先完成当前量表的全部题目。");
      return false;
    }
    return true;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    if (!validateAnswers()) return;

    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("tool_name", activeTool);
    formData.set("answers_json", JSON.stringify(activeAnswers));
    formData.set("request_id", activeRequestId || "0");

    setSubmitting(true);
    try {
      const result = await submitAssessment(formData);
      setLastResult(result.assessment_result);
      setLastReportId(result.report_id);
      setActiveRequestId("");
      setMessage(
        result.filed_into_case
          ? `测评完成，已自动归档到咨询进程「${result.filed_into_case.title}」并同步给你的咨询师。`
          : "测评已完成，报告已保存到你的历史报告。"
      );
    } catch (err) {
      setMessage(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRecommend(event) {
    event.preventDefault();
    setMessage("");
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("concern", concern);
    try {
      const result = await recommendAssessment(formData);
      setRecommendations(result.recommendations || []);
      if (result.recommendations?.[0]) {
        setSelectedTool(result.recommendations[0].tool_name);
      }
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle
        eyebrow="Patient Agent"
        title="患者 AI Agent"
        subtitle="先由 AI 推荐量表，再完成作答、计分与报告生成。系统会保存结构化结果，默认仅自己可见。"
      />

      <div className="mb-6 flex flex-wrap gap-3">
        <AnchorButton to="/dashboard" variant="secondary">返回工作台</AnchorButton>
        {lastReportId && <AnchorButton to={`/reports/${lastReportId}`} variant="copper">查看最新报告</AnchorButton>}
      </div>

      {message && (
        <div className="mb-5 rounded-lg border border-ink/10 bg-white/65 px-4 py-3 text-sm text-muted">
          {message}
        </div>
      )}

      {(data.pending_requests || []).length > 0 && (
        <Card className="mb-6 border-copper/30 bg-copper/5">
          <div className="flex items-center gap-2">
            <ClipboardList size={18} className="text-copper" />
            <h2 className="text-xl font-semibold">咨询师请你完成的复测</h2>
          </div>
          <div className="mt-4 grid gap-2">
            {data.pending_requests.map((r) => (
              <div key={r.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/55 p-4">
                <div className="min-w-0 flex-1">
                  <p className="break-words font-medium">{r.title}</p>
                  <p className="mt-1 break-words text-xs text-muted">
                    来自 {r.doctor_name}{r.case_title ? ` · 个案「${r.case_title}」` : ""}{r.note ? ` · ${r.note}` : ""}
                  </p>
                </div>
                <Button
                  type="button"
                  variant="copper"
                  onClick={() => {
                    setSelectedTool(r.tool_name);
                    setActiveRequestId(String(r.id));
                    setMessage("");
                    setLastResult(null);
                    window.scrollTo({ top: 0, behavior: "smooth" });
                  }}
                >
                  去完成
                </Button>
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="grid gap-6 xl:grid-cols-[380px_1fr]">
        <div className="grid content-start gap-6">
          <Card className="bg-ink text-paper">
            <p className="text-sm uppercase tracking-[0.2em] text-paper/50">Patient Agent</p>
            <h2 className="mt-3 text-3xl font-semibold">量表推荐助手</h2>
            <p className="mt-3 text-sm leading-6 text-paper/70">先描述当前困扰，AI 会推荐适合的量表，再带你完成作答并生成报告。</p>
            <div className="mt-6 flex flex-wrap gap-2">
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-paper/80"><Sparkles size={14} /> 推荐</span>
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-paper/80"><MessageSquareText size={14} /> 对话</span>
              <span className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs text-paper/80"><ClipboardList size={14} /> 测评</span>
            </div>
          </Card>

          <Card>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-semibold">智能推荐</h2>
                <p className="mt-2 text-sm text-muted">输入你的困扰，系统会先给出优先推荐的量表任务。</p>
              </div>
              {featuredTools.length > 0 && (
                <span className="rounded-full bg-copper/10 px-3 py-1 text-xs text-copper">优先项 {featuredTools.length}</span>
              )}
            </div>
            <form onSubmit={handleRecommend} className="mt-5 grid gap-3 rounded-lg border border-ink/10 bg-white/35 p-4">
              <label className="block text-sm text-muted">
                <span className="mb-2 block">描述你的主要困扰</span>
                <textarea
                  value={concern}
                  onChange={(event) => setConcern(event.target.value)}
                  rows={3}
                  className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                  placeholder="例如：最近睡不着、总担心、做事没动力"
                />
              </label>
              <Button type="submit" variant="secondary" className="gap-2">
                <Sparkles size={16} />
                推荐量表
              </Button>
            </form>
            {(recommendations || []).length > 0 && (
              <div className="mt-4 grid gap-2">
                {recommendations.map((item, index) => (
                  <div key={item.tool_name} className="rounded-lg border border-ink/10 bg-white/45 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="font-medium">{index + 1}. {item.questionnaire?.title}</p>
                        <p className="mt-1 text-xs leading-5 text-muted">{item.reason}</p>
                      </div>
                      <Button
                        type="button"
                        variant="secondary"
                        className="shrink-0 px-3 py-2 text-xs"
                        onClick={() => {
                          setSelectedTool(item.tool_name);
                          setActiveRequestId("");
                          setMessage("");
                          setLastResult(null);
                        }}
                      >
                        选择
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="text-xl font-semibold">量表库</h2>
            <p className="mt-2 text-sm text-muted">推荐只是一个入口，你也可以直接切换到任意量表。</p>
            <div className="mt-5 grid max-h-[34rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
              {questionnaires.length ? questionnaires.map((item) => (
                <button
                  key={item.tool_name}
                  type="button"
                  onClick={() => {
                    setSelectedTool(item.tool_name);
                    setActiveRequestId("");
                    setMessage("");
                    setLastResult(null);
                  }}
                  className={cx(
                    "rounded-lg border p-4 text-left transition",
                    activeTool === item.tool_name ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45 hover:border-ink/30"
                  )}
                >
                  <span className="block font-medium">{item.title}</span>
                  <span className="mt-1 line-clamp-2 block text-xs leading-5 text-muted">{item.description}</span>
                </button>
              )) : <EmptyState>暂无可用测评。</EmptyState>}
            </div>
          </Card>
        </div>

        <div className="grid gap-6">
          <Card className="border-blue/20 bg-blue/5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="text-sm uppercase tracking-[0.2em] text-blue">Workflow</p>
                <h2 className="mt-2 text-2xl font-semibold">推荐 - 测评 - 报告</h2>
              </div>
              <div className="flex flex-wrap gap-2 text-xs text-muted">
                <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1"><Brain size={14} /> AI 推荐</span>
                <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1"><Layers3 size={14} /> 量表执行</span>
                <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1"><CheckCircle2 size={14} /> 报告生成</span>
              </div>
            </div>
          </Card>

          {lastResult && <ResultSummary result={lastResult} onViewReport={() => navigate(`/reports/${lastReportId}`)} />}

          {selected ? (
            <Card>
              <div className="border-b border-ink/10 pb-5">
                <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.type}</p>
                <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                <p className="mt-3 text-sm leading-6 text-muted">{selected.description}</p>
                {selected.source && <p className="mt-2 text-xs leading-5 text-muted">来源/授权：{selected.source}</p>}
              </div>

              <form onSubmit={handleSubmit} className="mt-6 grid gap-5">
                {isManual ? (
                  <>
                    <div className="rounded-lg border border-blue/15 bg-blue/5 p-4 text-sm leading-6 text-muted">
                      该工具涉及授权量表或专业施测材料。系统不展示受保护题目，只接收已合规获得的结果。
                      {selected.official_url && (
                        <a className="ml-1 text-blue underline" href={selected.official_url} target="_blank" rel="noreferrer">
                          {selected.official_label || "打开官方入口"}
                        </a>
                      )}
                    </div>
                    {(selected.fields || []).map((field) => (
                      <label key={field.id} className="block text-sm text-muted">
                        <span className="mb-2 block">{field.label}</span>
                        {field.type === "number" ? (
                          <input
                            type="number"
                            min={field.min}
                            max={field.max}
                            step={field.step || 1}
                            required={field.required !== false}
                            value={fieldValue(field, activeAnswers[field.id])}
                            onChange={(event) => updateField(field.id, event.target.value)}
                            className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                          />
                        ) : (
                          <textarea
                            required={field.required === true}
                            value={fieldValue(field, activeAnswers[field.id])}
                            onChange={(event) => updateField(field.id, event.target.value)}
                            rows={4}
                            className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                          />
                        )}
                        {field.help && <span className="mt-1 block text-xs">{field.help}</span>}
                      </label>
                    ))}
                  </>
                ) : (
                  (selected.questions || []).map((question, index) => {
                    const options = question.options || selected.options || [];
                    return (
                      <div key={question.id} className="rounded-lg border border-ink/10 bg-white/45 p-4">
                        <p className="font-medium">{index + 1}. {question.text}</p>
                        <div className="mt-4 grid gap-2 sm:grid-cols-2">
                          {options.map((option) => (
                            <label
                              key={`${question.id}_${option.value}`}
                              className={cx(
                                "flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-3 text-sm transition",
                                activeAnswers[question.id]?.value === option.value
                                  ? "border-copper bg-copper/10 text-ink"
                                  : "border-ink/10 bg-paper/60 text-muted hover:border-ink/30"
                              )}
                            >
                              <input
                                type="radio"
                                name={question.id}
                                value={option.value}
                                checked={activeAnswers[question.id]?.value === option.value}
                                onChange={() => updateQuestion(question.id, option.value)}
                              />
                              <span>{option.label}</span>
                            </label>
                          ))}
                        </div>
                      </div>
                    );
                  })
                )}
                <div className="flex justify-end">
                  <Button type="submit" disabled={submitting}>{submitting ? "生成中..." : "提交并生成报告"}</Button>
                </div>
              </form>
            </Card>
          ) : <EmptyState>请选择一个测评工具。</EmptyState>}
        </div>
      </div>
    </AppFrame>
  );
}

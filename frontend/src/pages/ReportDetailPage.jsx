import { useParams } from "react-router-dom";
import { getReport } from "../api";
import { useAsyncData } from "../hooks";
import { AppFrame, Card, ErrorPanel, LoadingScreen, SectionTitle } from "../ui";

export default function ReportDetailPage() {
  const { reportId } = useParams();
  const { loading, data, error } = useAsyncData(() => getReport(reportId), [reportId]);

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  return (
    <AppFrame compact>
      <SectionTitle eyebrow="Assessment Report" title="心理测评综合报告" subtitle={`测评时间：${data.report.created_at_full}`} />
      {(data.assessment_results || []).length > 0 && (
        <Card className="mb-6">
          <h2 className="text-2xl font-semibold">量表计分摘要</h2>
          <div className="mt-5 grid gap-3">
            {data.assessment_results.map((item) => (
              <div key={item.id} className="rounded-lg border border-ink/10 bg-white/45 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-medium">{item.title}</p>
                    <p className="mt-1 text-sm text-muted">{item.severity || "已完成"}</p>
                  </div>
                  {item.score !== null && item.score !== undefined && (
                    <span className="rounded-full bg-ink px-3 py-1 text-sm text-paper">
                      {Number.isInteger(item.score) ? item.score : item.score.toFixed(1)}
                    </span>
                  )}
                </div>
                {item.details?.recommendation && (
                  <p className="mt-3 text-sm leading-6 text-muted">{item.details.recommendation}</p>
                )}
                {(item.details?.alerts || []).length > 0 && (
                  <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    {item.details.alerts.join("；")}
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
      <Card>
        <article className="whitespace-pre-wrap text-base leading-8 text-ink/85">{data.report.content}</article>
      </Card>
    </AppFrame>
  );
}

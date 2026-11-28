// 轻量内联 SVG 折线图，无第三方依赖。用于个案的量表分数纵向趋势。
import { useState } from "react";

const PALETTE = ["#b06a3b", "#2f6f8f", "#6b7a3a", "#8a4f7d", "#3a6b5f", "#9a6a2f"];

export function TrendChart({ series = [], height = 220 }) {
  const [active, setActive] = useState(null);

  // 收集所有时间点，按统一时间轴排序
  const allDates = Array.from(
    new Set(series.flatMap((line) => line.points.map((point) => point.date)))
  ).sort();

  if (!series.length || allDates.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-ink/15 bg-white/40 p-6 text-sm text-muted">
        暂无可绘制的量表分数趋势。来访者完成两次及以上同一量表后，这里会显示变化曲线。
      </div>
    );
  }

  const width = 640;
  const padX = 44;
  const padY = 24;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const allScores = series.flatMap((line) => line.points.map((point) => point.score));
  const maxScore = Math.max(...allScores, 1);
  const minScore = Math.min(...allScores, 0);
  const range = maxScore - minScore || 1;

  // 按真实时间比例定位横轴：分数点之间的间距反映实际复测的时间间隔
  const toTime = (s) => { const t = new Date(String(s).replace(" ", "T")).getTime(); return Number.isFinite(t) ? t : 0; };
  const allTimes = series.flatMap((line) => line.points.map((p) => toTime(p.date)));
  const minT = Math.min(...allTimes);
  const maxT = Math.max(...allTimes);
  const spanT = maxT - minT;
  const xFor = (date) => {
    if (spanT <= 0) return padX + innerW / 2;
    return padX + ((toTime(date) - minT) / spanT) * innerW;
  };
  const yFor = (score) => padY + innerH - ((score - minScore) / range) * innerH;

  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((ratio) => {
    const value = minScore + ratio * range;
    const y = padY + innerH - ratio * innerH;
    return { y, value: Math.round(value) };
  });

  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[520px]" role="img">
        {gridLines.map((line) => (
          <g key={line.y}>
            <line x1={padX} x2={width - padX} y1={line.y} y2={line.y} stroke="#00000010" strokeWidth="1" />
            <text x={padX - 8} y={line.y + 4} textAnchor="end" fontSize="10" fill="#9a9488">{line.value}</text>
          </g>
        ))}

        {series.map((line, lineIdx) => {
          const color = PALETTE[lineIdx % PALETTE.length];
          const dimmed = active !== null && active !== lineIdx;
          const path = line.points
            .map((point, i) => `${i === 0 ? "M" : "L"} ${xFor(point.date).toFixed(1)} ${yFor(point.score).toFixed(1)}`)
            .join(" ");
          return (
            <g key={line.tool_name} opacity={dimmed ? 0.18 : 1} onMouseEnter={() => setActive(lineIdx)} onMouseLeave={() => setActive(null)}>
              <path d={path} fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
              {line.points.map((point, i) => (
                <g key={i}>
                  <circle cx={xFor(point.date)} cy={yFor(point.score)} r="4" fill="#fff" stroke={color} strokeWidth="2">
                    <title>{`${line.title}\n${point.date}：${point.score}${point.severity ? `（${point.severity}）` : ""}`}</title>
                  </circle>
                </g>
              ))}
            </g>
          );
        })}
      </svg>

      <div className="mt-3 flex flex-wrap gap-3">
        {series.map((line, lineIdx) => {
          const color = PALETTE[lineIdx % PALETTE.length];
          const last = line.points[line.points.length - 1];
          const first = line.points[0];
          const delta = line.points.length >= 2 ? last.score - first.score : null;
          return (
            <button
              type="button"
              key={line.tool_name}
              onMouseEnter={() => setActive(lineIdx)}
              onMouseLeave={() => setActive(null)}
              className="flex items-center gap-2 rounded-full border border-ink/10 bg-white/55 px-3 py-1.5 text-xs text-ink transition hover:border-ink/30"
            >
              <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: color }} />
              <span className="font-medium">{line.title}</span>
              {delta !== null && (
                <span className={delta < 0 ? "text-emerald-600" : delta > 0 ? "text-red-600" : "text-muted"}>
                  {delta < 0 ? "↓" : delta > 0 ? "↑" : "→"}{Math.abs(delta).toFixed(0)}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}

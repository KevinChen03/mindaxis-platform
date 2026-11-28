import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { getAdminAcademy, submitForm } from "../api";
import { formDataFromEvent, useAsyncData } from "../hooks";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, Input, LoadingScreen, SectionTitle, TextArea, cx } from "../ui";

function csrfForm(token, extra = {}) {
  const formData = new FormData();
  formData.set("csrf_token", token);
  Object.entries(extra).forEach(([key, value]) => formData.set(key, value));
  return formData;
}

function queryPath(base, data) {
  const params = new URLSearchParams();
  if (data.current_search) params.set("search", data.current_search);
  if (data.current_category) params.set("category", data.current_category);
  if (data.current_author) params.set("author", data.current_author);
  const query = params.toString();
  return query ? `${base}?${query}` : base;
}

function Stat({ label, value }) {
  return (
    <div className="rounded-lg border border-ink/10 bg-white/45 p-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value || 0}</p>
    </div>
  );
}

export default function AcademyAdminPage() {
  const { articleId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const search = searchParams.get("search") || "";
  const category = searchParams.get("category") || "";
  const author = searchParams.get("author") || "";
  const { loading, data, error } = useAsyncData(
    () => getAdminAcademy({ articleId, search, category, author }),
    [articleId, search, category, author]
  );

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  const selected = data.selected_item;

  async function removeArticle(itemId) {
    const reason = prompt("请输入移除原因", "不符合心智书院公开管理规则");
    if (reason === null) return;
    await submitForm(`/admin/academy/remove/${itemId}`, csrfForm(data.csrf_token, { reason }));
    navigate("/admin/academy");
  }

  async function removeComment(commentId) {
    const reason = prompt("请输入移除评论原因", "不符合评论管理规则");
    if (reason === null) return;
    await submitForm(`/admin/academy/comment/delete/${commentId}`, csrfForm(data.csrf_token, { reason }));
    navigate(0);
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Academy Ops" title="心智书院管理" subtitle="查看公开文章、互动统计和评论状态；必要时下架公开内容。" />
      <div className="mb-6">
        <AnchorButton to="/dashboard" variant="secondary">返回工作台</AnchorButton>
      </div>

      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <Stat label="公开文章" value={data.summary?.approved_articles} />
        <Stat label="总访问量" value={data.summary?.total_views} />
        <Stat label="收录量" value={data.summary?.collections} />
        <Stat label="关注关系" value={data.summary?.follows} />
        <Stat label="公开评论" value={data.summary?.visible_comments} />
        <Stat label="拒绝评论" value={data.summary?.rejected_comments} />
      </div>

      <Card className="mb-6">
        <h2 className="text-xl font-semibold">管理规则</h2>
        <p className="mt-3 text-sm leading-6 text-muted">
          管理员只管理心智书院公开空间。下架文章会撤回公开状态并记录原因，不删除咨询师个人知识库原文；评论违规时隐藏并保留审核记录。
          建议优先处理：无关广告、隐私泄露、仇恨歧视、鼓励自伤伤害、违法操作指南和明显非专业内容。
        </p>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[390px_1fr]">
        <Card className="h-fit">
          <form action="/admin/academy" method="get" className="grid gap-3">
            <Input label="搜索" name="search" type="search" defaultValue={data.current_search} placeholder="标题、作者、标签或正文" />
            <Input label="分类" name="category" defaultValue={data.current_category || ""} placeholder="按分类筛选" />
            <Input label="作者" name="author" defaultValue={data.current_author || ""} placeholder="按作者筛选" />
            <Button type="submit" variant="secondary">检索</Button>
          </form>
          <div className="mt-6 grid max-h-[34rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
            {(data.items || []).length ? data.items.map((item) => (
              <AnchorButton
                key={item.id}
                to={queryPath(`/admin/academy/${item.id}`, data)}
                variant="secondary"
                className={cx("justify-start rounded-lg px-4 py-4 text-left", selected?.id === item.id && "border-copper bg-copper/10")}
              >
                <span>
                  <span className="block font-medium">{item.title}</span>
                  <span className="mt-1 block text-xs text-muted">
                    {item.author || "未署名"} · 访问 {item.stats?.views || 0} · 收录 {item.stats?.collections || 0}
                  </span>
                </span>
              </AnchorButton>
            )) : <EmptyState>暂无公开文章。</EmptyState>}
          </div>
        </Card>

        <Card>
          {selected ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-5">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.category}</p>
                  <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                  <p className="mt-2 text-sm text-muted">作者：{selected.author || "未署名"} · 发布：{selected.published_at || selected.updated_at}</p>
                </div>
                <Button type="button" variant="secondary" onClick={() => removeArticle(selected.id)}>下架文章</Button>
              </div>

              <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Stat label="访问量" value={selected.stats?.views} />
                <Stat label="收录量" value={selected.stats?.collections} />
                <Stat label="作者关注量" value={selected.stats?.followers} />
                <Stat label="评论量" value={selected.stats?.comments} />
              </div>

              <article className="mt-6 whitespace-pre-wrap text-base leading-8 text-ink/85">{selected.content}</article>

              <div className="mt-8 border-t border-ink/10 pt-6">
                <h3 className="text-xl font-semibold">评论管理</h3>
                <div className="mt-4 grid gap-3">
                  {(selected.comments || []).length ? selected.comments.map((comment) => (
                    <div key={comment.id} className="rounded-lg border border-ink/10 bg-white/45 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <p className="font-medium">{comment.author_name || "匿名咨询师"}</p>
                          <p className="text-xs text-muted">{comment.created_at} · {comment.moderation_status}</p>
                        </div>
                        {comment.is_visible && (
                          <Button type="button" variant="secondary" onClick={() => removeComment(comment.id)}>移除评论</Button>
                        )}
                      </div>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-ink/80">{comment.content}</p>
                      {comment.moderation_reason && <p className="mt-2 text-xs text-muted">审核说明：{comment.moderation_reason}</p>}
                    </div>
                  )) : <EmptyState>暂无评论。</EmptyState>}
                </div>
              </div>
            </>
          ) : <EmptyState>请选择一篇文章。</EmptyState>}
        </Card>
      </div>
    </AppFrame>
  );
}

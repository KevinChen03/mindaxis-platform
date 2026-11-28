import { useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { getAcademy, getKnowledgeBase, submitForm } from "../api";
import { formDataFromEvent, useAsyncData } from "../hooks";
import { AnchorButton, AppFrame, Button, Card, EmptyState, ErrorPanel, Input, LoadingScreen, SectionTitle, TextArea, cx } from "../ui";

function appendQuery(basePath, data, extra = {}) {
  const params = new URLSearchParams();
  const search = extra.search ?? data.current_search;
  const category = extra.category ?? data.current_category;
  const author = extra.author ?? data.current_author;
  const followed = extra.followed ?? data.current_followed;
  const source = extra.source ?? data.current_source;
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (author) params.set("author", author);
  if (followed) params.set("followed", "true");
  if (source) params.set("source", source);
  const query = params.toString();
  return query ? `${basePath}?${query}` : basePath;
}

function csrfForm(token) {
  const formData = new FormData();
  formData.set("csrf_token", token);
  return formData;
}

function PublishState({ item }) {
  if (!item) return null;
  if (item.is_collected || item.source_item_id) return <span className="rounded-full bg-blue/10 px-3 py-1 text-xs text-blue">学堂收录</span>;
  if (item.is_public) return <span className="rounded-full bg-moss px-3 py-1 text-xs text-white">已公开</span>;
  if (item.moderation_status === "rejected") return <span className="rounded-full bg-red-100 px-3 py-1 text-xs text-red-700">审核未通过</span>;
  return <span className="rounded-full bg-ink/10 px-3 py-1 text-xs text-muted">仅自己可见</span>;
}

export default function KnowledgeBasePage({ mode = "library" }) {
  const { articleId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [addOpen, setAddOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [message, setMessage] = useState("");
  const isAcademy = mode === "academy";
  const search = searchParams.get("search") || "";
  const category = searchParams.get("category") || "";
  const author = searchParams.get("author") || "";
  const followed = searchParams.get("followed") === "true";
  const source = searchParams.get("source") || "";

  const { loading, data, error } = useAsyncData(
    () => isAcademy
      ? getAcademy({ articleId, search, category, author, followed })
      : getKnowledgeBase({ articleId, search, category, source }),
    [articleId, search, category, author, followed, source, isAcademy]
  );

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  const selected = data.selected_item;
  const basePath = isAcademy ? "/academy" : "/knowledge-base";
  const isCollected = Boolean(selected?.is_collected || selected?.source_item_id);

  async function addKnowledge(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    await submitForm("/knowledge_base/add", formData);
    setAddOpen(false);
    navigate(0);
  }

  async function updateKnowledge(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    await submitForm(`/knowledge_base/update/${selected.id}`, formData);
    setEditing(false);
    navigate(0);
  }

  async function updateAnnotation(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    await submitForm(`/knowledge_base/annotation/${selected.id}`, formData);
    setMessage("批注已保存。");
    navigate(0);
  }

  async function deleteKnowledge(itemId) {
    if (!confirm("确定删除此条知识吗？")) return;
    await submitForm(`/knowledge_base/delete/${itemId}`, csrfForm(data.csrf_token));
    navigate("/knowledge-base");
  }

  async function publishKnowledge(itemId) {
    const result = await submitForm(`/knowledge_base/publish/${itemId}`, csrfForm(data.csrf_token));
    setMessage(result.reason || (result.approved ? "已公开到心智书院。" : "审核未通过。"));
    navigate(0);
  }

  async function unpublishKnowledge(itemId) {
    await submitForm(`/knowledge_base/unpublish/${itemId}`, csrfForm(data.csrf_token));
    setMessage("已从心智书院撤回。");
    navigate(0);
  }

  async function collectArticle(itemId) {
    await submitForm(`/academy/collect/${itemId}`, csrfForm(data.csrf_token));
    setMessage("已收录到你的知识库。");
    navigate(0);
  }

  async function toggleFollow(item) {
    const path = item.is_following_author ? `/academy/unfollow/${item.doctor_id}` : `/academy/follow/${item.doctor_id}`;
    await submitForm(path, csrfForm(data.csrf_token));
    navigate(0);
  }

  async function addComment(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", data.csrf_token);
    const result = await submitForm(`/academy/comment/${selected.id}`, formData);
    setMessage(result.reason || (result.approved ? "评论已发布。" : "评论审核未通过。"));
    navigate(0);
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle
        eyebrow={isAcademy ? "Mind Academy" : "Knowledge Base"}
        title={isAcademy ? "心智书院" : "我的知识库"}
        subtitle={isAcademy ? "心理咨询师之间共享、检索与收录专业文章。" : "沉淀你的临床知识，并选择性发布到心智书院。"}
      />

      {isAcademy && (
        <div className="mb-6">
          <AnchorButton to="/knowledge-base" variant="secondary">返回我的知识库</AnchorButton>
        </div>
      )}

      {message && (
        <div className="mb-5 rounded-lg border border-ink/10 bg-white/65 px-4 py-3 text-sm text-muted">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <Card className="h-fit">
          <form action={basePath} method="get" className="grid gap-3">
            <Input label="搜索" name="search" type="search" defaultValue={data.current_search} placeholder={isAcademy ? "搜索标题、作者、标签或正文" : "搜索知识点、作者或标签"} />
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
              <label className="block text-sm text-muted">
                <span className="mb-2 block">分类</span>
                <select name="category" defaultValue={data.current_category || ""} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white">
                  <option value="">全部分类</option>
                  {(data.categories || []).map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
              </label>
              {isAcademy && (
                <label className="block text-sm text-muted">
                  <span className="mb-2 block">作者</span>
                  <input className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition placeholder:text-muted/50 focus:border-ink/40 focus:bg-white" name="author" defaultValue={data.current_author || ""} placeholder="按作者筛选" />
                </label>
              )}
            </div>
            {isAcademy && (
              <label className="inline-flex items-center gap-2 text-sm text-muted">
                <input type="checkbox" name="followed" value="true" defaultChecked={data.current_followed} />
                只看已关注作者
              </label>
            )}
            {!isAcademy && data.current_source && <input type="hidden" name="source" value={data.current_source} />}
            <Button type="submit" variant="secondary">检索</Button>
          </form>
          {!isAcademy && (
            <div className="mt-3 grid grid-cols-3 gap-2">
              {[
                ["", "全部"],
                ["mine", "我的文章"],
                ["collected", "学堂收录"],
              ].map(([value, label]) => (
                <AnchorButton
                  key={value || "all"}
                  to={appendQuery("/knowledge-base", data, { source: value })}
                  variant="secondary"
                  className={cx(
                    "rounded-lg px-3 py-2 text-xs",
                    (data.current_source || "") === value && "border-copper bg-copper/10 text-ink"
                  )}
                >
                  {label}
                </AnchorButton>
              ))}
            </div>
          )}
          {!isAcademy && <Button type="button" className="mt-3 w-full" onClick={() => setAddOpen(true)}>新增知识</Button>}
          <div className="mt-6 grid max-h-[34rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
            {(data.items || []).length ? data.items.map((item) => (
              <AnchorButton
                key={item.id}
                to={appendQuery(`${basePath}/${item.id}`, data)}
                variant="secondary"
                className={cx("justify-start rounded-lg px-4 py-4 text-left", selected?.id === item.id && "border-copper bg-copper/10")}
              >
                <span>
                  <span className="block font-medium">{item.title}</span>
                  <span className="mt-1 block text-xs text-muted">{item.category} · {item.author || "未署名"} · {item.updated_at}</span>
                  {!isAcademy && (item.is_collected || item.source_item_id) && <span className="mt-2 inline-block rounded-full bg-blue/10 px-2 py-0.5 text-[11px] text-blue">学堂收录</span>}
                  {!isAcademy && item.is_public && <span className="mt-2 inline-block rounded-full bg-moss px-2 py-0.5 text-[11px] text-white">心智书院</span>}
                </span>
              </AnchorButton>
            )) : <EmptyState>{isAcademy ? "心智书院暂无匹配文章。" : "暂无知识条目。"}</EmptyState>}
          </div>
        </Card>

        <Card>
          {selected ? (
            editing && !isAcademy && !isCollected ? (
              <form onSubmit={updateKnowledge} className="grid gap-4">
                <Input label="标题" name="title" required defaultValue={selected.title} />
                <div className="grid gap-4 md:grid-cols-2">
                  <Input label="分类" name="category" defaultValue={selected.category} />
                  <Input label="作者" name="author" defaultValue={selected.author || data.user.display_name} />
                </div>
                <Input label="标签" name="tags" defaultValue={selected.tags} placeholder="逗号分隔" />
                <TextArea label="正文" name="content" rows={14} defaultValue={selected.content} />
                <div className="flex flex-wrap justify-end gap-3">
                  <Button type="button" variant="secondary" onClick={() => setEditing(false)}>取消</Button>
                  <Button type="submit">保存修改</Button>
                </div>
              </form>
            ) : (
              <>
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-5">
                  <div>
                    <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.category}</p>
                    <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-muted">
                      <span>作者：{selected.author || "未署名"}</span>
                      <span>标签：{selected.tags || "未打标签"}</span>
                      {!isAcademy && <PublishState item={selected} />}
                    </div>
                    {!isAcademy && selected.moderation_reason && (
                      <p className="mt-2 text-sm text-muted">审核说明：{selected.moderation_reason}</p>
                    )}
                    {!isAcademy && isCollected && (
                      <p className="mt-2 text-sm text-muted">来源：心智书院收录文章。原文保持只读，可在下方添加个人批注。</p>
                    )}
                  </div>
                  <div className="flex flex-wrap justify-end gap-2">
                    {isAcademy ? (
                      <>
                        {!selected.is_mine && (
                          <Button type="button" variant="secondary" onClick={() => toggleFollow(selected)}>
                            {selected.is_following_author ? "取消关注作者" : "关注作者"}
                          </Button>
                        )}
                        {!selected.is_mine && (
                          <Button type="button" disabled={selected.already_collected} onClick={() => collectArticle(selected.id)}>
                            {selected.already_collected ? "已收录" : "收录到我的知识库"}
                          </Button>
                        )}
                      </>
                    ) : (
                      <>
                        {!isCollected && (
                          <>
                            <Button type="button" variant="secondary" onClick={() => setEditing(true)}>编辑</Button>
                            {selected.is_public ? (
                              <Button type="button" variant="secondary" onClick={() => unpublishKnowledge(selected.id)}>撤回</Button>
                            ) : (
                              <Button type="button" onClick={() => publishKnowledge(selected.id)}>公开到心智书院</Button>
                            )}
                          </>
                        )}
                        <Button type="button" variant="secondary" onClick={() => deleteKnowledge(selected.id)}>删除</Button>
                      </>
                    )}
                  </div>
                </div>
                <article className="mt-6 whitespace-pre-wrap text-base leading-8 text-ink/85">{selected.content}</article>
                {!isAcademy && isCollected && (
                  <form onSubmit={updateAnnotation} className="mt-8 grid gap-4 border-t border-ink/10 pt-6">
                    <div>
                      <h3 className="text-xl font-semibold">个人批注</h3>
                      <p className="mt-2 text-sm text-muted">批注仅保存在你的知识库中，不会同步到心智书院或原作者文章。</p>
                    </div>
                    <TextArea label="批注内容" name="personal_note" rows={6} defaultValue={selected.personal_note || ""} placeholder="记录适用场景、临床提醒或自己的理解" />
                    <div className="flex justify-end">
                      <Button type="submit" variant="secondary">保存批注</Button>
                    </div>
                  </form>
                )}
                {isAcademy && (
                  <div className="mt-8 border-t border-ink/10 pt-6">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <h3 className="text-xl font-semibold">评论</h3>
                      <span className="text-sm text-muted">{selected.stats?.comments || 0} 条公开评论</span>
                    </div>
                    <form onSubmit={addComment} className="mt-4 grid gap-3">
                      <TextArea label="发表评论" name="content" rows={3} placeholder="补充观点、提问或专业回应" />
                      <div className="flex justify-end">
                        <Button type="submit" variant="secondary">提交评论</Button>
                      </div>
                    </form>
                    <div className="mt-5 grid gap-3">
                      {(selected.comments || []).length ? selected.comments.map((comment) => (
                        <div key={comment.id} className="rounded-lg border border-ink/10 bg-white/45 p-4">
                          <div className="flex flex-wrap items-center justify-between gap-3">
                            <p className="font-medium">{comment.author_name || "匿名咨询师"}</p>
                            <p className="text-xs text-muted">{comment.created_at}</p>
                          </div>
                          <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-ink/80">{comment.content}</p>
                        </div>
                      )) : <EmptyState>暂无评论。</EmptyState>}
                    </div>
                  </div>
                )}
              </>
            )
          ) : <EmptyState>{isAcademy ? "请选择一篇公开文章。" : "请选择或新增一篇知识条目。"}</EmptyState>}
        </Card>
      </div>

      {addOpen && (
        <div className="fixed inset-0 z-[80] grid place-items-start justify-items-center bg-ink/35 px-4 pb-8 pt-24 backdrop-blur-sm" onMouseDown={() => setAddOpen(false)}>
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-lg border border-ink/10 bg-paper p-6 shadow-lift" onMouseDown={(event) => event.stopPropagation()}>
            <div className="flex items-start justify-between gap-4 border-b border-ink/10 pb-4">
              <div>
                <p className="text-sm uppercase tracking-[0.2em] text-copper">New Knowledge</p>
                <h2 className="mt-2 text-2xl font-semibold">新增临床知识</h2>
              </div>
              <Button type="button" variant="secondary" onClick={() => setAddOpen(false)}>关闭</Button>
            </div>
            <form onSubmit={addKnowledge} className="mt-6 grid gap-4">
              <Input label="标题" name="title" required placeholder="知识点标题" />
              <div className="grid gap-4 md:grid-cols-2">
                <Input label="分类" name="category" placeholder="CBT / 睡眠干预 / 危机话术" />
                <Input label="作者" name="author" defaultValue={data.user.display_name} />
              </div>
              <Input label="标签" name="tags" placeholder="逗号分隔" />
              <label className="block text-sm text-muted">
                <span className="mb-2 block">导入文件</span>
                <input className="w-full rounded-lg border border-dashed border-ink/20 bg-white/50 px-4 py-3" type="file" name="file" accept=".txt,.md,.csv,.pdf,.doc,.docx" />
              </label>
              <TextArea label="正文" name="content" rows={7} placeholder="或在这里手动输入内容" />
              <div className="flex justify-end gap-3">
                <Button type="button" variant="secondary" onClick={() => setAddOpen(false)}>取消</Button>
                <Button type="submit">解析并保存</Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppFrame>
  );
}

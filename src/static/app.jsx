const { useEffect, useMemo, useState } = React;
const motionLib = window.framerMotion || window.Motion || {};
const motion = motionLib.motion || new Proxy({}, {
  get: (_, tag) => React.forwardRef(({ children, variants, initial, animate, whileInView, viewport, transition, ...props }, ref) =>
    React.createElement(tag, { ...props, ref }, children)
  )
});
const useScroll = motionLib.useScroll;
const useTransform = motionLib.useTransform;

const pageData = JSON.parse(document.getElementById("page-data").textContent || "{}");
const page = window.__PAGE__;

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { duration: 0.65, ease: [0.22, 1, 0.36, 1] } },
};

const fadeText = {
  hidden: { opacity: 0, y: 14, filter: "blur(6px)" },
  show: { opacity: 1, y: 0, filter: "blur(0px)", transition: { duration: 0.75 } },
};

const stagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
};

function cx(...classes) {
  return classes.filter(Boolean).join(" ");
}

function AppFrame({ children, user, compact = false }) {
  const [scrolled, setScrolled] = useState(false);
  const scrollApi = useScroll ? useScroll() : null;
  const y1 = scrollApi && useTransform ? useTransform(scrollApi.scrollY, [0, 700], [0, -88]) : 0;
  const y2 = scrollApi && useTransform ? useTransform(scrollApi.scrollY, [0, 700], [0, 64]) : 0;

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <div className="min-h-screen overflow-hidden bg-paper text-ink">
      <motion.div
        style={{ y: y1 || 0 }}
        className="pointer-events-none fixed -left-24 top-20 h-80 w-80 rounded-full bg-copper/10 blur-3xl"
      />
      <motion.div
        style={{ y: y2 || 0 }}
        className="pointer-events-none fixed right-[-7rem] top-72 h-96 w-96 rounded-full bg-blue/10 blur-3xl"
      />
      <header
        className={cx(
          "fixed inset-x-0 top-0 z-50 border-b border-ink/10 bg-paper/80 backdrop-blur-xl transition-shadow duration-300",
          scrolled && "shadow-soft"
        )}
      >
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 sm:px-8">
          <a href="/dashboard" className="flex items-center gap-3">
            <span className="grid h-8 w-8 place-items-center rounded-full border border-ink/15 bg-ink text-sm text-paper">Ψ</span>
            <span className="font-semibold tracking-tight">Sunshine Sanctuary</span>
          </a>
          <nav className="flex items-center gap-3 text-sm text-muted">
            {user && (
              <span className="hidden sm:inline">
                {user.display_name} · {roleLabel(user.role)}
              </span>
            )}
            {user ? (
              <a className="rounded-full border border-ink/15 px-4 py-2 text-ink transition hover:border-ink/40" href="/logout">
                退出
              </a>
            ) : (
              <a className="rounded-full border border-ink/15 px-4 py-2 text-ink transition hover:border-ink/40" href="/">
                登录
              </a>
            )}
          </nav>
        </div>
      </header>
      <main className={cx("relative z-10 mx-auto max-w-7xl px-5 pb-20 pt-24 sm:px-8", compact && "max-w-4xl")}>
        {children}
      </main>
    </div>
  );
}

function roleLabel(role) {
  return { patient: "来访者", doctor: "心理咨询师", admin: "管理员" }[role] || role;
}

function SectionTitle({ eyebrow, title, subtitle }) {
  return (
    <motion.div
      variants={stagger}
      initial="hidden"
      whileInView="show"
      viewport={{ once: false, amount: 0.35 }}
      className="mb-8 max-w-3xl"
    >
      {eyebrow && <motion.p variants={fadeText} className="mb-3 text-sm font-medium uppercase tracking-[0.22em] text-copper">{eyebrow}</motion.p>}
      <motion.h1 variants={fadeText} className="text-balance text-4xl font-semibold tracking-tight text-ink sm:text-6xl">{title}</motion.h1>
      {subtitle && <motion.p variants={fadeText} className="mt-5 max-w-2xl text-base leading-7 text-muted sm:text-lg">{subtitle}</motion.p>}
    </motion.div>
  );
}

function Card({ children, className = "", delay = 0 }) {
  return (
    <motion.section
      variants={fadeUp}
      initial="hidden"
      whileInView="show"
      viewport={{ once: false, amount: 0.18 }}
      transition={{ delay }}
      className={cx("rounded-lg border border-ink/10 bg-white/58 p-6 shadow-soft backdrop-blur", className)}
    >
      {children}
    </motion.section>
  );
}

function Button({ children, href, type = "button", variant = "primary", className = "", ...props }) {
  const classes = cx(
    "inline-flex items-center justify-center rounded-full px-5 py-2.5 text-sm font-medium transition",
    variant === "primary" && "bg-ink text-paper hover:bg-ink/90",
    variant === "secondary" && "border border-ink/15 text-ink hover:border-ink/40 hover:bg-white/60",
    variant === "copper" && "bg-copper text-white hover:bg-copper/90",
    className
  );
  if (href) return <a href={href} className={classes}>{children}</a>;
  return <button type={type} className={classes} {...props}>{children}</button>;
}

function Input({ label, name, type = "text", defaultValue = "", placeholder = "", required = false, minLength }) {
  return (
    <label className="block text-sm text-muted">
      <span className="mb-2 block">{label}</span>
      <input
        className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition placeholder:text-muted/50 focus:border-ink/40 focus:bg-white"
        type={type}
        name={name}
        defaultValue={defaultValue}
        placeholder={placeholder}
        required={required}
        minLength={minLength}
      />
    </label>
  );
}

function TextArea({ label, name, defaultValue = "", value, onChange, placeholder = "", rows = 4 }) {
  return (
    <label className="block text-sm text-muted">
      <span className="mb-2 block">{label}</span>
      <textarea
        className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition placeholder:text-muted/50 focus:border-ink/40 focus:bg-white"
        name={name}
        defaultValue={value === undefined ? defaultValue : undefined}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        rows={rows}
      />
    </label>
  );
}

function HiddenCsrf({ token }) {
  return <input type="hidden" name="csrf_token" value={token || ""} />;
}

async function postForm(path, formData) {
  const response = await fetch(path, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json" },
    body: formData,
  });
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok || (data && typeof data === "object" && data.ok === false && data.error)) {
    const message = typeof data === "object" ? data.detail || data.error : data;
    throw new Error(message || `HTTP ${response.status}`);
  }
  return data;
}

function LoginPage({ data }) {
  return (
    <AppFrame compact>
      <section className="grid min-h-[calc(100vh-8rem)] items-center gap-10 lg:grid-cols-[1.05fr_.95fr]">
        <SectionTitle
          eyebrow="Intelligent Psychological Healing"
          title="不止于倾听，更懂你未言的心声。"
          subtitle="使用邮箱登录。首次使用请先注册账号。"
        />
        <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-4">
          {data.error && (
            <motion.div variants={fadeUp} className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {data.error}
            </motion.div>
          )}
          <Card>
            <h2 className="text-xl font-semibold">登录</h2>
            <p className="mt-2 text-sm text-muted">Welcome back. There's always shelter here for you.</p>
            <form action="/login" method="post" className="mt-6 grid gap-4">
              <HiddenCsrf token={data.csrf_token} />
              <Input label="邮箱账号" name="account_email" type="email" required placeholder="admin@example.local" />
              <Input label="密码" name="password" type="password" required placeholder="输入密码" />
              <Button type="submit">进入控制台</Button>
            </form>
          </Card>
          <Card>
            <h2 className="text-xl font-semibold">注册</h2>
            <p className="mt-2 text-sm text-muted">Step in. Let the first light touch the corners of your heart.</p>
            <form action="/register" method="post" className="mt-6 grid gap-4">
              <HiddenCsrf token={data.csrf_token} />
              <Input label="唯一邮箱账号" name="account_email" type="email" required placeholder="name@example.com" />
              <Input label="展示名称" name="username" required placeholder="你的名称" />
              <Input label="密码" name="password" type="password" required minLength={8} placeholder="至少 8 位" />
              <Button type="submit" variant="secondary">创建账号</Button>
            </form>
          </Card>
        </motion.div>
      </section>
    </AppFrame>
  );
}

function DashboardPage({ data }) {
  const user = data.user;
  return (
    <AppFrame user={user}>
      <SectionTitle
        eyebrow={roleLabel(user.role)}
        title={`${user.display_name} 的工作台`}
        subtitle="查看待办事项，进入对应工作区。"
      />
      {user.role === "patient" && <PatientDashboard data={data} />}
      {user.role === "doctor" && <DoctorDashboard data={data} />}
      {user.role === "admin" && <AdminDashboard data={data} />}
    </AppFrame>
  );
}

function PatientDashboard({ data }) {
  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-2xl font-semibold">我的心理医生</h2>
              <p className="mt-2 text-sm text-muted">绑定后，医生只能看到你授权分享的报告。</p>
            </div>
            <Button href="/doctors" variant="secondary">寻找医生</Button>
          </div>
          <div className="mt-6 grid gap-3">
            {data.binds?.length ? data.binds.map((bind) => (
              <div key={bind.id} className="rounded-lg border border-ink/10 bg-paper/60 p-4">
                <p className="font-medium">{bind.doctor.display_name}</p>
                <p className="text-sm text-muted">{bind.status === "bound" ? "已绑定" : "等待医生确认"}</p>
              </div>
            )) : <p className="text-sm text-muted">还没有绑定医生。</p>}
          </div>
        </Card>
        <Card className="bg-ink text-paper">
          <p className="text-sm uppercase tracking-[0.2em] text-paper/50">Assessment</p>
          <h2 className="mt-3 text-3xl font-semibold">AI 心理测评</h2>
          <p className="mt-3 text-sm leading-6 text-paper/70">在站内完成量表作答、计分与报告生成，报告默认仅自己可见。</p>
          <Button href="/assessment" className="mt-6 bg-paper text-black hover:bg-white">
            开始新测评
          </Button>
        </Card>
      </div>
      <Card>
        <h2 className="text-2xl font-semibold">历史报告</h2>
        <div className="mt-6 overflow-hidden rounded-lg border border-ink/10">
          {(data.reports || []).length ? data.reports.map((report) => (
            <div key={report.id} className="grid gap-4 border-b border-ink/10 bg-white/45 p-4 last:border-b-0 md:grid-cols-[1fr_auto_auto] md:items-center">
              <div>
                <p className="font-medium">{report.created_at}</p>
                <p className="text-sm text-muted">{report.is_shared ? "已向医生公开" : "仅自己可见"}</p>
              </div>
              <Button href={`/view_report/${report.id}`} variant="secondary">查看</Button>
              <form action={`/share_report/${report.id}`} method="post">
                <HiddenCsrf token={data.csrf_token} />
                <Button type="submit" variant={report.is_shared ? "secondary" : "copper"}>
                  {report.is_shared ? "取消分享" : "授权分享"}
                </Button>
              </form>
            </div>
          )) : <p className="p-4 text-sm text-muted">暂无报告。</p>}
        </div>
      </Card>
      <Card>
        {data.user.role_request !== "doctor" ? (
          <form action="/apply_doctor" method="post" className="flex flex-wrap items-center justify-between gap-4">
            <HiddenCsrf token={data.csrf_token} />
            <div>
              <h2 className="text-xl font-semibold">我是执业咨询师</h2>
              <p className="mt-1 text-sm text-muted">成为平台认证的心理咨询师，在这座港湾，用你的专业作舟，渡人，亦渡己。</p>
            </div>
            <Button type="submit" variant="secondary">申请认证</Button>
          </form>
        ) : <p className="text-sm text-muted">心理咨询师资质审核中。</p>}
      </Card>
    </motion.div>
  );
}

function DoctorDashboard({ data }) {
  const user = data.user;
  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-[.82fr_1.18fr]">
        <div className="grid content-start gap-6">
          <Card className="bg-ink text-paper">
            <p className="text-sm uppercase tracking-[0.2em] text-paper/50">Copilot</p>
            <h2 className="mt-3 text-3xl font-semibold">您的AI助理</h2>
            <p className="mt-3 text-sm leading-6 text-paper/70">按需选择知识库、论文检索、来访者和报告上下文，生成可审计的临床辅助建议。</p>
            <Button href="/copilot" className="mt-6 bg-paper text-black hover:bg-white">
              启动 Copilot
            </Button>
          </Card>
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-semibold">我的知识库</h2>
                <p className="mt-2 text-sm text-muted">沉淀个人临床经验，供 AI 助理检索和日常复盘使用。</p>
              </div>
              <Button href="/knowledge_base" variant="secondary">进入知识库</Button>
            </div>
          </Card>
          <Card className="border-copper/25 bg-copper/5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <p className="text-sm uppercase tracking-[0.2em] text-copper">Mind Academy</p>
                <h2 className="mt-2 text-2xl font-semibold">心智书院</h2>
                <p className="mt-2 text-sm text-muted">阅读同行公开文章，关注作者，并将有价值内容收录回自己的知识库。</p>
              </div>
              <Button href="/academy" variant="copper">进入书院</Button>
            </div>
          </Card>
        </div>
        <Card>
          <h2 className="text-2xl font-semibold">公开资料</h2>
          <form action="/doctor_profile/update" method="post" className="mt-6 grid gap-4">
            <HiddenCsrf token={data.csrf_token} />
            <Input label="学位" name="doctor_degree" defaultValue={user.doctor_degree} placeholder="应用心理学硕士" />
            <Input label="工作地点" name="doctor_workplace" defaultValue={user.doctor_workplace} placeholder="医院心理科 / 咨询中心" />
            <Input label="头衔" name="doctor_title" defaultValue={user.doctor_title} placeholder="心理咨询师 / 主治医师" />
            <Input label="擅长方向" name="doctor_specialty" defaultValue={user.doctor_specialty} placeholder="焦虑、抑郁、睡眠问题" />
            <TextArea label="简介" name="doctor_bio" defaultValue={user.doctor_bio} placeholder="用于患者选择医生时展示" />
            <Button type="submit" variant="secondary">保存资料</Button>
          </form>
        </Card>
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-2xl font-semibold">待处理申请</h2>
          <div className="mt-6 grid gap-3">
            {(data.pending_binds || []).length ? data.pending_binds.map((bind) => (
              <div key={bind.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{bind.patient.display_name}</p>
                  <p className="text-sm text-muted">{bind.patient.account_email}</p>
                </div>
                <form action={`/accept_patient/${bind.id}`} method="post">
                  <HiddenCsrf token={data.csrf_token} />
                  <Button type="submit" variant="copper">同意</Button>
                </form>
              </div>
            )) : <p className="text-sm text-muted">暂无新的申请。</p>}
          </div>
        </Card>
        <Card>
          <h2 className="text-2xl font-semibold">我的来访者</h2>
          <div className="mt-6 grid gap-3">
            {(data.bound_patients || []).length ? data.bound_patients.map((bind) => (
              <div key={bind.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{bind.patient.display_name}</p>
                  <p className="text-sm text-muted">{bind.patient.account_email}</p>
                </div>
                <Button href={`/patient_file/${bind.patient.id}`} variant="secondary">查看档案</Button>
              </div>
            )) : <p className="text-sm text-muted">暂无绑定患者。</p>}
          </div>
        </Card>
      </div>
    </motion.div>
  );
}

function AdminDashboard({ data }) {
  return (
    <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-[1.1fr_.9fr]">
        <Card>
          <h2 className="text-2xl font-semibold">咨询师资质审批</h2>
          <div className="mt-6 grid gap-3">
            {(data.doctor_applicants || []).length ? data.doctor_applicants.map((applicant) => (
              <div key={applicant.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-ink/10 bg-white/50 p-4">
                <div>
                  <p className="font-medium">{applicant.display_name}</p>
                  <p className="text-sm text-muted">{applicant.account_email}</p>
                </div>
                <form action={`/approve_doctor/${applicant.id}`} method="post">
                  <HiddenCsrf token={data.csrf_token} />
                  <Button type="submit" variant="copper">予以通过</Button>
                </form>
              </div>
            )) : <p className="text-sm text-muted">暂无待审批申请。</p>}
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
          <p className="mt-4 text-sm leading-6 text-muted">管理公开空间；下架文章不删除咨询师私人知识库原文。</p>
          <Button href="/admin/academy" variant="copper" className="mt-5">进入管理</Button>
        </Card>
      </div>
    </motion.div>
  );
}

function DoctorsPage({ data }) {
  return (
    <AppFrame>
      <SectionTitle eyebrow="Directory" title="平台认证医生" subtitle="用更少信息完成有效判断：资质、地点、擅长方向和简短介绍。" />
      <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {(data.doctors || []).length ? data.doctors.map((doc) => (
          <Card key={doc.id}>
            <p className="text-sm uppercase tracking-[0.2em] text-copper">Clinician</p>
            <h2 className="mt-3 text-2xl font-semibold">Dr. {doc.display_name}</h2>
            <div className="mt-4 grid gap-2 text-sm text-muted">
              <p>{doc.doctor_title || "认证心理医生"}</p>
              {doc.doctor_degree && <p>学位：{doc.doctor_degree}</p>}
              {doc.doctor_workplace && <p>工作地点：{doc.doctor_workplace}</p>}
              {doc.doctor_specialty && <p>擅长方向：{doc.doctor_specialty}</p>}
            </div>
            {doc.doctor_bio && <p className="mt-4 text-sm leading-6 text-muted">{doc.doctor_bio}</p>}
            <form action={`/request_bind/${doc.id}`} method="post" className="mt-6">
              <HiddenCsrf token={data.csrf_token} />
              <Button type="submit">发送绑定申请</Button>
            </form>
          </Card>
        )) : <Card><p className="text-sm text-muted">平台目前暂无认证医生入驻。</p></Card>}
      </motion.div>
    </AppFrame>
  );
}

function PatientFilePage({ data }) {
  return (
    <AppFrame>
      <SectionTitle eyebrow="Patient File" title={data.patient.display_name} subtitle="患者资料、授权报告和医生督导笔记集中维护。" />
      <div className="grid gap-6 lg:grid-cols-[.9fr_1.1fr]">
        <Card>
          <h2 className="text-2xl font-semibold">基础资料</h2>
          <form action={`/update_patient_profile/${data.patient.id}`} method="post" className="mt-6 grid gap-4">
            <HiddenCsrf token={data.csrf_token} />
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
                    <Button href={`/view_report/${report.id}`} variant="secondary">全屏查看</Button>
                  </div>
                  <p className="mt-4 max-h-44 overflow-y-auto whitespace-pre-wrap rounded-lg bg-paper/70 p-4 text-sm leading-6 text-muted scrollbar-thin">
                    {report.excerpt}{report.content.length > 800 ? "..." : ""}
                  </p>
                  <form action={`/save_note/${report.id}`} method="post" className="mt-4 grid gap-3">
                    <HiddenCsrf token={data.csrf_token} />
                    {note.updated_at && <p className="text-xs text-muted">最后更新：{note.updated_at}</p>}
                    <TextArea label="临床督导笔记" name="note_content" defaultValue={note.note_content || ""} rows={5} />
                    <Button type="submit" variant="secondary">保存笔记</Button>
                  </form>
                </div>
              );
            }) : <p className="text-sm text-muted">暂无授权分享的报告。</p>}
          </div>
        </Card>
      </div>
    </AppFrame>
  );
}

function ReportDetailPage({ data }) {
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

function PublishState({ item }) {
  if (!item) return null;
  if (item.is_collected || item.source_item_id) return <span className="rounded-full bg-blue/10 px-3 py-1 text-xs text-blue">学堂收录</span>;
  if (item.is_public) return <span className="rounded-full bg-moss px-3 py-1 text-xs text-white">已公开</span>;
  if (item.moderation_status === "rejected") return <span className="rounded-full bg-red-100 px-3 py-1 text-xs text-red-700">审核未通过</span>;
  return <span className="rounded-full bg-ink/10 px-3 py-1 text-xs text-muted">仅自己可见</span>;
}

function knowledgeBaseHref(path, data, extra = {}) {
  const params = new URLSearchParams();
  const search = extra.search ?? data.current_search;
  const category = extra.category ?? data.current_category;
  const source = extra.source ?? data.current_source;
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (source) params.set("source", source);
  const query = params.toString();
  return query ? `${path}?${query}` : path;
}

function KnowledgeBasePage({ data }) {
  const selected = data.selected_item;
  const [addOpen, setAddOpen] = useState(false);
  const isCollected = Boolean(selected?.is_collected || selected?.source_item_id);
  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Knowledge Base" title="我的知识库" subtitle="沉淀你的临床知识，并选择性发布到心智书院。" />
      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <Card className="h-fit">
          <form action="/knowledge_base" method="get" className="grid gap-3">
            <Input label="搜索" name="search" type="search" defaultValue={data.current_search} placeholder="搜索知识点" />
            {data.current_source && <input type="hidden" name="source" value={data.current_source} />}
            <Button type="submit" variant="secondary">搜索</Button>
          </form>
          <div className="mt-3 grid grid-cols-3 gap-2">
            {[
              ["", "全部"],
              ["mine", "我的文章"],
              ["collected", "学堂收录"],
            ].map(([value, label]) => (
              <Button
                key={value || "all"}
                href={knowledgeBaseHref("/knowledge_base", data, { source: value })}
                variant="secondary"
                className={cx("rounded-lg px-3 py-2 text-xs", (data.current_source || "") === value && "border-copper bg-copper/10 text-ink")}
              >
                {label}
              </Button>
            ))}
          </div>
          <Button type="button" className="mt-3 w-full" onClick={() => setAddOpen(true)}>新增知识</Button>
          <div className="mt-6 grid max-h-[34rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
            {(data.items || []).length ? data.items.map((item) => (
              <a
                key={item.id}
                href={knowledgeBaseHref(`/knowledge_base/view/${item.id}`, data)}
                className={cx("rounded-lg border p-4 transition", selected?.id === item.id ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45 hover:border-ink/30")}
              >
                <p className="font-medium">{item.title}</p>
                <p className="mt-1 text-xs text-muted">{item.category} · {item.author || "未署名"} · {item.updated_at}</p>
                {(item.is_collected || item.source_item_id) && <span className="mt-2 inline-block rounded-full bg-blue/10 px-2 py-0.5 text-[11px] text-blue">学堂收录</span>}
                {item.is_public && <span className="mt-2 inline-block rounded-full bg-moss px-2 py-0.5 text-[11px] text-white">心智书院</span>}
              </a>
            )) : <p className="text-sm text-muted">暂无知识条目。</p>}
          </div>
        </Card>
        <div>
          <Card>
            {selected ? (
              <>
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-5">
                  <div>
                    <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.category}</p>
                    <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                    <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-muted">
                      <span>作者：{selected.author || "未署名"}</span>
                      <span>标签：{selected.tags || "未打标签"}</span>
                      <PublishState item={selected} />
                    </div>
                    {selected.moderation_reason && <p className="mt-2 text-sm text-muted">审核说明：{selected.moderation_reason}</p>}
                    {isCollected && <p className="mt-2 text-sm text-muted">来源：心智书院收录文章。原文保持只读，可在下方添加个人批注。</p>}
                  </div>
                  <div className="flex flex-wrap justify-end gap-2">
                    {!isCollected && (
                      selected.is_public ? (
                        <form action={`/knowledge_base/unpublish/${selected.id}`} method="post">
                          <HiddenCsrf token={data.csrf_token} />
                          <Button type="submit" variant="secondary">撤回</Button>
                        </form>
                      ) : (
                        <form action={`/knowledge_base/publish/${selected.id}`} method="post">
                          <HiddenCsrf token={data.csrf_token} />
                          <Button type="submit">公开到心智书院</Button>
                        </form>
                      )
                    )}
                    <form action={`/knowledge_base/delete/${selected.id}`} method="post" onSubmit={(e) => !confirm("确定删除此条知识吗？") && e.preventDefault()}>
                      <HiddenCsrf token={data.csrf_token} />
                      <Button type="submit" variant="secondary">删除</Button>
                    </form>
                  </div>
                </div>
                {!isCollected && (
                  <form action={`/knowledge_base/update/${selected.id}`} method="post" className="mt-6 grid gap-4 rounded-lg border border-ink/10 bg-white/35 p-4">
                    <HiddenCsrf token={data.csrf_token} />
                    <Input label="标题" name="title" defaultValue={selected.title} required />
                    <div className="grid gap-4 md:grid-cols-2">
                      <Input label="分类" name="category" defaultValue={selected.category} />
                      <Input label="作者" name="author" defaultValue={selected.author || data.user.display_name} />
                    </div>
                    <Input label="标签" name="tags" defaultValue={selected.tags} />
                    <TextArea label="正文" name="content" defaultValue={selected.content} rows={10} />
                    <Button type="submit" variant="secondary">保存修改</Button>
                  </form>
                )}
                <article className="mt-6 whitespace-pre-wrap text-base leading-8 text-ink/85">{selected.content}</article>
                {isCollected && (
                  <form action={`/knowledge_base/annotation/${selected.id}`} method="post" className="mt-8 grid gap-4 border-t border-ink/10 pt-6">
                    <HiddenCsrf token={data.csrf_token} />
                    <div>
                      <h3 className="text-xl font-semibold">个人批注</h3>
                      <p className="mt-2 text-sm text-muted">批注仅保存在你的知识库中，不会同步到心智书院或原作者文章。</p>
                    </div>
                    <TextArea label="批注内容" name="personal_note" defaultValue={selected.personal_note || ""} rows={6} placeholder="记录适用场景、临床提醒或自己的理解" />
                    <div className="flex justify-end">
                      <Button type="submit" variant="secondary">保存批注</Button>
                    </div>
                  </form>
                )}
              </>
            ) : <p className="text-sm text-muted">请选择或新增一篇知识条目。</p>}
          </Card>
        </div>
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
            <form action="/knowledge_base/add" method="post" encType="multipart/form-data" className="mt-6 grid gap-4">
              <HiddenCsrf token={data.csrf_token} />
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

function AcademyPage({ data }) {
  const selected = data.selected_item;
  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Mind Academy" title="心智书院" subtitle="心理咨询师之间共享、检索与收录专业文章。" />
      <div className="mb-6">
        <Button href="/knowledge_base" variant="secondary">返回我的知识库</Button>
      </div>
      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <Card className="h-fit">
          <form action="/academy" method="get" className="grid gap-3">
            <Input label="搜索" name="search" type="search" defaultValue={data.current_search} placeholder="搜索标题、作者、标签或正文" />
            <Input label="分类" name="category" defaultValue={data.current_category || ""} placeholder="按分类筛选" />
            <Input label="作者" name="author" defaultValue={data.current_author || ""} placeholder="按作者筛选" />
            <label className="inline-flex items-center gap-2 text-sm text-muted">
              <input type="checkbox" name="followed" value="true" defaultChecked={data.current_followed} />
              只看已关注作者
            </label>
            <Button type="submit" variant="secondary">检索</Button>
          </form>
          <div className="mt-6 grid max-h-[34rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
            {(data.items || []).length ? data.items.map((item) => (
              <a
                key={item.id}
                href={`/academy/view/${item.id}?search=${encodeURIComponent(data.current_search || "")}&category=${encodeURIComponent(data.current_category || "")}&author=${encodeURIComponent(data.current_author || "")}&followed=${data.current_followed ? "true" : ""}`}
                className={cx("rounded-lg border p-4 transition", selected?.id === item.id ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45 hover:border-ink/30")}
              >
                <p className="font-medium">{item.title}</p>
                <p className="mt-1 text-xs text-muted">{item.category} · {item.author || "未署名"} · {item.published_at || item.updated_at}</p>
              </a>
            )) : <p className="text-sm text-muted">心智书院暂无匹配文章。</p>}
          </div>
        </Card>
        <Card>
          {selected ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-ink/10 pb-5">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.category}</p>
                  <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                  <p className="mt-2 text-sm text-muted">作者：{selected.author || "未署名"} · 标签：{selected.tags || "未打标签"}</p>
                </div>
                <div className="flex flex-wrap justify-end gap-2">
                  {!selected.is_mine && (
                    <form action={selected.is_following_author ? `/academy/unfollow/${selected.doctor_id}` : `/academy/follow/${selected.doctor_id}`} method="post">
                      <HiddenCsrf token={data.csrf_token} />
                      <Button type="submit" variant="secondary">{selected.is_following_author ? "取消关注作者" : "关注作者"}</Button>
                    </form>
                  )}
                  {!selected.is_mine && (
                    <form action={`/academy/collect/${selected.id}`} method="post">
                      <HiddenCsrf token={data.csrf_token} />
                      <Button type="submit" disabled={selected.already_collected}>{selected.already_collected ? "已收录" : "收录到我的知识库"}</Button>
                    </form>
                  )}
                </div>
              </div>
              <article className="mt-6 whitespace-pre-wrap text-base leading-8 text-ink/85">{selected.content}</article>
              <div className="mt-8 border-t border-ink/10 pt-6">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <h3 className="text-xl font-semibold">评论</h3>
                  <span className="text-sm text-muted">{selected.stats?.comments || 0} 条公开评论</span>
                </div>
                <form action={`/academy/comment/${selected.id}`} method="post" className="mt-4 grid gap-3">
                  <HiddenCsrf token={data.csrf_token} />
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
                  )) : <p className="text-sm text-muted">暂无评论。</p>}
                </div>
              </div>
            </>
          ) : <p className="text-sm text-muted">请选择一篇公开文章。</p>}
        </Card>
      </div>
    </AppFrame>
  );
}

function Stat({ label, value }) {
  return (
    <div className="rounded-lg border border-ink/10 bg-white/45 p-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value || 0}</p>
    </div>
  );
}

function AdminAcademyPage({ data }) {
  const selected = data.selected_item;
  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Academy Ops" title="心智书院管理" subtitle="查看公开文章、互动统计和评论状态；必要时下架公开内容。" />
      <div className="mb-6">
        <Button href="/dashboard" variant="secondary">返回工作台</Button>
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
              <a
                key={item.id}
                href={`/admin/academy/view/${item.id}?search=${encodeURIComponent(data.current_search || "")}&category=${encodeURIComponent(data.current_category || "")}&author=${encodeURIComponent(data.current_author || "")}`}
                className={cx("rounded-lg border p-4 transition", selected?.id === item.id ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45 hover:border-ink/30")}
              >
                <p className="font-medium">{item.title}</p>
                <p className="mt-1 text-xs text-muted">{item.author || "未署名"} · 访问 {item.stats?.views || 0} · 收录 {item.stats?.collections || 0}</p>
              </a>
            )) : <p className="text-sm text-muted">暂无公开文章。</p>}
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
                <form action={`/admin/academy/remove/${selected.id}`} method="post">
                  <HiddenCsrf token={data.csrf_token} />
                  <input type="hidden" name="reason" value="不符合心智书院公开管理规则" />
                  <Button type="submit" variant="secondary">下架文章</Button>
                </form>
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
                          <form action={`/admin/academy/comment/delete/${comment.id}`} method="post">
                            <HiddenCsrf token={data.csrf_token} />
                            <input type="hidden" name="reason" value="不符合评论管理规则" />
                            <Button type="submit" variant="secondary">移除评论</Button>
                          </form>
                        )}
                      </div>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-ink/80">{comment.content}</p>
                      {comment.moderation_reason && <p className="mt-2 text-xs text-muted">审核说明：{comment.moderation_reason}</p>}
                    </div>
                  )) : <p className="text-sm text-muted">暂无评论。</p>}
                </div>
              </div>
            </>
          ) : <p className="text-sm text-muted">请选择一篇文章。</p>}
        </Card>
      </div>
    </AppFrame>
  );
}

function assessmentFieldValue(field, value) {
  if (field.type === "number") {
    if (value === "" || value === undefined || value === null) return "";
    const number = Number(value);
    return Number.isFinite(number) ? number : "";
  }
  return value || "";
}

function AssessmentPage({ data }) {
  const [selectedTool, setSelectedTool] = useState("");
  const [answers, setAnswers] = useState({});
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [lastResult, setLastResult] = useState(null);
  const [lastReportId, setLastReportId] = useState(null);
  const [concern, setConcern] = useState("");
  const [recommendations, setRecommendations] = useState([]);
  const questionnaires = data.questionnaires || [];
  const selected = useMemo(() => {
    if (!questionnaires.length) return null;
    return questionnaires.find((item) => item.tool_name === selectedTool) || questionnaires[0];
  }, [questionnaires, selectedTool]);
  const activeTool = selected?.tool_name || "";
  const isManual = selected?.type === "manual_score" || selected?.type === "manual_domains";
  const activeAnswers = answers[activeTool] || {};

  function updateQuestion(questionId, value) {
    setAnswers((current) => ({
      ...current,
      [activeTool]: { ...(current[activeTool] || {}), [questionId]: { value } },
    }));
  }

  function updateField(fieldId, value) {
    setAnswers((current) => ({
      ...current,
      [activeTool]: { ...(current[activeTool] || {}), [fieldId]: value },
    }));
  }

  async function submitAssessment(event) {
    event.preventDefault();
    setMessage("");
    if (!selected) return;
    const missing = isManual
      ? (selected.fields || []).some((field) => field.required !== false && assessmentFieldValue(field, activeAnswers[field.id]) === "")
      : (selected.questions || []).some((question) => activeAnswers[question.id]?.value === undefined);
    if (missing) {
      setMessage("请先完成当前量表的全部必填内容。");
      return;
    }
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("tool_name", activeTool);
    formData.set("answers_json", JSON.stringify(activeAnswers));
    setSubmitting(true);
    try {
      const result = await postForm("/api/assessment/submit", formData);
      setLastResult(result.assessment_result);
      setLastReportId(result.report_id);
      setMessage("测评已完成，报告已保存到你的历史报告。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function recommendAssessment(event) {
    event.preventDefault();
    setMessage("");
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    formData.set("concern", concern);
    try {
      const result = await postForm("/api/assessment/recommend", formData);
      setRecommendations(result.recommendations || []);
      if (result.recommendations?.[0]) setSelectedTool(result.recommendations[0].tool_name);
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Assessment" title="AI 心理测评" subtitle="选择需要的量表后在站内完成作答。系统会保存结构化计分和报告，默认仅自己可见。" />
      <div className="mb-6 flex flex-wrap gap-3">
        <Button href="/dashboard" variant="secondary">返回工作台</Button>
        {lastReportId && <Button href={`/view_report/${lastReportId}`} variant="copper">查看最新报告</Button>}
      </div>
      {message && <div className="mb-5 rounded-lg border border-ink/10 bg-white/65 px-4 py-3 text-sm text-muted">{message}</div>}
      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <Card className="h-fit">
          <form onSubmit={recommendAssessment} className="mb-5 grid gap-3 rounded-lg border border-ink/10 bg-white/35 p-4">
            <label className="block text-sm text-muted">
              <span className="mb-2 block">描述你的主要困扰</span>
              <textarea value={concern} onChange={(event) => setConcern(event.target.value)} rows={3} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white" placeholder="例如：最近睡不着、总担心、做事没动力" />
            </label>
            <Button type="submit" variant="secondary">推荐测评</Button>
            {recommendations.length > 0 && (
              <div className="grid gap-2 text-xs leading-5 text-muted">
                {recommendations.map((item) => <p key={item.tool_name}>· {item.questionnaire?.title}：{item.reason}</p>)}
              </div>
            )}
          </form>
          <h2 className="text-xl font-semibold">选择测评</h2>
          <div className="mt-5 grid max-h-[42rem] gap-2 overflow-y-auto pr-1 scrollbar-thin">
            {questionnaires.length ? questionnaires.map((item) => (
              <button
                key={item.tool_name}
                type="button"
                onClick={() => {
                  setSelectedTool(item.tool_name);
                  setMessage("");
                  setLastResult(null);
                }}
                className={cx("rounded-lg border p-4 text-left transition", activeTool === item.tool_name ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45 hover:border-ink/30")}
              >
                <span className="block font-medium">{item.title}</span>
                <span className="mt-1 block text-xs leading-5 text-muted">{item.description}</span>
              </button>
            )) : <p className="text-sm text-muted">暂无可用测评。</p>}
          </div>
        </Card>
        <div className="grid gap-6">
          {lastResult && (
            <Card className="border-moss/25 bg-moss/5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <p className="text-sm uppercase tracking-[0.2em] text-moss">Result</p>
                  <h2 className="mt-2 text-2xl font-semibold">{lastResult.title}</h2>
                  <p className="mt-2 text-sm text-muted">{lastResult.severity || "已完成计分"}</p>
                </div>
                {lastResult.score !== null && lastResult.score !== undefined && (
                  <span className="rounded-full bg-ink px-4 py-2 text-sm text-paper">
                    {Number.isInteger(lastResult.score) ? lastResult.score : Number(lastResult.score).toFixed(1)}
                  </span>
                )}
              </div>
              {lastResult.details?.recommendation && <p className="mt-4 text-sm leading-6 text-muted">{lastResult.details.recommendation}</p>}
              {(lastResult.details?.alerts || []).length > 0 && (
                <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm leading-6 text-red-700">{lastResult.details.alerts.join("；")}</div>
              )}
            </Card>
          )}
          {selected ? (
            <Card>
              <div className="border-b border-ink/10 pb-5">
                <p className="text-sm uppercase tracking-[0.2em] text-copper">{selected.type}</p>
                <h2 className="mt-2 text-3xl font-semibold">{selected.title}</h2>
                <p className="mt-3 text-sm leading-6 text-muted">{selected.description}</p>
                {selected.source && <p className="mt-2 text-xs leading-5 text-muted">来源/授权：{selected.source}</p>}
              </div>
              <form onSubmit={submitAssessment} className="mt-6 grid gap-5">
                {isManual ? (
                  <>
                    <div className="rounded-lg border border-blue/15 bg-blue/5 p-4 text-sm leading-6 text-muted">
                      该工具涉及授权量表或专业施测材料。系统不展示受保护题目，只接收已合规获得的结果。
                      {selected.official_url && <a className="ml-1 text-blue underline" href={selected.official_url} target="_blank" rel="noreferrer">{selected.official_label || "打开官方入口"}</a>}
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
                            value={assessmentFieldValue(field, activeAnswers[field.id])}
                            onChange={(event) => updateField(field.id, event.target.value)}
                            className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                          />
                        ) : (
                          <textarea
                            required={field.required === true}
                            value={assessmentFieldValue(field, activeAnswers[field.id])}
                            onChange={(event) => updateField(field.id, event.target.value)}
                            rows={4}
                            className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white"
                          />
                        )}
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
                            <label key={`${question.id}_${option.value}`} className={cx("flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-3 text-sm transition", activeAnswers[question.id]?.value === option.value ? "border-copper bg-copper/10 text-ink" : "border-ink/10 bg-paper/60 text-muted hover:border-ink/30")}>
                              <input type="radio" name={question.id} checked={activeAnswers[question.id]?.value === option.value} onChange={() => updateQuestion(question.id, option.value)} />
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
          ) : <p className="text-sm text-muted">请选择一个测评工具。</p>}
        </div>
      </div>
    </AppFrame>
  );
}

function SourceList({ title, items, kind }) {
  if (!items?.length) return null;
  return (
    <Card>
      <h3 className="text-xl font-semibold">{title}</h3>
      <div className="mt-4 grid gap-3">
        {items.map((item, index) => (
          <div key={item.id || item.url || index} className="rounded-lg border border-ink/10 bg-white/45 p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="font-medium">{item.title || "未命名资料"}</p>
              {kind === "knowledge" && <span className="rounded-full bg-blue/10 px-2 py-1 text-xs text-blue">{item.category || "知识库"}</span>}
            </div>
            {kind === "knowledge" && <p className="mt-1 text-xs text-muted">{item.author || "未署名"} · {item.tags || "未打标签"}</p>}
            <p className="mt-3 text-sm leading-6 text-muted">{item.excerpt || item.snippet}</p>
            {item.url && <a className="mt-3 inline-block text-sm text-blue underline" href={item.url} target="_blank" rel="noreferrer">打开来源</a>}
          </div>
        ))}
      </div>
    </Card>
  );
}

function CopilotPage({ data }) {
  const [prompt, setPrompt] = useState("");
  const [useKnowledge, setUseKnowledge] = useState(false);
  const [usePapers, setUsePapers] = useState(false);
  const [patientId, setPatientId] = useState("");
  const [reportId, setReportId] = useState("");
  const [knowledgeQuery, setKnowledgeQuery] = useState("");
  const [paperQuery, setPaperQuery] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState({ knowledge: [], papers: [] });
  const patients = data.patients || [];
  const selectedPatient = patients.find((patient) => String(patient.id) === String(patientId));
  const reports = selectedPatient?.reports || [];

  async function submitCopilot(event) {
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
    formData.set("knowledge_query", knowledgeQuery);
    formData.set("paper_query", paperQuery);
    setSubmitting(true);
    try {
      const result = await postForm("/api/copilot/query", formData);
      setAnswer(result.answer || "");
      setSources(result.sources || { knowledge: [], papers: [] });
      setMessage("Copilot 已完成本次分析。");
    } catch (error) {
      setMessage(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppFrame user={data.user}>
      <SectionTitle eyebrow="Dr. Copilot" title="临床 Copilot" subtitle="由咨询师显式选择上下文来源后生成辅助建议，所有患者和报告访问都会走平台授权与审计。" />
      <div className="mb-6 flex flex-wrap gap-3">
        <Button href="/dashboard" variant="secondary">返回工作台</Button>
        <Button href="/knowledge_base" variant="secondary">我的知识库</Button>
      </div>
      {message && <div className="mb-5 rounded-lg border border-ink/10 bg-white/65 px-4 py-3 text-sm text-muted">{message}</div>}
      <div className="grid gap-6 lg:grid-cols-[390px_1fr]">
        <div className="grid content-start gap-6">
          <Card>
            <h2 className="text-xl font-semibold">上下文选项</h2>
            <div className="mt-5 grid gap-3">
              <label className={cx("flex items-start gap-3 rounded-lg border p-4 transition", useKnowledge ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45")}>
                <input type="checkbox" checked={useKnowledge} onChange={(event) => setUseKnowledge(event.target.checked)} className="mt-1" />
                <span><span className="font-medium">检索我的知识库</span><span className="mt-1 block text-xs leading-5 text-muted">只检索你自己的知识条目和已收录文章。</span></span>
              </label>
              {useKnowledge && <input value={knowledgeQuery} onChange={(event) => setKnowledgeQuery(event.target.value)} placeholder="知识库关键词，留空则使用医生问题" className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-sm text-ink outline-none transition focus:border-ink/40 focus:bg-white" />}
              <label className={cx("flex items-start gap-3 rounded-lg border p-4 transition", usePapers ? "border-copper bg-copper/10" : "border-ink/10 bg-white/45")}>
                <input type="checkbox" checked={usePapers} onChange={(event) => setUsePapers(event.target.checked)} className="mt-1" />
                <span><span className="font-medium">查询论文/指南</span><span className="mt-1 block text-xs leading-5 text-muted">用于补充外部研究线索，网络不可用时会自动降级。</span></span>
              </label>
              {usePapers && <input value={paperQuery} onChange={(event) => setPaperQuery(event.target.value)} placeholder="论文或指南关键词，留空则使用医生问题" className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-sm text-ink outline-none transition focus:border-ink/40 focus:bg-white" />}
            </div>
          </Card>
          <Card>
            <h2 className="text-xl font-semibold">来访者与报告</h2>
            <div className="mt-5 grid gap-4">
              <label className="block text-sm text-muted">
                <span className="mb-2 block">指定来访者</span>
                <select value={patientId} onChange={(event) => { setPatientId(event.target.value); setReportId(""); }} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition focus:border-ink/40 focus:bg-white">
                  <option value="">不指定</option>
                  {patients.map((patient) => <option key={patient.id} value={patient.id}>{patient.display_name} · {patient.account_email}</option>)}
                </select>
              </label>
              <label className="block text-sm text-muted">
                <span className="mb-2 block">指定报告</span>
                <select value={reportId} onChange={(event) => setReportId(event.target.value)} disabled={!selectedPatient} className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition disabled:opacity-60 focus:border-ink/40 focus:bg-white">
                  <option value="">不指定</option>
                  {reports.map((report) => <option key={report.id} value={report.id}>{report.created_at_full || report.created_at} 测评报告</option>)}
                </select>
              </label>
            </div>
          </Card>
        </div>
        <div className="grid gap-6">
          <Card>
            <form onSubmit={submitCopilot} className="grid gap-4">
              <TextArea label="医生问题" name="prompt" rows={7} value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="例如：结合这份报告，下一次咨询应优先评估哪些风险和治疗目标？" />
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm text-muted">当前选择：{useKnowledge ? "知识库 " : ""}{usePapers ? "论文/指南 " : ""}{selectedPatient ? "来访者 " : ""}{reportId ? "报告" : ""}{(!useKnowledge && !usePapers && !selectedPatient && !reportId) ? "仅通用问题" : ""}</p>
                <Button type="submit" disabled={submitting}>{submitting ? "分析中..." : "发送给 Copilot"}</Button>
              </div>
            </form>
          </Card>
          {answer ? (
            <Card>
              <div className="border-b border-ink/10 pb-4">
                <p className="text-sm uppercase tracking-[0.2em] text-copper">Answer</p>
                <h2 className="mt-2 text-2xl font-semibold">辅助建议</h2>
              </div>
              <article className="mt-5 whitespace-pre-wrap text-base leading-8 text-ink/85">{answer}</article>
            </Card>
          ) : <p className="rounded-lg border border-dashed border-ink/15 bg-white/35 p-6 text-sm text-muted">选择需要的上下文并输入问题后，Copilot 会在这里返回结果。</p>}
          <SourceList title="知识库来源" items={sources.knowledge} kind="knowledge" />
          <SourceList title="论文/指南来源" items={sources.papers} kind="paper" />
        </div>
      </div>
    </AppFrame>
  );
}

function Root() {
  if (page === "login") return <LoginPage data={pageData} />;
  if (page === "dashboard") return <DashboardPage data={pageData} />;
  if (page === "assessment") return <AssessmentPage data={pageData} />;
  if (page === "copilot") return <CopilotPage data={pageData} />;
  if (page === "doctors") return <DoctorsPage data={pageData} />;
  if (page === "patient_file") return <PatientFilePage data={pageData} />;
  if (page === "report_detail") return <ReportDetailPage data={pageData} />;
  if (page === "knowledge_base") return <KnowledgeBasePage data={pageData} />;
  if (page === "academy") return <AcademyPage data={pageData} />;
  if (page === "admin_academy") return <AdminAcademyPage data={pageData} />;
  return <LoginPage data={pageData} />;
}

ReactDOM.createRoot(document.getElementById("root")).render(<Root />);

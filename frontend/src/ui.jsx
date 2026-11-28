import { motion, useScroll, useTransform } from "framer-motion";
import { LogOut, Search, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { logout } from "./api";

export const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { duration: 0.65, ease: [0.22, 1, 0.36, 1] } }
};

export const fadeText = {
  hidden: { opacity: 0, y: 14, filter: "blur(6px)" },
  show: { opacity: 1, y: 0, filter: "blur(0px)", transition: { duration: 0.75 } }
};

export const stagger = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } }
};

export function cx(...classes) {
  return classes.filter(Boolean).join(" ");
}

export function roleLabel(role) {
  return { patient: "来访者", doctor: "心理咨询师", admin: "管理员" }[role] || role;
}

export function AppFrame({ children, user, compact = false }) {
  const [scrolled, setScrolled] = useState(false);
  const { scrollY } = useScroll();
  const y1 = useTransform(scrollY, [0, 700], [0, -88]);
  const y2 = useTransform(scrollY, [0, 700], [0, 64]);
  const navigate = useNavigate();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen overflow-hidden bg-paper text-ink">
      <motion.div style={{ y: y1 }} className="pointer-events-none fixed -left-24 top-20 h-80 w-80 rounded-full bg-copper/10 blur-3xl" />
      <motion.div style={{ y: y2 }} className="pointer-events-none fixed right-[-7rem] top-72 h-96 w-96 rounded-full bg-blue/10 blur-3xl" />
      <header className={cx("fixed inset-x-0 top-0 z-50 border-b border-ink/10 bg-paper/80 backdrop-blur-xl transition-shadow duration-300", scrolled && "shadow-soft")}>
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5 sm:px-8">
          <Link to="/dashboard" className="flex items-center gap-3">
            <span className="grid h-8 w-8 place-items-center rounded-full border border-ink/15 bg-ink text-sm text-paper">Ψ</span>
            <span className="font-semibold tracking-tight">Sunshine Sanctuary</span>
          </Link>
          <nav className="flex items-center gap-3 text-sm text-muted">
            {user && <span className="hidden sm:inline">{user.display_name} · {roleLabel(user.role)}</span>}
            {user ? (
              <button onClick={handleLogout} className="inline-flex items-center gap-2 rounded-full border border-ink/15 px-4 py-2 text-ink transition hover:border-ink/40">
                <LogOut size={16} />
                退出
              </button>
            ) : (
              <Link className="rounded-full border border-ink/15 px-4 py-2 text-ink transition hover:border-ink/40" to="/login">
                登录
              </Link>
            )}
          </nav>
        </div>
      </header>
      <main className={cx("relative z-10 mx-auto max-w-7xl px-5 pb-20 pt-24 sm:px-8", compact && "max-w-4xl")}>
        {children}
      </main>
      <div className="grain" />
    </div>
  );
}

export function SectionTitle({ eyebrow, title, subtitle }) {
  return (
    <motion.div variants={stagger} initial="hidden" whileInView="show" viewport={{ once: false, amount: 0.35 }} className="mb-8 max-w-3xl">
      {eyebrow && <motion.p variants={fadeText} className="mb-3 text-sm font-medium uppercase tracking-[0.22em] text-copper">{eyebrow}</motion.p>}
      <motion.h1 variants={fadeText} className="text-balance text-4xl font-semibold tracking-tight text-ink sm:text-6xl">{title}</motion.h1>
      {subtitle && <motion.p variants={fadeText} className="mt-5 max-w-2xl text-base leading-7 text-muted sm:text-lg">{subtitle}</motion.p>}
    </motion.div>
  );
}

export function Card({ children, className = "" }) {
  return (
    <motion.section variants={fadeUp} initial="hidden" whileInView="show" viewport={{ once: false, amount: 0.18 }} className={cx("rounded-lg border border-ink/10 bg-white/58 p-6 shadow-soft backdrop-blur", className)}>
      {children}
    </motion.section>
  );
}

export function Button({ children, type = "button", variant = "primary", className = "", ...props }) {
  return (
    <button
      type={type}
      className={cx(
        "inline-flex items-center justify-center rounded-full px-5 py-2.5 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-60",
        variant === "primary" && "bg-ink text-paper hover:bg-ink/90",
        variant === "secondary" && "border border-ink/15 text-ink hover:border-ink/40 hover:bg-white/60",
        variant === "copper" && "bg-copper text-white hover:bg-copper/90",
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function AnchorButton({ children, to, href, variant = "primary", className = "" }) {
  const classes = cx(
    "inline-flex items-center justify-center rounded-full px-5 py-2.5 text-sm font-medium transition",
    variant === "primary" && "bg-ink text-paper hover:bg-ink/90",
    variant === "secondary" && "border border-ink/15 text-ink hover:border-ink/40 hover:bg-white/60",
    variant === "copper" && "bg-copper text-white hover:bg-copper/90",
    className
  );
  if (href) return <a className={classes} href={href}>{children}</a>;
  return <Link className={classes} to={to}>{children}</Link>;
}

export function Input({ label, name, type = "text", defaultValue = "", placeholder = "", required = false, minLength }) {
  return (
    <label className="block text-sm text-muted">
      <span className="mb-2 block">{label}</span>
      <input className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition placeholder:text-muted/50 focus:border-ink/40 focus:bg-white" type={type} name={name} defaultValue={defaultValue} placeholder={placeholder} required={required} minLength={minLength} />
    </label>
  );
}

export function TextArea({ label, name, defaultValue = "", value, onChange, placeholder = "", rows = 4 }) {
  return (
    <label className="block text-sm text-muted">
      <span className="mb-2 block">{label}</span>
      <textarea className="w-full rounded-lg border border-ink/10 bg-white/70 px-4 py-3 text-ink outline-none transition placeholder:text-muted/50 focus:border-ink/40 focus:bg-white" name={name} defaultValue={value === undefined ? defaultValue : undefined} value={value} onChange={onChange} placeholder={placeholder} rows={rows} />
    </label>
  );
}

export function EmptyState({ children = "暂无数据。" }) {
  return (
    <div className="rounded-lg border border-dashed border-ink/15 bg-white/35 p-6 text-sm text-muted">
      {children}
    </div>
  );
}

export function LoadingScreen() {
  return (
    <AppFrame compact>
      <div className="grid min-h-[50vh] place-items-center text-muted">加载中...</div>
    </AppFrame>
  );
}

export function ErrorPanel({ message }) {
  return (
    <Card>
      <div className="flex items-center gap-3 text-red-700">
        <ShieldCheck size={18} />
        <span>{message}</span>
      </div>
    </Card>
  );
}

export function SearchIcon() {
  return <Search size={16} />;
}

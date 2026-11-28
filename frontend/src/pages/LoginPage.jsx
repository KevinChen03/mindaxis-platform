import { motion } from "framer-motion";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getSession, login, register } from "../api";
import { formDataFromEvent } from "../hooks";
import { AppFrame, Button, Card, Input, SectionTitle, fadeUp, stagger } from "../ui";

export default function LoginPage() {
  const [csrfToken, setCsrfToken] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    getSession().then((session) => {
      setCsrfToken(session.csrf_token);
      if (session.authenticated) navigate("/dashboard", { replace: true });
    });
  }, [navigate]);

  async function handleLogin(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", csrfToken);
    setSubmitting(true);
    setError("");
    try {
      await login(formData);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRegister(event) {
    const formData = formDataFromEvent(event);
    formData.set("csrf_token", csrfToken);
    setSubmitting(true);
    setError("");
    try {
      await register(formData);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppFrame compact>
      <section className="grid min-h-[calc(100vh-8rem)] items-center gap-10 lg:grid-cols-[1.05fr_.95fr]">
        <SectionTitle
          eyebrow="Intelligent Psychological Healing"
          title="不止于倾听，更懂你未言的心声。"
          subtitle="使用邮箱登录。首次使用请先注册账号。"
        />
        <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-4">
          {error && (
            <motion.div variants={fadeUp} className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </motion.div>
          )}
          <Card>
            <h2 className="text-xl font-semibold">登录</h2>
            <p className="mt-2 text-sm text-muted">Welcome back. There's always shelter here for you.</p>
            <form onSubmit={handleLogin} className="mt-6 grid gap-4">
              <Input label="邮箱账号" name="account_email" type="email" required placeholder="admin@example.local" />
              <Input label="密码" name="password" type="password" required placeholder="输入密码" />
              <Button type="submit" disabled={submitting}>进入控制台</Button>
            </form>
          </Card>
          <Card>
            <h2 className="text-xl font-semibold">注册</h2>
            <p className="mt-2 text-sm text-muted">Step in. Let the first light touch the corners of your heart.</p>
            <form onSubmit={handleRegister} className="mt-6 grid gap-4">
              <Input label="唯一邮箱账号" name="account_email" type="email" required placeholder="name@example.com" />
              <Input label="展示名称" name="username" required placeholder="你的名称" />
              <Input label="密码" name="password" type="password" required minLength={8} placeholder="至少 8 位" />
              <Button type="submit" variant="secondary" disabled={submitting}>创建账号</Button>
            </form>
          </Card>
        </motion.div>
      </section>
    </AppFrame>
  );
}

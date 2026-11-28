import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { getDoctors, submitForm } from "../api";
import { useAsyncData } from "../hooks";
import { AppFrame, Button, Card, EmptyState, ErrorPanel, LoadingScreen, SectionTitle, stagger } from "../ui";

export default function DoctorsPage() {
  const navigate = useNavigate();
  const { loading, data, error } = useAsyncData(getDoctors, []);

  if (loading) return <LoadingScreen />;
  if (error) return <AppFrame compact><ErrorPanel message={error} /></AppFrame>;

  async function requestBind(doctorId) {
    const formData = new FormData();
    formData.set("csrf_token", data.csrf_token);
    await submitForm(`/request_bind/${doctorId}`, formData);
    navigate("/dashboard");
  }

  return (
    <AppFrame>
      <SectionTitle eyebrow="Directory" title="平台认证咨询师" subtitle="用更少信息完成有效判断：资质、地点、擅长方向和简短介绍。" />
      <motion.div variants={stagger} initial="hidden" animate="show" className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {(data.doctors || []).length ? data.doctors.map((doc) => (
          <Card key={doc.id}>
            <p className="text-sm uppercase tracking-[0.2em] text-copper">Clinician</p>
            <h2 className="mt-3 text-2xl font-semibold">Dr. {doc.display_name}</h2>
            <div className="mt-4 grid gap-2 text-sm text-muted">
              <p>{doc.doctor_title || "认证心理咨询师"}</p>
              {doc.doctor_degree && <p>学位：{doc.doctor_degree}</p>}
              {doc.doctor_workplace && <p>工作地点：{doc.doctor_workplace}</p>}
              {doc.doctor_specialty && <p>擅长方向：{doc.doctor_specialty}</p>}
            </div>
            {doc.doctor_bio && <p className="mt-4 text-sm leading-6 text-muted">{doc.doctor_bio}</p>}
            <Button type="button" className="mt-6" onClick={() => requestBind(doc.id)}>发送绑定申请</Button>
          </Card>
        )) : <EmptyState>平台目前暂无认证咨询师入驻。</EmptyState>}
      </motion.div>
    </AppFrame>
  );
}

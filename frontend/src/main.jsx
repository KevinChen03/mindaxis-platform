import React from "react";
import ReactDOM from "react-dom/client";
import { Navigate, RouterProvider, createBrowserRouter } from "react-router-dom";
import "./styles.css";
import DashboardPage from "./pages/DashboardPage.jsx";
import DoctorsPage from "./pages/DoctorsPage.jsx";
import KnowledgeBasePage from "./pages/KnowledgeBasePage.jsx";
import AcademyAdminPage from "./pages/AcademyAdminPage.jsx";
import AssessmentPage from "./pages/AssessmentPage.jsx";
import CopilotPage from "./pages/CopilotPage.jsx";
import CasePage from "./pages/CasePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import PatientFilePage from "./pages/PatientFilePage.jsx";
import ReportDetailPage from "./pages/ReportDetailPage.jsx";

const router = createBrowserRouter([
  { path: "/", element: <Navigate to="/login" replace /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/dashboard", element: <DashboardPage /> },
  { path: "/assessment", element: <AssessmentPage /> },
  { path: "/copilot", element: <CopilotPage /> },
  { path: "/doctors", element: <DoctorsPage /> },
  { path: "/patients/:patientId", element: <PatientFilePage /> },
  { path: "/cases/:caseId", element: <CasePage /> },
  { path: "/reports/:reportId", element: <ReportDetailPage /> },
  { path: "/knowledge-base", element: <KnowledgeBasePage /> },
  { path: "/knowledge-base/:articleId", element: <KnowledgeBasePage /> },
  { path: "/academy", element: <KnowledgeBasePage mode="academy" /> },
  { path: "/academy/:articleId", element: <KnowledgeBasePage mode="academy" /> },
  { path: "/admin/academy", element: <AcademyAdminPage /> },
  { path: "/admin/academy/:articleId", element: <AcademyAdminPage /> },
  { path: "*", element: <Navigate to="/dashboard" replace /> }
]);

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <RouterProvider router={router} />
  </React.StrictMode>
);

import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import {
  ActivityPage, AssistantPage, DashboardPage, DocumentsPage,
  EvaluationPage, KnowledgeGraphPage, SettingsPage,
} from "./pages/Pages";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<DashboardPage />} />
        <Route path="assistant" element={<AssistantPage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="knowledge-graph" element={<KnowledgeGraphPage />} />
        <Route path="activity" element={<ActivityPage />} />
        <Route path="evaluation" element={<EvaluationPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

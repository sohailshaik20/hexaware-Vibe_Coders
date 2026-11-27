import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import AdminLayout from "./components/AdminLayout";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Overview from "./pages/admin/Overview";
import Challenges from "./pages/admin/Challenges";
import ChallengeEditor from "./pages/admin/ChallengeEditor";
import Candidates from "./pages/admin/Candidates";
import Results from "./pages/admin/Results";
import SessionDetail from "./pages/admin/SessionDetail";
import TokenAnalytics from "./pages/admin/TokenAnalytics";
import AuditLog from "./pages/admin/AuditLog";
import Leaderboard from "./pages/admin/Leaderboard";
import Assignments from "./pages/candidate/Assignments";
import Workspace from "./pages/candidate/Workspace";

function Protected({ role, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to={user.role === "admin" ? "/admin" : "/candidate"} replace />;
  return children;
}

export default function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/admin" element={<Protected role="admin"><AdminLayout /></Protected>}>
        <Route index element={<Overview />} />
        <Route path="challenges" element={<Challenges />} />
        <Route path="challenges/new" element={<ChallengeEditor />} />
        <Route path="challenges/:id" element={<ChallengeEditor />} />
        <Route path="candidates" element={<Candidates />} />
        <Route path="results" element={<Results />} />
        <Route path="results/:id" element={<SessionDetail />} />
        <Route path="leaderboard" element={<Leaderboard />} />
        <Route path="tokens" element={<TokenAnalytics />} />
        <Route path="audit" element={<AuditLog />} />
      </Route>
      <Route path="/candidate" element={<Protected role="candidate"><Assignments /></Protected>} />
      <Route path="/candidate/session/:id" element={<Protected role="candidate"><Workspace /></Protected>} />
      <Route path="*" element={<Navigate to={user ? (user.role === "admin" ? "/admin" : "/candidate") : "/login"} replace />} />
    </Routes>
  );
}

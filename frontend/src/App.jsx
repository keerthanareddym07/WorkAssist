import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider, useAuth } from "./context/AuthContext";
import AdminLayout from "./layouts/AdminLayout";
import EmployeeLayout from "./layouts/EmployeeLayout";
import AdminDashboardPage from "./pages/admin/AdminDashboardPage";
import AdminEmployeesPage from "./pages/admin/AdminEmployeesPage";
import AdminLoginPage from "./pages/admin/AdminLoginPage";
import AdminTicketDetailPage from "./pages/admin/AdminTicketDetailPage";
import AdminTicketsPage from "./pages/admin/AdminTicketsPage";
import LoginPage from "./pages/auth/LoginPage";
import RegisterPage from "./pages/auth/RegisterPage";
import ConversationHistoryPage from "./pages/employee/ConversationHistoryPage";
import EmployeeChatPage from "./pages/employee/EmployeeChatPage";
import EmployeeDashboardPage from "./pages/employee/EmployeeDashboardPage";
import EmployeeProfilePage from "./pages/employee/EmployeeProfilePage";
import TicketDetailsPage from "./pages/employee/TicketDetailsPage";
import TicketHistoryPage from "./pages/employee/TicketHistoryPage";

function RoleHomeRedirect() {
  const { isAuthenticated, user, loading } = useAuth();
  if (loading) return null;
  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }
  return (
    <Navigate
      to={user.role === "admin" ? "/admin/dashboard" : "/employee/dashboard"}
      replace
    />
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<RoleHomeRedirect />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/admin/login" element={<AdminLoginPage />} />

          {/* Employee Portal */}
          <Route
            path="/employee"
            element={
              <ProtectedRoute requiredRole="employee">
                <EmployeeLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<EmployeeDashboardPage />} />
            <Route path="chat" element={<EmployeeChatPage />} />
            <Route path="chat/:conversationId" element={<EmployeeChatPage />} />
            <Route path="conversations" element={<ConversationHistoryPage />} />
            <Route path="tickets" element={<TicketHistoryPage />} />
            <Route path="tickets/:ticketId" element={<TicketDetailsPage />} />
            <Route path="profile" element={<EmployeeProfilePage />} />
          </Route>

          {/* Administrator Portal */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute requiredRole="admin">
                <AdminLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboardPage />} />
            <Route path="tickets" element={<AdminTicketsPage />} />
            <Route path="tickets/:ticketId" element={<AdminTicketDetailPage />} />
            <Route path="employees" element={<AdminEmployeesPage />} />
          </Route>

          <Route path="/dashboard" element={<RoleHomeRedirect />} />
          <Route path="*" element={<RoleHomeRedirect />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;

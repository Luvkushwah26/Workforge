import { Routes, Route } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import AdminRoute from "./components/AdminRoute";
import DashboardLayout from "./layouts/DashboardLayout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Projects from "./pages/Projects";
import Tasks from "./pages/Tasks";
import TaskDetail from "./pages/TaskDetail";
import Categories from "./pages/Categories";
import Team from "./pages/Team";
import Profile from "./pages/Profile";
import Settings from "./pages/Settings";
import Notifications from "./pages/Notifications";
import Activity from "./pages/Activity";
import Clients from "./pages/Clients";
import ClientDetail from "./pages/ClientDetail";
import CRM from "./pages/CRM";
import CRMDetail from "./pages/CRMDetail";
import Support from "./pages/Support";
import SupportDetail from "./pages/SupportDetail";
import Documents from "./pages/Documents";
import DocumentDetail from "./pages/DocumentDetail";
import FinanceList from "./pages/FinanceList";
import FinanceDetail from "./pages/FinanceDetail";
import ResourceList from "./pages/ResourceList";
import ResourceDetail from "./pages/ResourceDetail";
import Attendance from "./pages/Attendance";
import Leave from "./pages/Leave";
import LeaveDetail from "./pages/LeaveDetail";
import Calendar from "./pages/Calendar";
import Search from "./pages/Search";
import DirectoryProfile from "./pages/DirectoryProfile";
import Reports from "./pages/Reports";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/projects" element={<Projects />} />
          <Route path="/tasks" element={<Tasks />} />
          <Route path="/tasks/:id" element={<TaskDetail />} />
          <Route path="/categories" element={<Categories />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/activity" element={<Activity />} />
          <Route path="/attendance" element={<Attendance />} />
          <Route path="/calendar" element={<Calendar />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/search" element={<Search />} />
          <Route path="/directory/:id" element={<DirectoryProfile />} />
          <Route path="/leave" element={<Leave />} />
          <Route path="/leave/:id" element={<LeaveDetail />} />
          {["employees", "knowledge", "assets"].map((kind) => <Route key={kind} path={`/${kind}`} element={<ResourceList key={kind} kind={kind} />} />)}
          {["employees", "knowledge", "assets"].map((kind) => <Route key={`${kind}-detail`} path={`/${kind}/:id`} element={<ResourceDetail key={kind} kind={kind} />} />)}
          <Route path="/clients" element={<Clients />} />
          <Route path="/clients/:id" element={<ClientDetail />} />
          <Route path="/crm" element={<CRM />} />
          <Route path="/support" element={<Support />} />
          <Route path="/support/:id" element={<SupportDetail />} />
          <Route path="/documents" element={<Documents />} />
          <Route path="/documents/:id" element={<DocumentDetail />} />
          {["subscriptions", "invoices", "payments", "expenses"].map((kind) => <Route key={kind} path={`/${kind}`} element={<FinanceList key={kind} kind={kind} />} />)}
          {["subscriptions", "invoices", "payments", "expenses"].map((kind) => <Route key={`${kind}-detail`} path={`/${kind}/:id`} element={<FinanceDetail key={kind} kind={kind} />} />)}
          <Route path="/crm/leads/:id" element={<CRMDetail key="lead" kind="leads" />} />
          <Route path="/crm/opportunities/:id" element={<CRMDetail key="opportunity" kind="opportunities" />} />

          <Route element={<AdminRoute />}>
            <Route path="/team" element={<Team />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  );
}

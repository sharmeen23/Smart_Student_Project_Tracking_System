import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import DashboardLayout from './layouts/DashboardLayout';
import ProtectedRoute, { RoleRedirect } from './routes/ProtectedRoute';

import LoginPage from './pages/auth/LoginPage';
import AcceptInvitationPage from './pages/auth/AcceptInvitationPage';
import NotificationsPage from './pages/shared/NotificationsPage';
import ProfilePage from './pages/shared/ProfilePage';

import AdminDashboard from './pages/admin/AdminDashboard';
import AdminUsersPage from './pages/admin/AdminUsersPage';
import AdminInvitationsPage from './pages/admin/AdminInvitationsPage';

import CoordinatorDashboard from './pages/coordinator/CoordinatorDashboard';
import CoordinatorCyclesPage from './pages/coordinator/CoordinatorCyclesPage';
import CoordinatorRegistrationsPage from './pages/coordinator/CoordinatorRegistrationsPage';
import CoordinatorTeamsPage from './pages/coordinator/CoordinatorTeamsPage';
import CoordinatorMentorsPage from './pages/coordinator/CoordinatorMentorsPage';
import CoordinatorMilestonesPage from './pages/coordinator/CoordinatorMilestonesPage';
import CoordinatorCriteriaPage from './pages/coordinator/CoordinatorCriteriaPage';
import CoordinatorWithdrawalsPage from './pages/coordinator/CoordinatorWithdrawalsPage';
import CoordinatorReportsPage from './pages/coordinator/CoordinatorReportsPage';

import MentorDashboard from './pages/mentor/MentorDashboard';
import MentorTeamsPage from './pages/mentor/MentorTeamsPage';
import MentorSubmissionsPage from './pages/mentor/MentorSubmissionsPage';
import MentorEvaluationsPage from './pages/mentor/MentorEvaluationsPage';

import StudentDashboard from './pages/student/StudentDashboard';
import StudentCyclesPage from './pages/student/StudentCyclesPage';
import StudentRegistrationsPage from './pages/student/StudentRegistrationsPage';
import StudentProjectPage from './pages/student/StudentProjectPage';
import StudentMilestonesPage from './pages/student/StudentMilestonesPage';
import StudentSubmissionsPage from './pages/student/StudentSubmissionsPage';
import StudentMarksPage from './pages/student/StudentMarksPage';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/accept-invitation" element={<AcceptInvitationPage />} />
      <Route path="/" element={<RoleRedirect />} />

      {/* Shared Authenticated Routes */}
      <Route element={<ProtectedRoute allowedRoles={['ADMIN', 'COORDINATOR', 'MENTOR', 'STUDENT']} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/profile" element={<ProfilePage />} />
        </Route>
      </Route>

      {/* Admin Routes */}
      <Route element={<ProtectedRoute allowedRoles={['ADMIN']} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/admin" element={<AdminDashboard />} />
          <Route path="/admin/users" element={<AdminUsersPage />} />
          <Route path="/admin/invitations" element={<AdminInvitationsPage />} />
        </Route>
      </Route>

      {/* Coordinator Routes */}
      <Route element={<ProtectedRoute allowedRoles={['COORDINATOR']} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/coordinator" element={<CoordinatorDashboard />} />
          <Route path="/coordinator/cycles" element={<CoordinatorCyclesPage />} />
          <Route path="/coordinator/registrations" element={<CoordinatorRegistrationsPage />} />
          <Route path="/coordinator/teams" element={<CoordinatorTeamsPage />} />
          <Route path="/coordinator/mentors" element={<CoordinatorMentorsPage />} />
          <Route path="/coordinator/milestones" element={<CoordinatorMilestonesPage />} />
          <Route path="/coordinator/criteria" element={<CoordinatorCriteriaPage />} />
          <Route path="/coordinator/withdrawals" element={<CoordinatorWithdrawalsPage />} />
          <Route path="/coordinator/reports" element={<CoordinatorReportsPage />} />
        </Route>
      </Route>

      {/* Mentor Routes */}
      <Route element={<ProtectedRoute allowedRoles={['MENTOR']} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/mentor" element={<MentorDashboard />} />
          <Route path="/mentor/teams" element={<MentorTeamsPage />} />
          <Route path="/mentor/submissions" element={<MentorSubmissionsPage />} />
          <Route path="/mentor/evaluations" element={<MentorEvaluationsPage />} />
        </Route>
      </Route>

      {/* Student Routes */}
      <Route element={<ProtectedRoute allowedRoles={['STUDENT']} />}>
        <Route element={<DashboardLayout />}>
          <Route path="/student" element={<StudentDashboard />} />
          <Route path="/student/cycles" element={<StudentCyclesPage />} />
          <Route path="/student/registrations" element={<StudentRegistrationsPage />} />
          <Route path="/student/project" element={<StudentProjectPage />} />
          <Route path="/student/milestones" element={<StudentMilestonesPage />} />
          <Route path="/student/submissions" element={<StudentSubmissionsPage />} />
          <Route path="/student/marks" element={<StudentMarksPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}

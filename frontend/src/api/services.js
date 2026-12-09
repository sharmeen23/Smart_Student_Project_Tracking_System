import apiClient from './client';

export const authApi = {
  login: (payload) => apiClient.post('/auth/login/', payload),
  logout: (refresh) => apiClient.post('/auth/logout/', { refresh }),
  me: () => apiClient.get('/auth/me/'),
  updateProfile: (payload) => apiClient.patch('/auth/me/', payload),
  changePassword: (payload) => apiClient.post('/auth/change-password/', payload),
  verifyInvitation: (token) => apiClient.get('/auth/invitations/verify/', { params: { token } }),
  acceptInvitation: (payload) => apiClient.post('/auth/invitations/accept/', payload),
};

export const accountsApi = {
  getStats: () => apiClient.get('/accounts/stats/'),
  listUsers: (params) => apiClient.get('/accounts/users/', { params }),
  createUser: (payload) => apiClient.post('/accounts/users/', payload),
  updateUser: (id, payload) => apiClient.patch(`/accounts/users/${id}/`, payload),
  toggleUserActive: (id) => apiClient.post(`/accounts/users/${id}/toggle-active/`),
  listInvitations: (params) => apiClient.get('/accounts/invitations/', { params }),
  createInvitation: (payload) => apiClient.post('/accounts/invitations/', payload),
  resendInvitation: (id) => apiClient.post(`/accounts/invitations/${id}/resend/`),
  revokeInvitation: (id) => apiClient.post(`/accounts/invitations/${id}/revoke/`),
  searchStudents: (q) => apiClient.get('/accounts/students/search/', { params: { q } }),
  listMentors: (q) => apiClient.get('/accounts/mentors/', { params: { q } }),
};

export const cyclesApi = {
  list: (params) => apiClient.get('/project-cycles/', { params }),
  get: (id) => apiClient.get(`/project-cycles/${id}/`),
  create: (payload) => apiClient.post('/project-cycles/', payload),
  update: (id, payload) => apiClient.patch(`/project-cycles/${id}/`, payload),
  toggleActive: (id) => apiClient.post(`/project-cycles/${id}/toggle-active/`),
};

export const registrationsApi = {
  list: (params) => apiClient.get('/registrations/', { params }),
  get: (id) => apiClient.get(`/registrations/${id}/`),
  create: (payload) => apiClient.post('/registrations/', payload),
  update: (id, payload) => apiClient.patch(`/registrations/${id}/`, payload),
  submit: (id) => apiClient.post(`/registrations/${id}/submit/`),
  editMembers: (id, payload) => apiClient.post(`/registrations/${id}/edit-members/`, payload),
  approve: (id, payload) => apiClient.post(`/registrations/${id}/approve/`, payload),
  requestRevision: (id, payload) => apiClient.post(`/registrations/${id}/request-revision/`, payload),
  reject: (id, payload) => apiClient.post(`/registrations/${id}/reject/`, payload),
  withdraw: (id, payload) => apiClient.post(`/registrations/${id}/withdraw/`, payload),
  requestWithdrawal: (id, payload) => apiClient.post(`/registrations/${id}/request-withdrawal/`, payload),
  listWithdrawalRequests: (params) => apiClient.get('/registrations/withdrawal-requests/', { params }),
  reviewWithdrawalRequest: (id, payload) =>
    apiClient.post(`/registrations/withdrawal-requests/${id}/review/`, payload),
};

export const projectsApi = {
  list: (params) => apiClient.get('/projects/', { params }),
  get: (id) => apiClient.get(`/projects/${id}/`),
  markCompleted: (id) => apiClient.post(`/projects/${id}/mark-completed/`),
};

export const teamsApi = {
  list: (params) => apiClient.get('/teams/', { params }),
  get: (id) => apiClient.get(`/teams/${id}/`),
  modifyMembers: (id, payload) => apiClient.post(`/teams/${id}/modify-members/`, payload),
  getMembershipLogs: (id) => apiClient.get(`/teams/${id}/membership-logs/`),
};

export const mentorAssignmentsApi = {
  list: (params) => apiClient.get('/mentor-assignments/', { params }),
  assign: (payload) => apiClient.post('/mentor-assignments/', payload),
  unassign: (id) => apiClient.post(`/mentor-assignments/${id}/unassign/`),
};

export const milestonesApi = {
  list: (params) => apiClient.get('/milestones/', { params }),
  upcoming: () => apiClient.get('/milestones/upcoming/'),
  create: (payload) => apiClient.post('/milestones/', payload),
  update: (id, payload) => apiClient.patch(`/milestones/${id}/`, payload),
  remove: (id) => apiClient.delete(`/milestones/${id}/`),
};

export const submissionsApi = {
  list: (params) => apiClient.get('/submissions/', { params }),
  create: (formData) =>
    apiClient.post('/submissions/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  review: (id, payload) => apiClient.post(`/submissions/${id}/review/`, payload),
  downloadFile: (fileId) =>
    apiClient.get(`/submissions/files/${fileId}/download/`, { responseType: 'blob' }),
};

export const evaluationsApi = {
  listCriteria: (params) => apiClient.get('/evaluations/criteria/', { params }),
  createCriteria: (payload) => apiClient.post('/evaluations/criteria/', payload),
  updateCriteria: (id, payload) => apiClient.patch(`/evaluations/criteria/${id}/`, payload),
  deleteCriteria: (id) => apiClient.delete(`/evaluations/criteria/${id}/`),
  seedDefaultCriteria: (cycleId) => apiClient.post('/evaluations/criteria/seed-defaults/', { cycle: cycleId }),
  list: (params) => apiClient.get('/evaluations/', { params }),
  submit: (payload) => apiClient.post('/evaluations/', payload),
  history: (id) => apiClient.get(`/evaluations/${id}/history/`),
};

export const notificationsApi = {
  list: (params) => apiClient.get('/notifications/', { params }),
  unreadCount: () => apiClient.get('/notifications/unread-count/'),
  markRead: (id) => apiClient.post(`/notifications/${id}/mark-read/`),
  markAllRead: () => apiClient.post('/notifications/mark-all-read/'),
};

export const reportsApi = {
  coordinatorDashboard: () => apiClient.get('/reports/coordinator-dashboard/'),
  mentorDashboard: () => apiClient.get('/reports/mentor-dashboard/'),
  studentDashboard: () => apiClient.get('/reports/student-dashboard/'),
  getReport: (type, params) => apiClient.get(`/reports/${type}/`, { params }),
  exportCsv: (type, params) =>
    apiClient.get(`/reports/${type}/`, {
      params: { ...params, export: 'csv' },
      responseType: 'blob',
    }),
};

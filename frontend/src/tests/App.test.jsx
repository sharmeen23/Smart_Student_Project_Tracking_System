import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

import { ToastProvider } from '../context/ToastContext';
import { AuthProvider } from '../context/AuthContext';
import { AppRoutes } from '../App';
import * as services from '../api/services';

vi.mock('../api/services', async () => {
  const actual = await vi.importActual('../api/services');
  return {
    ...actual,
    authApi: {
      ...actual.authApi,
      login: vi.fn(),
      me: vi.fn(),
      logout: vi.fn(),
      verifyInvitation: vi.fn(),
      acceptInvitation: vi.fn(),
    },
    reportsApi: {
      ...actual.reportsApi,
      studentDashboard: vi.fn(),
      coordinatorDashboard: vi.fn(),
      mentorDashboard: vi.fn(),
    },
    notificationsApi: {
      ...actual.notificationsApi,
      unreadCount: vi.fn().mockResolvedValue({ data: { unread_count: 0 } }),
      list: vi.fn().mockResolvedValue({ data: { results: [] } }),
    },
  };
});

function renderWithRoute(initialEntries = ['/login']) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe('CollegeTracker Frontend Routing & Auth Integration', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    services.notificationsApi.unreadCount.mockResolvedValue({ data: { unread_count: 0 } });
    services.notificationsApi.list.mockResolvedValue({ data: { results: [] } });
  });

  it('renders login page and signs in coordinator', async () => {
    const user = userEvent.setup();
    services.authApi.login.mockResolvedValue({
      data: {
        access: 'acc-123',
        refresh: 'ref-123',
        user: {
          id: 2,
          email: 'coord@college.edu',
          first_name: 'Prof',
          last_name: 'Kulkarni',
          full_name: 'Prof Kulkarni',
          role: 'COORDINATOR',
        },
      },
    });
    services.reportsApi.coordinatorDashboard.mockResolvedValue({
      data: {
        counts: {
          cycles_active: 1,
          cycles_total: 1,
          registrations_pending: 3,
          registrations_approved: 2,
          active_teams: 2,
          unassigned_teams: 1,
          pending_withdrawals: 0,
          submissions_total: 4,
        },
        projects_by_cycle: [],
        upcoming_milestones: [],
        recent_registrations: [],
      },
    });

    renderWithRoute(['/login']);
    await user.type(screen.getByPlaceholderText('name@college.edu'), 'coord@college.edu');
    await user.type(screen.getByPlaceholderText('Enter your password'), 'Password123!');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText('Coordinator Dashboard')).toBeInTheDocument();
    });
    expect(services.authApi.login).toHaveBeenCalledWith({
      email: 'coord@college.edu',
      password: 'Password123!',
    });
  });

  it('prevents student from accessing admin route and redirects to student dashboard', async () => {
    localStorage.setItem('access_token', 'tok');
    localStorage.setItem(
      'user',
      JSON.stringify({
        id: 5,
        email: 'stud@college.edu',
        first_name: 'Riya',
        last_name: 'Singh',
        full_name: 'Riya Singh',
        role: 'STUDENT',
      })
    );
    services.authApi.me.mockResolvedValue({
      data: {
        id: 5,
        email: 'stud@college.edu',
        first_name: 'Riya',
        last_name: 'Singh',
        full_name: 'Riya Singh',
        role: 'STUDENT',
      },
    });
    services.reportsApi.studentDashboard.mockResolvedValue({
      data: {
        counts: { active_cycles: 1, my_registrations: 1, submissions_count: 2, upcoming_deadlines: 1 },
        active_team: null,
        assigned_mentor: null,
        upcoming_milestones: [],
        marks: { team: null, individual: null },
      },
    });

    renderWithRoute(['/admin']);
    await waitFor(() => {
      expect(screen.getByText('Student Dashboard')).toBeInTheDocument();
    });
  });

  it('verifies invitation token and displays invitee details', async () => {
    services.authApi.verifyInvitation.mockResolvedValue({
      data: {
        valid: true,
        email: 'invitee@college.edu',
        first_name: 'Aarav',
        last_name: 'Verma',
        role: 'STUDENT',
        enrollment_number: 'ENR2026100',
        department: 'CSE',
      },
    });

    renderWithRoute(['/accept-invitation?token=sample-token-123']);
    await waitFor(() => {
      expect(screen.getByText('invitee@college.edu')).toBeInTheDocument();
      expect(screen.getByText(/ENR2026100/)).toBeInTheDocument();
    });
  });
});

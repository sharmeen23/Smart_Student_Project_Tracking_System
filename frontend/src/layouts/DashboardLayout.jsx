import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Award,
  Bell,
  BookOpen,
  CalendarClock,
  CheckCheck,
  ChevronRight,
  ClipboardCheck,
  FileBarChart2,
  FileCheck2,
  FolderKanban,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  MailPlus,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Settings,
  ShieldCheck,
  Upload,
  UserCheck,
  Users,
  X,
  XCircle,
} from 'lucide-react';
import { notificationsApi } from '../api/services';
import { useAuth } from '../context/AuthContext';
import { StatusBadge, formatDateTime } from '../components/ui';

const NAV_BY_ROLE = {
  ADMIN: [
    { label: 'Dashboard', to: '/admin', icon: LayoutDashboard, exact: true },
    { label: 'Users', to: '/admin/users', icon: Users },
    { label: 'Invitations', to: '/admin/invitations', icon: MailPlus },
    { label: 'Notifications', to: '/notifications', icon: Bell },
  ],
  COORDINATOR: [
    { label: 'Dashboard', to: '/coordinator', icon: LayoutDashboard, exact: true },
    { label: 'Project Cycles', to: '/coordinator/cycles', icon: CalendarClock },
    { label: 'Registrations', to: '/coordinator/registrations', icon: ClipboardCheck },
    { label: 'Teams & Projects', to: '/coordinator/teams', icon: FolderKanban },
    { label: 'Mentor Assignment', to: '/coordinator/mentors', icon: UserCheck },
    { label: 'Milestones', to: '/coordinator/milestones', icon: BookOpen },
    { label: 'Evaluation Criteria', to: '/coordinator/criteria', icon: Scale },
    { label: 'Withdrawals', to: '/coordinator/withdrawals', icon: XCircle },
    { label: 'Reports & Export', to: '/coordinator/reports', icon: FileBarChart2 },
    { label: 'Notifications', to: '/notifications', icon: Bell },
  ],
  MENTOR: [
    { label: 'Dashboard', to: '/mentor', icon: LayoutDashboard, exact: true },
    { label: 'Assigned Teams', to: '/mentor/teams', icon: Users },
    { label: 'Submissions', to: '/mentor/submissions', icon: FileCheck2 },
    { label: 'Evaluations', to: '/mentor/evaluations', icon: Award },
    { label: 'Notifications', to: '/notifications', icon: Bell },
  ],
  STUDENT: [
    { label: 'Dashboard', to: '/student', icon: LayoutDashboard, exact: true },
    { label: 'Project Cycles', to: '/student/cycles', icon: CalendarClock },
    { label: 'Team Registration', to: '/student/registrations', icon: ClipboardCheck },
    { label: 'My Project & Team', to: '/student/project', icon: FolderKanban },
    { label: 'Milestones', to: '/student/milestones', icon: BookOpen },
    { label: 'Submissions', to: '/student/submissions', icon: Upload },
    { label: 'Marks & Feedback', to: '/student/marks', icon: Award },
    { label: 'Notifications', to: '/notifications', icon: Bell },
  ],
};

function buildBreadcrumbs(pathname) {
  const parts = pathname.split('/').filter(Boolean);
  if (parts.length === 0) return [{ label: 'Home', to: '/' }];
  return parts.map((segment, idx) => ({
    label: segment.replaceAll('-', ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
    to: '/' + parts.slice(0, idx + 1).join('/'),
  }));
}

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [recentNotifs, setRecentNotifs] = useState([]);

  const navItems = NAV_BY_ROLE[user?.role] || [];
  const breadcrumbs = buildBreadcrumbs(location.pathname);

  const loadNotifications = async () => {
    try {
      const [countRes, listRes] = await Promise.all([
        notificationsApi.unreadCount(),
        notificationsApi.list({ page_size: 6 }),
      ]);
      setUnreadCount(countRes.data.unread_count || 0);
      setRecentNotifs(listRes.data.results || []);
    } catch {
      // ignore background poll failures
    }
  };

  useEffect(() => {
    loadNotifications();
    const timer = setInterval(loadNotifications, 30000);
    return () => clearInterval(timer);
  }, [location.pathname]);

  const handleMarkRead = async (notif) => {
    try {
      if (!notif.is_read) {
        await notificationsApi.markRead(notif.id);
        loadNotifications();
      }
      setNotifOpen(false);
      if (notif.link) navigate(notif.link);
    } catch {
      // ignore
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      loadNotifications();
    } catch {
      // ignore
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isNavActive = (item) =>
    item.exact ? location.pathname === item.to : location.pathname.startsWith(item.to);

  const SidebarContent = ({ isMobile = false }) => (
    <div className="flex h-full flex-col bg-white border-r border-slate-200/80">
      <div className="flex h-16 items-center justify-between border-b border-slate-100 px-4">
        <Link to="/" className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
            <GraduationCap className="h-5 w-5" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="truncate">
              <p className="text-sm font-bold text-slate-900 leading-tight">CollegeTracker</p>
              <p className="text-[11px] font-medium text-blue-600 leading-tight">Project & Mentor</p>
            </div>
          )}
        </Link>
        {isMobile ? (
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="hidden lg:inline-flex rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = isNavActive(item);
          return (
            <Link
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                active
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-blue-50/70 hover:text-blue-700'
              }`}
              title={collapsed && !isMobile ? item.label : undefined}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
              {(!collapsed || isMobile) && item.to === '/notifications' && unreadCount > 0 && (
                <span
                  className={`ml-auto rounded-full px-2 py-0.5 text-[11px] font-bold ${
                    active ? 'bg-white text-blue-600' : 'bg-blue-100 text-blue-700'
                  }`}
                >
                  {unreadCount}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-slate-100 p-3">
        <div className={`flex items-center gap-2.5 rounded-xl bg-slate-50 p-2.5 ${collapsed && !isMobile ? 'justify-center' : ''}`}>
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-blue-100 text-xs font-bold text-blue-700">
            {user?.first_name?.[0] || 'U'}
            {user?.last_name?.[0] || ''}
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold text-slate-900">{user?.full_name}</p>
              <p className="truncate text-[11px] text-slate-500">{user?.role}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? 'w-20' : 'w-64'}`}>
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-72 max-w-[85vw]">
            <SidebarContent isMobile />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <nav aria-label="Breadcrumb" className="hidden sm:flex items-center gap-1.5 text-xs text-slate-500">
              {breadcrumbs.map((crumb, idx) => (
                <div key={crumb.to} className="flex items-center gap-1.5">
                  {idx > 0 && <ChevronRight className="h-3.5 w-3.5 text-slate-300" />}
                  {idx === breadcrumbs.length - 1 ? (
                    <span className="font-semibold text-slate-800">{crumb.label}</span>
                  ) : (
                    <Link to={crumb.to} className="hover:text-blue-600">
                      {crumb.label}
                    </Link>
                  )}
                </div>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            {/* Notification Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileOpen(false);
                }}
                className="relative rounded-xl border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-blue-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount > 9 ? '9+' : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl border border-slate-200 bg-white shadow-xl z-40">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                    <span className="text-sm font-semibold text-slate-900">Notifications</span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={handleMarkAllRead}
                        className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                    {recentNotifs.length === 0 ? (
                      <p className="px-4 py-8 text-center text-xs text-slate-500">No notifications yet.</p>
                    ) : (
                      recentNotifs.map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={() => handleMarkRead(n)}
                          className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition ${
                            !n.is_read ? 'bg-blue-50/40' : ''
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-slate-900 truncate">{n.title}</span>
                            {!n.is_read && <span className="h-2 w-2 shrink-0 rounded-full bg-blue-600" />}
                          </div>
                          <p className="mt-0.5 text-xs text-slate-600 line-clamp-2">{n.message}</p>
                          <p className="mt-1 text-[10px] text-slate-400">{formatDateTime(n.created_at)}</p>
                        </button>
                      ))
                    )}
                  </div>
                  <div className="border-t border-slate-100 p-2 text-center">
                    <Link
                      to="/notifications"
                      onClick={() => setNotifOpen(false)}
                      className="block rounded-lg py-1.5 text-xs font-semibold text-blue-600 hover:bg-blue-50"
                    >
                      View all notifications
                    </Link>
                  </div>
                </div>
              )}
            </div>

            {/* Profile Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setProfileOpen((o) => !o);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-left hover:bg-slate-50"
              >
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-600 text-xs font-bold text-white">
                  {user?.first_name?.[0] || 'U'}
                </div>
                <div className="hidden md:block">
                  <p className="text-xs font-semibold text-slate-900 leading-tight">{user?.full_name}</p>
                  <p className="text-[10px] text-slate-500 leading-tight">{user?.role}</p>
                </div>
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-60 rounded-2xl border border-slate-200 bg-white p-2 shadow-xl z-40">
                  <div className="border-b border-slate-100 px-3 py-2.5">
                    <p className="text-sm font-semibold text-slate-900 truncate">{user?.full_name}</p>
                    <p className="text-xs text-slate-500 truncate">{user?.email}</p>
                    <div className="mt-1.5">
                      <StatusBadge status={user?.role} />
                    </div>
                  </div>
                  <Link
                    to="/profile"
                    onClick={() => setProfileOpen(false)}
                    className="mt-1 flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Settings className="h-4 w-4 text-slate-400" /> Profile & Password
                  </Link>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    <LogOut className="h-4 w-4" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

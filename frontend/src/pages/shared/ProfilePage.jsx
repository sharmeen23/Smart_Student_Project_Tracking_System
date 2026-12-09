import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { authApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { Card, PageHeader, StatusBadge } from '../../components/ui';

const profileSchema = z.object({
  first_name: z.string().min(1, 'First name is required'),
  last_name: z.string().min(1, 'Last name is required'),
  department: z.string().optional(),
  phone: z.string().optional(),
});

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Current password is required'),
  new_password: z.string().min(8, 'New password must be at least 8 characters'),
});

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const toast = useToast();

  const profileForm = useForm({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      department: user?.department || '',
      phone: user?.phone || '',
    },
  });

  const pwdForm = useForm({
    resolver: zodResolver(passwordSchema),
  });

  const onSaveProfile = async (values) => {
    try {
      const res = await authApi.updateProfile(values);
      setUser(res.data);
      localStorage.setItem('user', JSON.stringify(res.data));
      toast.success('Profile updated.');
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const onChangePassword = async (values) => {
    try {
      await authApi.changePassword(values);
      toast.success('Password updated successfully.');
      pwdForm.reset();
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader title="Profile & Security" subtitle="Manage your account details and password." />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Account Details" subtitle="Role and email are managed by system administrators.">
          <div className="mb-4 flex flex-wrap items-center gap-2 rounded-xl bg-slate-50 p-3 text-xs">
            <span className="font-semibold text-slate-700">{user?.email}</span>
            <StatusBadge status={user?.role} />
            {user?.enrollment_number && (
              <span className="rounded-md bg-white px-2 py-0.5 font-mono text-slate-600 border border-slate-200">
                {user.enrollment_number}
              </span>
            )}
          </div>

          <form onSubmit={profileForm.handleSubmit(onSaveProfile)} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">First Name</label>
                <input
                  {...profileForm.register('first_name')}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
                <input
                  {...profileForm.register('last_name')}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <input
                {...profileForm.register('department')}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
              <input
                {...profileForm.register('phone')}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={profileForm.formState.isSubmitting}
              className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {profileForm.formState.isSubmitting ? 'Saving...' : 'Save Changes'}
            </button>
          </form>
        </Card>

        <Card title="Change Password" subtitle="Choose a strong password of at least 8 characters.">
          <form onSubmit={pwdForm.handleSubmit(onChangePassword)} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Current Password</label>
              <input
                type="password"
                {...pwdForm.register('current_password')}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
              />
              {pwdForm.formState.errors.current_password && (
                <p className="mt-1 text-xs text-rose-600">{pwdForm.formState.errors.current_password.message}</p>
              )}
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">New Password</label>
              <input
                type="password"
                {...pwdForm.register('new_password')}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
              />
              {pwdForm.formState.errors.new_password && (
                <p className="mt-1 text-xs text-rose-600">{pwdForm.formState.errors.new_password.message}</p>
              )}
            </div>
            <button
              type="submit"
              disabled={pwdForm.formState.isSubmitting}
              className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
            >
              {pwdForm.formState.isSubmitting ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}

import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, GraduationCap } from 'lucide-react';
import { authApi } from '../../api/services';
import { getErrorMessage } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { StatusBadge } from '../../components/ui';

const acceptSchema = z
  .object({
    first_name: z.string().min(1, 'First name is required'),
    last_name: z.string().min(1, 'Last name is required'),
    phone: z.string().optional(),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    confirm_password: z.string().min(8, 'Please confirm your password'),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  });

export default function AcceptInvitationPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';
  const navigate = useNavigate();
  const toast = useToast();

  const [verifying, setVerifying] = useState(true);
  const [inviteInfo, setInviteInfo] = useState(null);
  const [tokenError, setTokenError] = useState('');
  const [done, setDone] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(acceptSchema),
  });

  useEffect(() => {
    const verify = async () => {
      if (!token) {
        setTokenError('No invitation token found in the link.');
        setVerifying(false);
        return;
      }
      try {
        const res = await authApi.verifyInvitation(token);
        setInviteInfo(res.data);
        reset({
          first_name: res.data.first_name || '',
          last_name: res.data.last_name || '',
          phone: '',
          password: '',
          confirm_password: '',
        });
      } catch (err) {
        setTokenError(getErrorMessage(err, 'This invitation link is invalid or expired.'));
      } finally {
        setVerifying(false);
      }
    };
    verify();
  }, [token, reset]);

  const onSubmit = async (values) => {
    try {
      await authApi.acceptInvitation({ token, ...values });
      toast.success('Account activated! Please sign in.');
      setDone(true);
      setTimeout(() => navigate('/login'), 1500);
    } catch (err) {
      toast.error(getErrorMessage(err, 'Failed to activate account.'));
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-slate-100 p-4">
      <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 sm:p-8 shadow-xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600 text-white">
            <GraduationCap className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Complete Your Registration</h1>
            <p className="text-xs text-slate-500">Single-use CollegeTracker account invitation</p>
          </div>
        </div>

        {verifying ? (
          <p className="py-8 text-center text-sm text-slate-500">Verifying invitation link...</p>
        ) : tokenError ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-5 text-center">
            <AlertCircle className="mx-auto h-8 w-8 text-rose-600 mb-2" />
            <p className="text-sm font-semibold text-rose-900">{tokenError}</p>
            <p className="mt-1 text-xs text-rose-700">
              Please contact your system Administrator to resend a fresh invitation link.
            </p>
            <Link
              to="/login"
              className="mt-4 inline-block rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Back to Login
            </Link>
          </div>
        ) : done ? (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-6 text-center">
            <CheckCircle2 className="mx-auto h-9 w-9 text-emerald-600 mb-2" />
            <p className="text-sm font-semibold text-emerald-900">Account Created Successfully</p>
            <p className="mt-1 text-xs text-emerald-700">Redirecting to sign in...</p>
          </div>
        ) : (
          <>
            <div className="mb-5 rounded-xl border border-blue-100 bg-blue-50/70 p-4 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-700">{inviteInfo.email}</span>
                <StatusBadge status={inviteInfo.role} />
              </div>
              {inviteInfo.enrollment_number && (
                <p className="text-slate-600">Enrollment: {inviteInfo.enrollment_number}</p>
              )}
              {inviteInfo.department && (
                <p className="text-slate-600">Department: {inviteInfo.department}</p>
              )}
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">First Name</label>
                  <input
                    {...register('first_name')}
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                  />
                  {errors.first_name && <p className="mt-1 text-xs text-rose-600">{errors.first_name.message}</p>}
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
                  <input
                    {...register('last_name')}
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                  />
                  {errors.last_name && <p className="mt-1 text-xs text-rose-600">{errors.last_name.message}</p>}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Phone (optional)</label>
                <input
                  {...register('phone')}
                  placeholder="+91 9876543210"
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Create Password</label>
                <input
                  type="password"
                  {...register('password')}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
                {errors.password && <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Confirm Password</label>
                <input
                  type="password"
                  {...register('confirm_password')}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
                />
                {errors.confirm_password && (
                  <p className="mt-1 text-xs text-rose-600">{errors.confirm_password.message}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-xl bg-blue-600 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {isSubmitting ? 'Activating Account...' : 'Set Password & Activate Account'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}

import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowLeft, CheckCircle2, Eye, EyeOff, Flame, KeyRound, Lock, Mail, Phone, RefreshCw, ShieldCheck, Sparkles, Trophy, User, UserPlus, } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';
import { GoogleLoginButton } from '../components/GoogleLoginButton';

const AuthShowcasePanel = ({ subtitle }) => (<div className="hidden lg:flex flex-col justify-between p-10 bg-gradient-to-br from-slate-900 via-blue-900 to-blue-700 text-white rounded-3xl relative overflow-hidden">
    <div className="absolute inset-0 opacity-20 bg-[radial-gradient(#38BDF8_1px,transparent_1px)] [background-size:20px_20px]"/>
    <div className="relative z-10 space-y-6">
      <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 text-sky-200 text-xs font-semibold">
        <Sparkles className="h-3.5 w-3.5 text-amber-300"/> 100% Free Learning Platform
      </div>
      <h2 className="text-3xl font-extrabold leading-tight">
        LMS – Learning Management System
      </h2>
      <p className="text-blue-100 text-sm leading-relaxed">{subtitle}</p>
    </div>

    <div className="relative z-10 space-y-3 pt-8">
      {[
        { icon: Flame, text: 'Build verified daily coding & learning streaks' },
        { icon: Trophy, text: 'Earn XP, badges, and climb global leaderboards' },
        { icon: ShieldCheck, text: 'Download verified PDF certificates for free' },
    ].map((item) => {
        const Icon = item.icon;
        return (<div key={item.text} className="flex items-center gap-3 p-3 rounded-2xl bg-white/10 backdrop-blur-sm text-xs font-medium">
            <Icon className="h-4 w-4 text-amber-300 shrink-0"/>
            <span>{item.text}</span>
          </div>);
    })}
    </div>
  </div>);

export const RegisterPage = () => {
    const { setAuthSession } = useAuth();
    const navigate = useNavigate();
    const [step, setStep] = useState('form');
    const [form, setForm] = useState({
        full_name: '',
        email: '',
        mobile_number: '',
        password: '',
        confirm_password: '',
    });
    const [showPwd, setShowPwd] = useState(false);
    const [showConfirmPwd, setShowConfirmPwd] = useState(false);
    const [otp, setOtp] = useState('');
    const [cooldown, setCooldown] = useState(0);
    const [studentCode, setStudentCode] = useState('');
    const [devOtpPreview, setDevOtpPreview] = useState('');
    const [error, setError] = useState(null);
    const [info, setInfo] = useState(null);
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        if (cooldown <= 0)
            return;
        const t = setInterval(() => setCooldown((c) => Math.max(0, c - 1)), 1000);
        return () => clearInterval(t);
    }, [cooldown]);

    const validateRegistration = () => {
        if (form.full_name.trim().length < 2)
            return 'Please enter your full name.';
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email.trim()))
            return 'Please enter a valid email address.';
        if (!/^\+?[0-9\s-]{10,16}$/.test(form.mobile_number.trim())) {
            return 'Please enter a valid 10–15 digit mobile number.';
        }
        if (form.password.length < 8)
            return 'Password must be at least 8 characters long.';
        if (form.password !== form.confirm_password)
            return 'Passwords do not match.';
        return null;
    };

    const handleRegister = async (e) => {
        e.preventDefault();
        setError(null);
        setInfo(null);
        const clientErr = validateRegistration();
        if (clientErr) {
            setError(clientErr);
            return;
        }

        setBusy(true);
        try {
            const res = await api.post('/auth/register/', form);
            setStudentCode(res.data.student_code);
            setDevOtpPreview(res.data.dev_otp_preview || '');
            setInfo(res.data.message);
            setCooldown(45);
            setStep('otp');
        }
        catch (err) {
            setError(err.response?.data?.error || 'Registration failed.');
        }
        finally {
            setBusy(false);
        }
    };

    const handleVerify = async (e) => {
        e.preventDefault();
        setError(null);
        if (!/^\d{6}$/.test(otp.trim())) {
            setError('Please enter the 6-digit numeric OTP sent to your email.');
            return;
        }

        setBusy(true);
        try {
            const res = await api.post('/auth/verify-otp/', {
                identifier: form.email,
                otp: otp.trim(),
            });
            setAuthSession(res.data.token, res.data.user, true);
            navigate('/dashboard');
        }
        catch (err) {
            setError(err.response?.data?.error || 'Invalid or expired OTP.');
        }
        finally {
            setBusy(false);
        }
    };

    const handleResendOtp = async () => {
        if (cooldown > 0)
            return;
        setError(null);
        try {
            const res = await api.post('/auth/resend-otp/', {
                identifier: form.email,
                purpose: 'REGISTER',
            });
            setDevOtpPreview(res.data.dev_otp_preview || '');
            setInfo(res.data.message);
            setCooldown(45);
        }
        catch (err) {
            setError(err.response?.data?.error || 'Could not resend OTP.');
        }
    };

    const passwordsMatch = form.confirm_password.length > 0 && form.password === form.confirm_password;

    return (<div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-4 sm:p-6">
      <div className="lms-card max-w-5xl w-full p-4 sm:p-6 grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 flex">
          <AuthShowcasePanel subtitle="Learn. Practice. Achieve. Create your free student account to access structured courses, coding challenges, randomized tests, and certificates."/>
        </div>

        <div className="lg:col-span-7 p-2 sm:p-6 flex flex-col justify-center space-y-5">
          <div className="flex items-center justify-between">
            <Link to="/">
              <BrandLogo />
            </Link>
            <Link to="/login" className="text-xs font-semibold text-blue-600 hover:underline">
              Already registered? Login
            </Link>
          </div>

          <div>
            <h1 className="text-2xl font-extrabold flex items-center gap-2">
              <UserPlus className="h-6 w-6 text-blue-600"/>
              {step === 'form' ? 'Create Student Account' : 'Email OTP Verification'}
            </h1>
            <p className="text-xs text-slate-500 mt-1">
              {step === 'form'
            ? 'Fill in your details below to receive a 6-digit email verification code.'
            : `Student ID ${studentCode} reserved for ${form.email}. Enter the 6-digit OTP below.`}
            </p>
          </div>

          {error && (<div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs sm:text-sm flex items-start gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5"/>
              <span>{error}</span>
            </div>)}

          {info && (<div className="p-3 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-sky-300 text-xs sm:text-sm flex items-start gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5"/>
              <span>{info}</span>
            </div>)}

          {step === 'form' ? (<>
              <form onSubmit={handleRegister} noValidate className="space-y-3.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    Full Name
                  </label>
                  <div className="relative">
                    <User className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                    <input required placeholder="e.g. Arjun Sharma" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-3.5">
                  <div>
                    <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Email Address
                    </label>
                    <div className="relative">
                      <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                      <input required type="email" placeholder="you@example.com" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Mobile Number
                    </label>
                    <div className="relative">
                      <Phone className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                      <input required type="tel" placeholder="9876543210" value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                    </div>
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-3.5">
                  <div>
                    <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Password
                    </label>
                    <div className="relative">
                      <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                      <input required type={showPwd ? 'text' : 'password'} minLength={8} placeholder="Min 8 characters" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                      <button type="button" aria-label={showPwd ? 'Hide password' : 'Show password'} onClick={() => setShowPwd(!showPwd)} className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
                        {showPwd ? <EyeOff className="h-4 w-4"/> : <Eye className="h-4 w-4"/>}
                      </button>
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                      Confirm Password
                    </label>
                    <div className="relative">
                      <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                      <input required type={showConfirmPwd ? 'text' : 'password'} minLength={8} placeholder="Re-enter password" value={form.confirm_password} onChange={(e) => setForm({ ...form, confirm_password: e.target.value })} className={`w-full pl-10 pr-10 py-2.5 rounded-xl border bg-transparent text-sm focus:ring-2 focus:outline-none ${form.confirm_password && !passwordsMatch
                ? 'border-red-400 focus:ring-red-400'
                : 'border-slate-200 dark:border-slate-700 focus:ring-blue-500'}`}/>
                      <button type="button" aria-label={showConfirmPwd ? 'Hide confirm password' : 'Show confirm password'} onClick={() => setShowConfirmPwd(!showConfirmPwd)} className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
                        {showConfirmPwd ? <EyeOff className="h-4 w-4"/> : <Eye className="h-4 w-4"/>}
                      </button>
                    </div>
                  </div>
                </div>

                <button disabled={busy} className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm transition disabled:opacity-60 shadow-sm">
                  {busy ? 'Creating Account...' : 'Register'}
                </button>
              </form>

              <div className="relative flex py-1 items-center">
                <div className="flex-grow border-t border-slate-200 dark:border-slate-800"/>
                <span className="shrink mx-3 text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                  or continue with
                </span>
                <div className="flex-grow border-t border-slate-200 dark:border-slate-800"/>
              </div>

              <GoogleLoginButton rememberMe={true} onSuccess={(token, user) => {
                setAuthSession(token, user, true);
                navigate(user.role === 'ADMIN' ? '/admin' : '/dashboard');
            }} onError={(msg) => setError(msg)}/>
            </>) : (<form onSubmit={handleVerify} className="space-y-4">
              {devOtpPreview && (<div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 text-amber-800 dark:text-amber-300 text-xs">
                  SMTP not configured (Dev Preview OTP): <strong className="text-sm">{devOtpPreview}</strong>
                </div>)}
              <input required maxLength={6} inputMode="numeric" placeholder="Enter 6-digit Email OTP" value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))} className="w-full px-4 py-3.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-center tracking-[0.4em] font-bold text-xl"/>
              <button disabled={busy} className="w-full py-3 rounded-xl bg-green-600 hover:bg-green-700 text-white font-semibold text-sm transition disabled:opacity-60">
                {busy ? 'Verifying OTP...' : 'Verify Email & Activate Account'}
              </button>
              <div className="flex items-center justify-between text-xs pt-1">
                <button type="button" onClick={() => setStep('form')} className="text-slate-500 hover:text-slate-700 flex items-center gap-1">
                  <ArrowLeft className="h-3.5 w-3.5"/> Back to details
                </button>
                <button type="button" disabled={cooldown > 0} onClick={handleResendOtp} className="text-blue-600 font-semibold flex items-center gap-1 disabled:opacity-50">
                  <RefreshCw className="h-3.5 w-3.5"/>
                  {cooldown > 0 ? `Resend in ${cooldown}s` : 'Resend OTP'}
                </button>
              </div>
            </form>)}
        </div>
      </div>
    </div>);
};

export const LoginPage = () => {
    const { setAuthSession } = useAuth();
    const navigate = useNavigate();
    const [identifier, setIdentifier] = useState(() => localStorage.getItem('lms_remember_ident') || '');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [rememberMe, setRememberMe] = useState(() => Boolean(localStorage.getItem('lms_remember_ident')));
    const [otpRequiredEmail, setOtpRequiredEmail] = useState(null);
    const [otpCode, setOtpCode] = useState('');
    const [devOtpPreview, setDevOtpPreview] = useState('');
    const [error, setError] = useState(null);
    const [busy, setBusy] = useState(false);

    const submit = async (e) => {
        e.preventDefault();
        setError(null);
        if (!identifier.trim()) {
            setError('Please enter your email address or username.');
            return;
        }
        if (!password) {
            setError('Please enter your password.');
            return;
        }

        setBusy(true);
        try {
            const res = await api.post('/auth/login/', {
                identifier: identifier.trim(),
                password,
                remember_me: rememberMe,
            });
            if (rememberMe) {
                localStorage.setItem('lms_remember_ident', identifier.trim());
            }
            else {
                localStorage.removeItem('lms_remember_ident');
            }
            setAuthSession(res.data.token, res.data.user, rememberMe);
            navigate(res.data.user.role === 'ADMIN' ? '/admin' : '/dashboard');
        }
        catch (err) {
            const data = err.response?.data;
            if (data?.requires_otp && data?.email) {
                setOtpRequiredEmail(data.email);
                setDevOtpPreview(data.dev_otp_preview || '');
            }
            setError(data?.error || 'Login failed. Please check your credentials.');
        }
        finally {
            setBusy(false);
        }
    };

    const verifyPendingOtp = async (e) => {
        e.preventDefault();
        if (!otpRequiredEmail)
            return;
        setError(null);
        setBusy(true);
        try {
            const res = await api.post('/auth/verify-otp/', {
                identifier: otpRequiredEmail,
                otp: otpCode.trim(),
            });
            setAuthSession(res.data.token, res.data.user, rememberMe);
            navigate('/dashboard');
        }
        catch (err) {
            setError(err.response?.data?.error || 'Invalid OTP code.');
        }
        finally {
            setBusy(false);
        }
    };

    return (<div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-4 sm:p-6">
      <div className="lms-card max-w-5xl w-full p-4 sm:p-6 grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 flex">
          <AuthShowcasePanel subtitle="Welcome back! Sign in to continue your courses, maintain your daily streak, and challenge peers on the global leaderboard."/>
        </div>

        <div className="lg:col-span-7 p-2 sm:p-6 flex flex-col justify-center space-y-5">
          <div className="flex items-center justify-between">
            <Link to="/">
              <BrandLogo />
            </Link>
            <Link to="/register" className="text-xs font-semibold text-blue-600 hover:underline">
              New here? Register
            </Link>
          </div>

          <div>
            <h1 className="text-2xl font-extrabold flex items-center gap-2">
              <Lock className="h-6 w-6 text-blue-600"/>
              {otpRequiredEmail ? 'Complete Email Verification' : 'Login to LMS'}
            </h1>
            <p className="text-xs text-slate-500 mt-1">
              {otpRequiredEmail
            ? `Enter the 6-digit OTP sent to ${otpRequiredEmail}.`
            : 'Sign in with your Email Address or LMS Username / Student ID.'}
            </p>
          </div>

          {error && (<div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs sm:text-sm flex items-start gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5"/>
              <span>{error}</span>
            </div>)}

          {otpRequiredEmail ? (<form onSubmit={verifyPendingOtp} className="space-y-4">
              {devOtpPreview && (<div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 text-amber-800 dark:text-amber-300 text-xs">
                  Dev OTP Preview: <strong>{devOtpPreview}</strong>
                </div>)}
              <input required maxLength={6} placeholder="Enter 6-digit OTP" value={otpCode} onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ''))} className="w-full px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-center tracking-[0.4em] font-bold text-lg"/>
              <button disabled={busy} className="w-full py-3 rounded-xl bg-green-600 hover:bg-green-700 text-white font-semibold text-sm">
                {busy ? 'Verifying...' : 'Verify & Login'}
              </button>
              <button type="button" onClick={() => setOtpRequiredEmail(null)} className="text-xs text-slate-500 hover:underline">
                ← Back to Login
              </button>
            </form>) : (<>
              <form onSubmit={submit} noValidate className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    Email Address / Username
                  </label>
                  <div className="relative">
                    <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                    <input required placeholder="Email, LMS-2026-10001, or mobile" value={identifier} onChange={(e) => setIdentifier(e.target.value)} className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                    Password
                  </label>
                  <div className="relative">
                    <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
                    <input required type={showPassword ? 'text' : 'password'} placeholder="Enter your password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"/>
                    <button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
                      {showPassword ? <EyeOff className="h-4 w-4"/> : <Eye className="h-4 w-4"/>}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <label className="flex items-center gap-2 cursor-pointer select-none text-slate-600 dark:text-slate-300 font-medium">
                    <input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"/>
                    <span>Remember Me</span>
                  </label>
                  <Link to="/forgot-password" className="text-blue-600 font-semibold hover:underline">
                    Forgot Password?
                  </Link>
                </div>

                <button disabled={busy} className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm transition disabled:opacity-60 shadow-sm">
                  {busy ? 'Signing in...' : 'Login'}
                </button>
              </form>

              <div className="relative flex py-1 items-center">
                <div className="flex-grow border-t border-slate-200 dark:border-slate-800"/>
                <span className="shrink mx-3 text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                  or continue with
                </span>
                <div className="flex-grow border-t border-slate-200 dark:border-slate-800"/>
              </div>

              <GoogleLoginButton rememberMe={rememberMe} onSuccess={(token, user) => {
                setAuthSession(token, user, rememberMe);
                navigate(user.role === 'ADMIN' ? '/admin' : '/dashboard');
            }} onError={(msg) => setError(msg)}/>

              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700 text-xs flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-slate-700 dark:text-slate-200 flex items-center gap-1">
                  <ShieldCheck className="h-3.5 w-3.5 text-blue-600"/> Quick Demo Fill:
                </span>
                <div className="flex gap-2">
                  <button type="button" onClick={() => {
                setIdentifier('arjun@lms.edu');
                setPassword('Student@123');
            }} className="px-2.5 py-1 rounded-lg bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-sky-300 font-medium">
                    Student
                  </button>
                  <button type="button" onClick={() => {
                setIdentifier('admin@lms.edu');
                setPassword('Admin@123');
            }} className="px-2.5 py-1 rounded-lg bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300 font-medium">
                    Admin
                  </button>
                </div>
              </div>
            </>)}
        </div>
      </div>
    </div>);
};

export const ForgotPasswordPage = () => {
    const navigate = useNavigate();
    const [step, setStep] = useState('request');
    const [identifier, setIdentifier] = useState('');
    const [otp, setOtp] = useState('');
    const [newPassword, setNewPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [showNew, setShowNew] = useState(false);
    const [showConfirm, setShowConfirm] = useState(false);
    const [cooldown, setCooldown] = useState(0);
    const [preview, setPreview] = useState('');
    const [msg, setMsg] = useState(null);
    const [err, setErr] = useState(null);
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        if (cooldown <= 0)
            return;
        const t = setInterval(() => setCooldown((c) => Math.max(0, c - 1)), 1000);
        return () => clearInterval(t);
    }, [cooldown]);

    const requestOtp = async (e) => {
        e.preventDefault();
        setErr(null);
        setMsg(null);
        if (!identifier.trim()) {
            setErr('Please enter your email address, username, or mobile number.');
            return;
        }
        setBusy(true);
        try {
            const res = await api.post('/auth/forgot-password/', { identifier: identifier.trim() });
            setPreview(res.data.dev_otp_preview || '');
            setMsg(res.data.message);
            setCooldown(45);
            setStep('reset');
        }
        catch (ex) {
            setErr(ex.response?.data?.error || 'Could not find account.');
        }
        finally {
            setBusy(false);
        }
    };

    const resetPwd = async (e) => {
        e.preventDefault();
        setErr(null);
        if (!/^\d{6}$/.test(otp.trim())) {
            setErr('Please enter the 6-digit OTP.');
            return;
        }
        if (newPassword.length < 8) {
            setErr('New password must be at least 8 characters long.');
            return;
        }
        if (newPassword !== confirmPassword) {
            setErr('Passwords do not match.');
            return;
        }

        setBusy(true);
        try {
            const res = await api.post('/auth/reset-password/', {
                identifier: identifier.trim(),
                otp: otp.trim(),
                new_password: newPassword,
                confirm_password: confirmPassword,
            });
            setMsg(res.data.message);
            setTimeout(() => navigate('/login'), 1200);
        }
        catch (ex) {
            setErr(ex.response?.data?.error || 'Password reset failed.');
        }
        finally {
            setBusy(false);
        }
    };

    return (<div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center p-4">
      <div className="lms-card max-w-md w-full p-8 space-y-5">
        <div className="flex items-center justify-between">
          <Link to="/">
            <BrandLogo />
          </Link>
          <Link to="/login" className="text-xs font-semibold text-blue-600 hover:underline">
            Back to Login
          </Link>
        </div>

        <div>
          <h1 className="text-xl font-extrabold flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-blue-600"/> Password Reset
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {step === 'request'
            ? 'Receive a 6-digit Email OTP to securely reset your password.'
            : 'Enter the 6-digit OTP and choose a new password.'}
          </p>
        </div>

        {err && (<div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/40 border border-red-200 text-red-700 dark:text-red-300 text-xs flex items-start gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5"/>
            <span>{err}</span>
          </div>)}
        {msg && (<div className="p-3 rounded-xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 text-blue-700 dark:text-sky-300 text-xs flex items-start gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5"/>
            <span>{msg}</span>
          </div>)}
        {preview && (<div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 text-amber-800 dark:text-amber-300 text-xs">
            Dev OTP Preview: <strong>{preview}</strong>
          </div>)}

        {step === 'request' ? (<form onSubmit={requestOtp} noValidate className="space-y-4">
            <div className="relative">
              <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
              <input required placeholder="Email Address, Username, or Mobile" value={identifier} onChange={(e) => setIdentifier(e.target.value)} className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
            </div>
            <button disabled={busy} className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold flex items-center justify-center gap-2 disabled:opacity-60">
              <Mail className="h-4 w-4"/> {busy ? 'Sending OTP...' : 'Send Email OTP'}
            </button>
          </form>) : (<form onSubmit={resetPwd} noValidate className="space-y-3.5">
            <input required maxLength={6} placeholder="6-digit Email OTP" value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))} className="w-full px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-center tracking-[0.35em] font-bold text-base"/>
            <div className="relative">
              <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
              <input required type={showNew ? 'text' : 'password'} minLength={8} placeholder="New Password (min 8 chars)" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
              <button type="button" onClick={() => setShowNew(!showNew)} className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
                {showNew ? <EyeOff className="h-4 w-4"/> : <Eye className="h-4 w-4"/>}
              </button>
            </div>
            <div className="relative">
              <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-3"/>
              <input required type={showConfirm ? 'text' : 'password'} minLength={8} placeholder="Confirm New Password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent text-sm"/>
              <button type="button" onClick={() => setShowConfirm(!showConfirm)} className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
                {showConfirm ? <EyeOff className="h-4 w-4"/> : <Eye className="h-4 w-4"/>}
              </button>
            </div>
            <button disabled={busy} className="w-full py-3 rounded-xl bg-green-600 hover:bg-green-700 text-white text-sm font-semibold disabled:opacity-60">
              {busy ? 'Updating Password...' : 'Verify OTP & Reset Password'}
            </button>
            <div className="flex justify-end">
              <button type="button" disabled={cooldown > 0} onClick={requestOtp} className="text-xs text-blue-600 font-semibold disabled:opacity-50">
                {cooldown > 0 ? `Resend in ${cooldown}s` : 'Resend OTP'}
              </button>
            </div>
          </form>)}
      </div>
    </div>);
};


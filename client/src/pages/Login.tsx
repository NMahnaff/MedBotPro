import { useState, useEffect } from 'react';
import { Eye, EyeOff, Mail, Lock, User, AlertCircle, CheckCircle, Loader2, Shield } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { firebaseSignIn, firebaseSignUp, firebaseGoogleSignIn } from '../firebase';

type Mode = 'login' | 'signup' | 'forgot' | 'otp' | 'login_otp' | 'signup_otp';

const Login = () => {
    const { login } = useAuth();
    const [mode, setMode] = useState<Mode>('login');
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [otp, setOtp] = useState('');
    const [newPassword, setNewPassword] = useState('');
    const [pendingUser, setPendingUser] = useState<any>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');

    useEffect(() => { setError(''); setSuccess(''); }, [mode]);

    const showErr = (m: string) => { setError(m); setSuccess(''); };
    const showOk = (m: string) => { setSuccess(m); setError(''); };

    // ─── REGULAR LOGIN with Firebase + OTP 2FA ───────────────────────────────
    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!email || !password) return showErr('Please fill in all fields.');
        setLoading(true); setError('');
        try {
            // Step 1: Firebase authentication
            try {
                await firebaseSignIn(email, password);
            } catch (fbErr: any) {
                console.log('[Login] Firebase failed, using backend auth:', fbErr.code);
            }

            // Step 2: Backend auth (checks credentials and sends OTP)
            const res = await api.post('/auth/login', { email, password });
            if (res.data.status === 'pending_otp') {
                setPendingUser({ user: res.data.user_temp });
                showOk(`Verification code sent to ${email}. Check your inbox.`);
                setMode('login_otp');
            } else {
                showErr(res.data.message || 'Login failed.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'Login failed. Please check your credentials.');
        } finally {
            setLoading(false);
        }
    };

    // ─── VERIFY LOGIN OTP (2FA) ───────────────────────────────────────────────
    const handleVerifyLoginOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!otp) return showErr('Please enter the OTP code.');
        setLoading(true); setError('');
        try {
            const res = await api.post('/auth/verify-login-otp', { email, otp });
            if (res.data.status === 'success') {
                login(res.data.user || pendingUser?.user, res.data.token || pendingUser?.token);
            } else {
                showErr(res.data.message || 'Invalid OTP.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'Invalid or expired OTP.');
        } finally {
            setLoading(false);
        }
    };

    // ─── GOOGLE LOGIN ────────────────────────────────────────────────────────
    const handleGoogleLogin = async () => {
        setLoading(true); setError('');
        try {
            const fbCred = await firebaseGoogleSignIn();
            const { uid, email: gEmail, displayName } = fbCred.user;
            // Google identity is already verified — skip 2FA OTP
            const res = await api.post('/auth/firebase-login', {
                uid, email: gEmail, name: displayName || gEmail?.split('@')[0], photo_url: fbCred.user.photoURL || ''
            });
            if (res.data.status === 'success') {
                login(res.data.user, res.data.token);
            } else {
                showErr(res.data.message || 'Google login failed.');
            }
        } catch (err: any) {
            console.log('Google login error:', err.code, err.message);
            if (err.code === 'auth/unauthorized-domain') {
                showErr(
                    'Google Sign-In is not enabled for localhost yet. ' +
                    'Go to Firebase Console → Authentication → Settings → Authorized Domains → Add "localhost". ' +
                    'Until then, please use email/password login.'
                );
            } else if (err.code === 'auth/operation-not-allowed') {
                showErr(
                    'Google Sign-In is not yet enabled. To fix: go to Firebase Console → ' +
                    'Authentication → Sign-in methods → Enable "Google". ' +
                    'Until then, please use email and password to sign in.'
                );
            } else if (err.code === 'auth/popup-blocked') {
                showErr('Popup was blocked by your browser. Please allow popups for this site and try again.');
            } else if (err.code === 'auth/popup-closed-by-user') {
                showErr('Sign-in was cancelled. Please try again.');
            } else if (err.code === 'auth/cancelled-popup-request') {
                // User opened multiple popups — ignore silently
            } else {
                showErr('Google sign-in failed: ' + (err.message || 'Unknown error. Try email/password login.'));
            }
        } finally {
            setLoading(false);
        }
    };

    // ─── SIGNUP ──────────────────────────────────────────────────────────────
    const handleSignup = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!name || !email || !password || !confirmPassword) return showErr('Please fill all fields.');
        if (password !== confirmPassword) return showErr('Passwords do not match.');
        if (password.length < 6) return showErr('Password must be at least 6 characters.');
        setLoading(true); setError('');
        try {
            const res = await api.post('/auth/send-register-otp', { name, email });
            if (res.data.status === 'success') {
                showOk(`Verification code sent to ${email}. Check your inbox.`);
                setMode('signup_otp');
            } else {
                showErr(res.data.message || 'Failed to send OTP.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'Failed to start registration.');
        } finally {
            setLoading(false);
        }
    };

    // ─── VERIFY SIGNUP OTP ──────────────────────────────────────────────────
    const handleVerifySignupOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!otp) return showErr('Please enter the OTP code.');
        setLoading(true); setError('');
        try {
            try {
                await firebaseSignUp(email, password, name);
            } catch (fbErr: any) {
                if (fbErr.code === 'auth/email-already-in-use') {
                    return showErr('This email is already registered. Please sign in.');
                }
                console.log('[Signup] Firebase signup failed, continuing with backend only:', fbErr.code);
            }
            
            const res = await api.post('/auth/register', { name, email, password, otp });
            if (res.data.status === 'success') {
                login(res.data.user, res.data.token);
            } else {
                showErr(res.data.message || 'Registration failed.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'Registration failed. Invalid OTP.');
        } finally {
            setLoading(false);
        }
    };

    // ─── FORGOT PASSWORD ────────────────────────────────────────────────────
    const handleForgotPassword = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!email) return showErr('Please enter your email address.');
        setLoading(true); setError('');
        try {
            const res = await api.post('/auth/forgot-password', { email });
            if (res.data.status === 'success') {
                showOk(`Reset code sent to ${email}.`);
                setMode('otp');
            } else {
                showErr(res.data.message || 'Failed to send reset code.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'No account found with this email.');
        } finally {
            setLoading(false);
        }
    };

    // ─── VERIFY RESET OTP ───────────────────────────────────────────────────
    const handleVerifyOtp = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!otp || !newPassword) return showErr('OTP and new password are required.');
        if (newPassword.length < 6) return showErr('Password must be at least 6 characters.');
        setLoading(true); setError('');
        try {
            const res = await api.post('/auth/verify-otp', { email, otp, new_password: newPassword });
            if (res.data.status === 'success') {
                showOk('Password reset! Redirecting to login...');
                setOtp(''); setNewPassword('');
                setTimeout(() => setMode('login'), 2000);
            } else {
                showErr(res.data.message || 'Invalid OTP.');
            }
        } catch (err: any) {
            showErr(err?.response?.data?.message || 'Invalid or expired OTP.');
        } finally {
            setLoading(false);
        }
    };

    const inp = "w-full pl-10 pr-4 py-3 bg-white border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all placeholder-slate-400 text-slate-700";

    const titles: Record<Mode, string> = {
        login: 'Welcome Back', signup: 'Create Account',
        forgot: 'Reset Password', otp: 'Enter OTP', login_otp: '2-Step Verification', signup_otp: 'Verify Email'
    };
    const subtitles: Record<Mode, string> = {
        login: 'Sign in to your MedBotPro account',
        signup: 'Start your AI health journey today',
        forgot: 'Enter your email to get a reset code',
        otp: `Code sent to ${email}`,
        login_otp: `Verify your identity — code sent to ${email}`,
        signup_otp: `Verify your email — code sent to ${email}`
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50 flex items-center justify-center p-4">
            <div className="w-full max-w-sm">
                <div className="bg-white rounded-3xl shadow-xl shadow-slate-200/60 overflow-hidden">
                    <div className="h-1.5 bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-500" />
                    <div className="p-7">
                        {/* Logo */}
                        <div className="flex flex-col items-center mb-5">
                            <div className="w-14 h-14 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-2xl flex items-center justify-center shadow-lg shadow-blue-500/30 mb-3">
                                <span className="text-white text-3xl">💊</span>
                            </div>
                            <h1 className="text-2xl font-bold text-slate-800">{titles[mode]}</h1>
                            <p className="text-sm text-slate-500 mt-1 text-center">{subtitles[mode]}</p>
                        </div>

                        {/* Alerts */}
                        {error && (
                            <div className="flex items-center gap-2 px-3 py-2.5 bg-red-50 border border-red-200 rounded-xl text-red-700 text-xs mb-4">
                                <AlertCircle className="w-4 h-4 shrink-0" />{error}
                            </div>
                        )}
                        {success && (
                            <div className="flex items-center gap-2 px-3 py-2.5 bg-green-50 border border-green-200 rounded-xl text-green-700 text-xs mb-4">
                                <CheckCircle className="w-4 h-4 shrink-0" />{success}
                            </div>
                        )}

                        {/* LOGIN */}
                        {mode === 'login' && (
                            <form onSubmit={handleLogin} className="space-y-3">
                                <button type="button" onClick={handleGoogleLogin} disabled={loading}
                                    className="w-full flex items-center justify-center gap-2.5 py-3 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors disabled:opacity-50">
                                    <svg className="w-4 h-4" viewBox="0 0 24 24">
                                        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                                        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                                        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                                        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                                    </svg>
                                    Continue with Google
                                </button>
                                <div className="flex items-center gap-3"><div className="h-px flex-1 bg-slate-200"/><span className="text-xs text-slate-400">or</span><div className="h-px flex-1 bg-slate-200"/></div>
                                <div className="relative"><Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="login-email" type="email" value={email} onChange={e=>setEmail(e.target.value)} className={inp} placeholder="Email address" autoComplete="email"/>
                                </div>
                                <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="login-password" type={showPassword?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} className={`${inp} pr-10`} placeholder="Password" autoComplete="current-password"/>
                                    <button type="button" onClick={()=>setShowPassword(!showPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                                        {showPassword?<EyeOff className="w-4 h-4"/>:<Eye className="w-4 h-4"/>}
                                    </button>
                                </div>
                                <div className="text-right">
                                    <button type="button" onClick={()=>setMode('forgot')} className="text-xs text-blue-600 hover:text-blue-800 font-medium">Forgot password?</button>
                                </div>
                                <button id="login-submit" type="submit" disabled={loading}
                                    className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-lg shadow-blue-500/25 disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Signing In...</>:'Sign In →'}
                                </button>
                                <p className="text-center text-xs text-slate-500">No account? <button type="button" onClick={()=>setMode('signup')} className="text-blue-600 font-semibold hover:underline">Sign up free</button></p>
                                <div className="pt-1 border-t border-slate-100">
                                    <a href="/admin-login" className="flex items-center justify-center gap-1.5 text-xs text-slate-400 hover:text-purple-600 transition-colors">
                                        <Shield className="w-3 h-3"/>Admin Login
                                    </a>
                                </div>
                            </form>
                        )}

                        {/* SIGNUP */}
                        {mode === 'signup' && (
                            <form onSubmit={handleSignup} className="space-y-3">
                                <div className="relative"><User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="signup-name" type="text" value={name} onChange={e=>setName(e.target.value)} className={inp} placeholder="Full Name" autoComplete="name"/>
                                </div>
                                <div className="relative"><Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="signup-email" type="email" value={email} onChange={e=>setEmail(e.target.value)} className={inp} placeholder="Email address" autoComplete="email"/>
                                </div>
                                <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="signup-password" type={showPassword?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} className={`${inp} pr-10`} placeholder="Password (min 6 chars)" autoComplete="new-password"/>
                                    <button type="button" onClick={()=>setShowPassword(!showPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                                        {showPassword?<EyeOff className="w-4 h-4"/>:<Eye className="w-4 h-4"/>}
                                    </button>
                                </div>
                                <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="signup-confirm" type="password" value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)} className={inp} placeholder="Confirm password" autoComplete="new-password"/>
                                </div>
                                <button id="signup-submit" type="submit" disabled={loading}
                                    className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold rounded-xl hover:from-blue-700 hover:to-indigo-700 transition-all shadow-lg shadow-blue-500/25 disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Creating Account...</>:'Create Account →'}
                                </button>
                                <p className="text-center text-xs text-slate-500">Already registered? <button type="button" onClick={()=>setMode('login')} className="text-blue-600 font-semibold hover:underline">Sign in</button></p>
                            </form>
                        )}

                        {/* FORGOT */}
                        {mode === 'forgot' && (
                            <form onSubmit={handleForgotPassword} className="space-y-3">
                                <div className="relative"><Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="forgot-email" type="email" value={email} onChange={e=>setEmail(e.target.value)} className={inp} placeholder="Your account email" autoComplete="email"/>
                                </div>
                                <button id="forgot-submit" type="submit" disabled={loading}
                                    className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold rounded-xl disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Sending Code...</>:'Send Reset Code →'}
                                </button>
                                <button type="button" onClick={()=>setMode('login')} className="w-full text-center text-xs text-slate-500 hover:text-slate-700">← Back to Sign In</button>
                            </form>
                        )}

                        {/* OTP (password reset) */}
                        {mode === 'otp' && (
                            <form onSubmit={handleVerifyOtp} className="space-y-3">
                                <div>
                                    <label className="text-xs font-semibold text-slate-600 block mb-1">6-Digit OTP</label>
                                    <input id="otp-input" type="text" value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,'').slice(0,6))}
                                        className="w-full py-3 bg-white border border-slate-200 rounded-xl text-center text-2xl font-mono tracking-[0.5em] focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                                        placeholder="000000" maxLength={6}/>
                                </div>
                                <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400"/>
                                    <input id="new-password" type="password" value={newPassword} onChange={e=>setNewPassword(e.target.value)} className={inp} placeholder="New password (min 6 chars)"/>
                                </div>
                                <button id="otp-submit" type="submit" disabled={loading||otp.length<6}
                                    className="w-full py-3 bg-gradient-to-r from-green-600 to-emerald-600 text-white font-bold rounded-xl disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Verifying...</>:'Verify & Reset Password →'}
                                </button>
                                <button type="button" onClick={()=>{setMode('forgot');setOtp('');}} className="w-full text-center text-xs text-slate-500 hover:text-slate-700">← Resend Code</button>
                            </form>
                        )}

                        {/* LOGIN OTP (2FA) */}
                        {mode === 'login_otp' && (
                            <form onSubmit={handleVerifyLoginOtp} className="space-y-3">
                                <div className="bg-blue-50 border border-blue-200 rounded-xl px-3 py-2.5 text-xs text-blue-700">
                                    A 6-digit verification code was sent to <strong>{email}</strong>. Enter it below to complete login.
                                </div>
                                <div>
                                    <label className="text-xs font-semibold text-slate-600 block mb-1">6-Digit Verification Code</label>
                                    <input id="login-otp-input" type="text" value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,'').slice(0,6))}
                                        className="w-full py-3 bg-white border border-slate-200 rounded-xl text-center text-2xl font-mono tracking-[0.5em] focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                                        placeholder="000000" maxLength={6} autoFocus/>
                                </div>
                                <button id="login-otp-submit" type="submit" disabled={loading||otp.length<6}
                                    className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold rounded-xl disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Verifying...</>:'Verify & Login →'}
                                </button>
                                <button type="button" onClick={()=>{setMode('login');setOtp('');}} className="w-full text-center text-xs text-slate-500 hover:text-slate-700">← Use different account</button>
                            </form>
                        )}

                        {/* SIGNUP OTP */}
                        {mode === 'signup_otp' && (
                            <form onSubmit={handleVerifySignupOtp} className="space-y-3">
                                <div className="bg-blue-50 border border-blue-200 rounded-xl px-3 py-2.5 text-xs text-blue-700">
                                    A 6-digit verification code was sent to <strong>{email}</strong>. Enter it below to verify your email.
                                </div>
                                <div>
                                    <label className="text-xs font-semibold text-slate-600 block mb-1">6-Digit Verification Code</label>
                                    <input id="signup-otp-input" type="text" value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,'').slice(0,6))}
                                        className="w-full py-3 bg-white border border-slate-200 rounded-xl text-center text-2xl font-mono tracking-[0.5em] focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                                        placeholder="000000" maxLength={6} autoFocus/>
                                </div>
                                <button id="signup-otp-submit" type="submit" disabled={loading||otp.length<6}
                                    className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold rounded-xl disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                                    {loading?<><Loader2 className="w-4 h-4 animate-spin"/>Creating Account...</>:'Verify & Register →'}
                                </button>
                                <button type="button" onClick={()=>{setMode('signup');setOtp('');}} className="w-full text-center text-xs text-slate-500 hover:text-slate-700">← Back to Sign Up</button>
                            </form>
                        )}
                    </div>
                </div>
                <p className="text-center text-xs text-slate-400 mt-4">Always consult a qualified healthcare professional for medical advice.</p>
            </div>
        </div>
    );
};
export default Login;

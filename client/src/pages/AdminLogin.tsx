import { useState } from 'react';
import { Shield, Mail, Lock, AlertCircle, Loader2, Eye, EyeOff } from 'lucide-react';
import api from '../services/api';

const ADMIN_KEY_STORAGE = 'medbot_admin_session';

const AdminLogin = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!email || !password) { setError('Both fields are required.'); return; }
        setLoading(true); setError('');
        try {
            const res = await api.post('/auth/admin-login', { email, password });
            if (res.data.status === 'success') {
                // Store admin session in localStorage with expiry (8 hours)
                const session = {
                    admin_token: res.data.admin_token,
                    admin_email: res.data.admin_email,
                    expires_at: Date.now() + 8 * 60 * 60 * 1000 // 8 hours
                };
                localStorage.setItem(ADMIN_KEY_STORAGE, JSON.stringify(session));
                window.location.href = '/admin';
            } else {
                setError(res.data.message || 'Login failed.');
            }
        } catch (err: any) {
            setError(err?.response?.data?.message || 'Admin login failed. Check credentials.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-950 to-slate-900 flex items-center justify-center p-4">
            <div className="w-full max-w-sm">
                <div className="bg-white/10 backdrop-blur-xl rounded-3xl shadow-2xl border border-white/20 overflow-hidden">
                    <div className="h-1.5 bg-gradient-to-r from-purple-500 via-indigo-500 to-blue-500" />
                    <div className="p-8">
                        {/* Header */}
                        <div className="flex flex-col items-center mb-7">
                            <div className="w-16 h-16 bg-gradient-to-br from-purple-500 to-indigo-600 rounded-2xl flex items-center justify-center shadow-lg shadow-purple-500/30 mb-4">
                                <Shield className="w-8 h-8 text-white" />
                            </div>
                            <h1 className="text-2xl font-bold text-white">Admin Portal</h1>
                            <p className="text-purple-200 text-sm mt-1 text-center">Restricted Access — Authorized Personnel Only</p>
                        </div>

                        {error && (
                            <div className="flex items-center gap-2 px-3 py-2.5 bg-red-500/20 border border-red-400/30 rounded-xl text-red-200 text-xs mb-5">
                                <AlertCircle className="w-4 h-4 shrink-0" />{error}
                            </div>
                        )}

                        <form onSubmit={handleLogin} className="space-y-4">
                            <div>
                                <label className="text-xs font-semibold text-purple-200 block mb-1.5">Admin Email</label>
                                <div className="relative">
                                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-purple-300" />
                                    <input
                                        id="admin-email"
                                        type="email"
                                        value={email}
                                        onChange={e => setEmail(e.target.value)}
                                        className="w-full pl-10 pr-4 py-3 bg-white/10 border border-white/20 rounded-xl text-sm text-white placeholder-purple-300 focus:outline-none focus:ring-2 focus:ring-purple-500/40 focus:border-purple-400 transition-all"
                                        placeholder="admin@medbotpro.com"
                                        autoComplete="email"
                                    />
                                </div>
                            </div>

                            <div>
                                <label className="text-xs font-semibold text-purple-200 block mb-1.5">Admin Password</label>
                                <div className="relative">
                                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-purple-300" />
                                    <input
                                        id="admin-password"
                                        type={showPassword ? 'text' : 'password'}
                                        value={password}
                                        onChange={e => setPassword(e.target.value)}
                                        className="w-full pl-10 pr-10 py-3 bg-white/10 border border-white/20 rounded-xl text-sm text-white placeholder-purple-300 focus:outline-none focus:ring-2 focus:ring-purple-500/40 focus:border-purple-400 transition-all"
                                        placeholder="••••••••"
                                        autoComplete="current-password"
                                    />
                                    <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-1/2 -translate-y-1/2 text-purple-300 hover:text-white">
                                        {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                    </button>
                                </div>
                            </div>

                            <button
                                id="admin-login-submit"
                                type="submit"
                                disabled={loading}
                                className="w-full py-3 bg-gradient-to-r from-purple-600 to-indigo-600 text-white font-bold rounded-xl hover:from-purple-700 hover:to-indigo-700 transition-all shadow-lg shadow-purple-500/30 disabled:opacity-60 flex items-center justify-center gap-2 text-sm mt-2"
                            >
                                {loading ? <><Loader2 className="w-4 h-4 animate-spin" />Authenticating...</> : <><Shield className="w-4 h-4" />Access Admin Panel</>}
                            </button>
                        </form>

                        <div className="mt-6 pt-4 border-t border-white/10">
                            <a href="/login" className="block text-center text-xs text-purple-300 hover:text-white transition-colors">
                                ← Back to Patient Login
                            </a>
                        </div>

                        <div className="mt-4 bg-yellow-500/10 border border-yellow-400/20 rounded-xl px-3 py-2.5">
                            <p className="text-yellow-200 text-xs text-center">
                                ⚠️ All admin actions are logged and monitored.<br />
                                Unauthorized access is strictly prohibited.
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default AdminLogin;

// Helper to check if admin is logged in (call this from Admin page)
export function getAdminSession(): { admin_token: string; admin_email: string } | null {
    try {
        const raw = localStorage.getItem(ADMIN_KEY_STORAGE);
        if (!raw) return null;
        const session = JSON.parse(raw);
        if (Date.now() > session.expires_at) {
            localStorage.removeItem(ADMIN_KEY_STORAGE);
            return null;
        }
        return session;
    } catch {
        return null;
    }
}

export function adminLogout() {
    localStorage.removeItem(ADMIN_KEY_STORAGE);
    window.location.href = '/admin-login';
}

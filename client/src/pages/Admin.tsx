import { useState, useEffect } from 'react';
import { Shield, Users, MessageSquare, Activity, CheckCircle, AlertCircle, Trash2, RefreshCw, BarChart3, Mail, Clock, LogOut } from 'lucide-react';
import api from '../services/api';
import { getAdminSession, adminLogout } from './AdminLogin';

const ADMIN_KEY = 'medbot-admin-2026';

interface Stats {
    total_users: number;
    total_chats: number;
    total_support_requests: number;
    open_support_requests: number;
    database_connected: boolean;
    generated_at: string;
}

interface SupportMessage {
    _id?: string;
    id?: string;
    name: string;
    email: string;
    subject: string;
    message: string;
    submitted_at: string;
    status: string;
    admin_reply?: string;
    replied_at?: string;
}

interface User {
    _id: string;
    name: string;
    email: string;
    patientId: string;
    role: string;
    created_at: string;
}

type AdminTab = 'overview' | 'users' | 'support' | 'chats';

const Admin = () => {
    // ── Admin Login Guard ──────────────────────────────────────────────────────
    const adminSession = getAdminSession();
    if (!adminSession) {
        // Not authenticated as admin — redirect to admin login
        window.location.href = '/admin-login';
        return null;
    }

    const [activeTab, setActiveTab] = useState<AdminTab>('overview');
    const [stats, setStats] = useState<Stats | null>(null);
    const [users, setUsers] = useState<User[]>([]);
    const [supportMessages, setSupportMessages] = useState<SupportMessage[]>([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [toast, setToast] = useState('');
    const [dbInfo, setDbInfo] = useState<{connected: boolean; label: string; type: string} | null>(null);
    const [dataLoaded, setDataLoaded] = useState(false);

    const [replyingTo, setReplyingTo] = useState<string | null>(null);
    const [replyText, setReplyText] = useState('');

    const showToast = (msg: string) => {
        setToast(msg);
        setTimeout(() => setToast(''), 3500);
    };

    const fetchDbStatus = async () => {
        try {
            const db = await api.get(`/admin/db-status?adminKey=${ADMIN_KEY}`);
            if (db.data.db) setDbInfo(db.data.db);
            return db.data.db?.connected || false;
        } catch {
            return false;
        }
    };

    const fetchAll = async () => {
        setLoading(true);
        const [s, u, sup] = await Promise.allSettled([
            api.get(`/admin/stats?adminKey=${ADMIN_KEY}`),
            api.get(`/admin/users?adminKey=${ADMIN_KEY}`),
            api.get(`/admin/support-messages?adminKey=${ADMIN_KEY}`),
        ]);
        if (s.status === 'fulfilled') setStats(s.value.data.stats);
        if (u.status === 'fulfilled') setUsers(u.value.data.users || []);
        if (sup.status === 'fulfilled') setSupportMessages(sup.value.data.messages || []);

        // Fetch DB status with auto-retry on failure
        const connected = await fetchDbStatus();
        if (!connected) {
            // Retry once after 1.5s — DB may still be initializing
            setTimeout(async () => {
                await fetchDbStatus();
            }, 1500);
        }

        setDataLoaded(true);
        setLoading(false);
    };

    useEffect(() => { fetchAll(); }, []);


    const handleResolve = async (id: string) => {
        try {
            await api.put(`/admin/support-messages/${id}/resolve?adminKey=${ADMIN_KEY}`);
            setSupportMessages(prev =>
                prev.map(m => (m.id === id || m._id === id) ? { ...m, status: 'resolved' } : m)
            );
            showToast('Ticket marked as resolved.');
        } catch { showToast('Failed to resolve.'); }
    };

    const handleReply = async (id: string) => {
        if (!replyText.trim()) return;
        try {
            await api.post(`/admin/support-messages/${id}/reply?adminKey=${ADMIN_KEY}`, { reply: replyText });
            setSupportMessages(prev =>
                prev.map(m => (m.id === id || m._id === id) ? { ...m, admin_reply: replyText, status: 'replied' } : m)
            );
            setReplyingTo(null);
            setReplyText('');
            showToast('Reply sent successfully!');
        } catch { showToast('Failed to send reply.'); }
    };

    const handleDeleteUser = async (id: string) => {
        if (!window.confirm('Delete this user permanently?')) return;
        try {
            await api.delete(`/admin/delete-user/${id}?adminKey=${ADMIN_KEY}`);
            setUsers(prev => prev.filter(u => u._id !== id));
            showToast('User deleted successfully.');
        } catch {
            showToast('Failed to delete user.');
        }
    };

    const tabs: { id: AdminTab; label: string; icon: any }[] = [
        { id: 'overview', label: 'Overview', icon: BarChart3 },
        { id: 'users', label: 'Users', icon: Users },
        { id: 'support', label: 'Support Messages', icon: Mail },
        { id: 'chats', label: 'Activity', icon: MessageSquare },
    ];

    return (
        <div className="space-y-6">
            {/* Toast */}
            {toast && (
                <div className="fixed top-4 right-4 z-50 bg-slate-800 text-white px-4 py-2.5 rounded-xl text-sm shadow-lg flex items-center gap-2">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                    {toast}
                </div>
            )}

            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-3xl font-bold text-slate-800 flex items-center gap-3">
                        <Shield className="w-8 h-8 text-blue-600" />
                        Admin Panel
                    </h1>
                    <p className="text-slate-500 mt-1">Manage users, support requests, and system activity.</p>
                </div>
                <div className="flex items-center gap-2">
                    <span className="text-xs text-slate-400 hidden md:block">Logged in: {adminSession.admin_email}</span>
                    <button
                        onClick={() => { fetchAll(); showToast('Refreshed!'); }}
                        className="flex items-center gap-2 px-4 py-2 bg-blue-50 text-blue-600 rounded-xl hover:bg-blue-100 transition-colors text-sm font-medium"
                    >
                        <RefreshCw className="w-4 h-4" />
                        Refresh
                    </button>
                    <button
                        onClick={adminLogout}
                        className="flex items-center gap-2 px-4 py-2 bg-red-50 text-red-600 rounded-xl hover:bg-red-100 transition-colors text-sm font-medium"
                    >
                        <LogOut className="w-4 h-4" />
                        Logout
                    </button>
                </div>
            </div>

            {/* No false error banners — only show if genuinely no connection */}

            {/* Tabs */}
            <div className="flex gap-1 bg-slate-100 p-1 rounded-xl w-fit">
                {tabs.map(tab => (
                    <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                            activeTab === tab.id
                                ? 'bg-white text-blue-600 shadow-sm'
                                : 'text-slate-500 hover:text-slate-700'
                        }`}
                    >
                        <tab.icon className="w-4 h-4" />
                        {tab.label}
                        {tab.id === 'support' && stats && stats.open_support_requests > 0 && (
                            <span className="bg-red-500 text-white text-[10px] font-bold rounded-full w-4 h-4 flex items-center justify-center">
                                {stats.open_support_requests}
                            </span>
                        )}
                    </button>
                ))}
            </div>

            {/* Overview Tab */}
            {activeTab === 'overview' && (
                <div className="space-y-6">
                    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                        {[
                        { label: 'Total Users', value: dataLoaded ? (stats?.total_users ?? 0) : '...', icon: Users, color: 'bg-blue-50 text-blue-600' },
                            { label: 'Total Chats', value: dataLoaded ? (stats?.total_chats ?? 0) : '...', icon: MessageSquare, color: 'bg-green-50 text-green-600' },
                            { label: 'Support Requests', value: dataLoaded ? (stats?.total_support_requests ?? 0) : '...', icon: Mail, color: 'bg-purple-50 text-purple-600' },
                            { label: 'Open Tickets', value: dataLoaded ? (stats?.open_support_requests ?? 0) : '...', icon: AlertCircle, color: 'bg-orange-50 text-orange-600' },
                        ].map(card => (
                            <div key={card.label} className="bg-white rounded-2xl p-5 border border-slate-100 shadow-sm">
                                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${card.color} mb-3`}>
                                    <card.icon className="w-5 h-5" />
                                </div>
                                <p className="text-3xl font-bold text-slate-800">{card.value}</p>
                                <p className="text-sm text-slate-500 mt-1">{card.label}</p>
                            </div>
                        ))}
                    </div>

                    <div className="bg-white rounded-2xl p-5 border border-slate-100 shadow-sm">
                        <h3 className="font-bold text-slate-800 mb-4 flex items-center gap-2">
                            <Activity className="w-5 h-5 text-blue-600" />
                            System Status
                        </h3>
                        <div className="space-y-3">
                            {[
                                {
                                    label: 'Database Connection',
                                    ok: dbInfo ? dbInfo.connected : stats?.database_connected,
                                    detail: dbInfo ? dbInfo.label : (stats?.database_connected ? 'Connected' : 'Offline')
                                },
                                { label: 'API Server', ok: true, detail: 'Running on port 5000' },
                                { label: 'AI Service (Gemini)', ok: true, detail: 'gemini-1.5-flash' },
                                { label: 'Frontend (React)', ok: true, detail: 'Vite dev server' },
                            ].map(item => (
                                <div key={item.label} className="flex items-center justify-between py-2 border-b border-slate-50 last:border-0">
                                    <div>
                                        <span className="text-sm text-slate-600">{item.label}</span>
                                        {item.detail && <span className="text-xs text-slate-400 ml-2">({item.detail})</span>}
                                    </div>
                                    <div className={`flex items-center gap-1.5 text-xs font-semibold ${item.ok ? 'text-green-600' : 'text-red-500'}`}>
                                        <div className={`w-2 h-2 rounded-full ${item.ok ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
                                        {item.ok ? 'Online' : 'Offline'}
                                    </div>
                                </div>
                            ))}
                        </div>
                        <p className="text-xs text-slate-400 mt-3 flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            Last updated: {stats?.generated_at || 'Loading...'}
                        </p>
                    </div>
                </div>
            )}

            {/* Users Tab */}
            {activeTab === 'users' && (
                <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
                    <div className="p-4 border-b border-slate-100 flex items-center justify-between">
                        <h3 className="font-bold text-slate-800">All Users ({users.length})</h3>
                    </div>
                    <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                            <thead className="bg-slate-50 border-b border-slate-100">
                                <tr>
                                    {['Name', 'Email', 'Patient ID', 'Role', 'Registered', 'Actions'].map(h => (
                                        <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-50">
                                {users.length === 0 ? (
                                    <tr>
                                        <td colSpan={6} className="px-4 py-8 text-center text-slate-400 text-sm">
                                            {loading ? 'Loading users...' : 'No users found in database.'}
                                        </td>
                                    </tr>
                                ) : users.map(u => (
                                    <tr key={u._id} className="hover:bg-slate-50 transition-colors">
                                        <td className="px-4 py-3 font-medium text-slate-800">{u.name}</td>
                                        <td className="px-4 py-3 text-slate-600">{u.email}</td>
                                        <td className="px-4 py-3 text-slate-500 font-mono text-xs">{u.patientId}</td>
                                        <td className="px-4 py-3">
                                            <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${u.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'}`}>
                                                {u.role || 'user'}
                                            </span>
                                        </td>
                                        <td className="px-4 py-3 text-slate-500 text-xs">{u.created_at?.slice(0, 10) || '—'}</td>
                                        <td className="px-4 py-3">
                                            <button
                                                onClick={() => handleDeleteUser(u._id)}
                                                className="text-red-400 hover:text-red-600 hover:bg-red-50 p-1.5 rounded-lg transition-colors"
                                                title="Delete user"
                                            >
                                                <Trash2 className="w-4 h-4" />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            )}

            {/* Support Messages Tab */}
            {activeTab === 'support' && (
                <div className="space-y-3">
                    <div className="flex items-center justify-between">
                        <h3 className="font-bold text-slate-800">Support Messages ({supportMessages.length})</h3>
                        <div className="flex gap-2">
                            <span className="text-xs px-2 py-1 bg-orange-100 text-orange-700 rounded-full font-medium">
                                {supportMessages.filter(m => m.status === 'open').length} open
                            </span>
                            <span className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded-full font-medium">
                                {supportMessages.filter(m => m.status === 'resolved').length} resolved
                            </span>
                        </div>
                    </div>

                    {supportMessages.length === 0 ? (
                        <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 p-8 text-center">
                            <Mail className="w-10 h-10 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
                            <p className="text-slate-500 dark:text-slate-400">{loading ? 'Loading...' : 'No support messages yet.'}</p>
                        </div>
                    ) : supportMessages.map(msg => {
                        const msgId = (msg as any).id || msg._id || '';
                        return (
                        <div key={msgId} className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 p-5 shadow-sm">
                            <div className="flex items-start justify-between gap-4">
                                <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-1 flex-wrap">
                                        <span className="font-semibold text-slate-800 dark:text-slate-100 text-sm">{msg.name}</span>
                                        <span className="text-slate-400 text-xs">·</span>
                                        <span className="text-slate-500 dark:text-slate-400 text-xs">{msg.email}</span>
                                        <span className={`ml-auto px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                            msg.status === 'resolved' ? 'bg-green-100 text-green-700' :
                                            msg.status === 'replied' ? 'bg-blue-100 text-blue-700' :
                                            'bg-orange-100 text-orange-700'
                                        }`}>{msg.status}</span>
                                    </div>
                                    {msg.subject && <p className="text-xs font-semibold text-blue-600 mb-1">{msg.subject}</p>}
                                    <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{msg.message}</p>
                                    <p className="text-xs text-slate-400 mt-2 flex items-center gap-1">
                                        <Clock className="w-3 h-3" />{msg.submitted_at?.slice(0,19)}
                                    </p>
                                    {msg.admin_reply && (
                                        <div className="mt-3 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-100 dark:border-blue-800">
                                            <p className="text-xs font-semibold text-blue-600 mb-1">Admin Reply:</p>
                                            <p className="text-sm text-slate-700 dark:text-slate-300">{msg.admin_reply}</p>
                                        </div>
                                    )}
                                    {replyingTo === msgId && (
                                        <div className="mt-3 space-y-2">
                                            <textarea
                                                className="w-full p-3 rounded-xl border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-800 dark:text-slate-100 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/30"
                                                rows={3} placeholder="Type your reply..."
                                                value={replyText} onChange={e => setReplyText(e.target.value)}
                                            />
                                            <div className="flex gap-2">
                                                <button onClick={() => handleReply(msgId)}
                                                    className="px-4 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-bold hover:bg-blue-700">Send Reply</button>
                                                <button onClick={() => { setReplyingTo(null); setReplyText(''); }}
                                                    className="px-4 py-1.5 bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 rounded-lg text-xs font-medium hover:bg-slate-200">Cancel</button>
                                            </div>
                                        </div>
                                    )}
                                </div>
                                <div className="flex flex-col gap-2 shrink-0">
                                    {msg.status !== 'resolved' && (
                                        <button onClick={() => handleResolve(msgId)}
                                            className="flex items-center gap-1.5 px-3 py-1.5 bg-green-50 text-green-700 hover:bg-green-100 rounded-xl transition-colors text-xs font-semibold">
                                            <CheckCircle className="w-3.5 h-3.5" /> Resolve
                                        </button>
                                    )}
                                    {replyingTo !== msgId && (
                                        <button onClick={() => { setReplyingTo(msgId); setReplyText(''); }}
                                            className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-50 text-blue-700 hover:bg-blue-100 rounded-xl transition-colors text-xs font-semibold">
                                            <Mail className="w-3.5 h-3.5" /> Reply
                                        </button>
                                    )}
                                </div>
                            </div>
                        </div>
                        );
                    })}
                </div>
            )}

            {/* Activity Tab */}
            {activeTab === 'chats' && (
                <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm p-6">
                    <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 mb-6">
                        <Activity className="w-5 h-5" />
                        <p className="text-sm">Real-time activity summary from all users.</p>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="bg-blue-50 dark:bg-blue-900/20 rounded-xl p-4">
                            <p className="text-2xl font-bold text-blue-700">{stats ? stats.total_chats : '...'}</p>
                            <p className="text-sm text-blue-600">Total AI Conversations</p>
                        </div>
                        <div className="bg-green-50 dark:bg-green-900/20 rounded-xl p-4">
                            <p className="text-2xl font-bold text-green-700">{stats ? stats.total_users : '...'}</p>
                            <p className="text-sm text-green-600">Registered Patients</p>
                        </div>
                        <div className="bg-purple-50 dark:bg-purple-900/20 rounded-xl p-4">
                            <p className="text-2xl font-bold text-purple-700">{stats ? stats.total_support_requests : '...'}</p>
                            <p className="text-sm text-purple-600">Support Requests</p>
                        </div>
                        <div className="bg-orange-50 dark:bg-orange-900/20 rounded-xl p-4">
                            <p className="text-2xl font-bold text-orange-700">{stats ? stats.open_support_requests : '...'}</p>
                            <p className="text-sm text-orange-600">Open Tickets</p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default Admin;

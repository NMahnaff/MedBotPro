import { useEffect, useState } from 'react';
import { AlertCircle, Activity, Heart, Thermometer, Plus, X, CheckCircle, MessageCircle, FlaskConical, FileText } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

// ── Vitals Update Modal ──────────────────────────────────────────────────────
const VitalsModal = ({ onClose, onSave, currentVitals }: any) => {
    const [form, setForm] = useState({
        heart_rate: currentVitals?.heart_rate || '',
        bp_systolic: currentVitals?.bp_systolic || '',
        bp_diastolic: currentVitals?.bp_diastolic || '',
        temp_f: currentVitals?.temp_f || '',
    });
    const [saving, setSaving] = useState(false);

    const handleSave = async () => {
        setSaving(true);
        try {
            await onSave({
                heart_rate: form.heart_rate ? Number(form.heart_rate) : null,
                bp_systolic: form.bp_systolic ? Number(form.bp_systolic) : null,
                bp_diastolic: form.bp_diastolic ? Number(form.bp_diastolic) : null,
                temp_f: form.temp_f ? Number(form.temp_f) : null,
            });
            onClose();
        } finally {
            setSaving(false);
        }
    };

    const inp = "w-full px-3 py-2.5 rounded-xl border border-slate-200 dark:border-slate-600 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-500";

    return (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="bg-white dark:bg-slate-800 rounded-3xl shadow-2xl w-full max-w-md p-6 animate-fade-in">
                <div className="flex items-center justify-between mb-5">
                    <h2 className="text-xl font-bold text-slate-800 dark:text-slate-100">Update Vitals</h2>
                    <button onClick={onClose} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
                        <X className="w-5 h-5" />
                    </button>
                </div>

                <div className="space-y-4">
                    <div>
                        <label className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide mb-1 block">Heart Rate (bpm)</label>
                        <input type="number" className={inp} placeholder="e.g. 75" value={form.heart_rate}
                            onChange={e => setForm(f => ({ ...f, heart_rate: e.target.value }))} />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide mb-1 block">Systolic BP (mmHg)</label>
                            <input type="number" className={inp} placeholder="e.g. 120" value={form.bp_systolic}
                                onChange={e => setForm(f => ({ ...f, bp_systolic: e.target.value }))} />
                        </div>
                        <div>
                            <label className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide mb-1 block">Diastolic BP (mmHg)</label>
                            <input type="number" className={inp} placeholder="e.g. 80" value={form.bp_diastolic}
                                onChange={e => setForm(f => ({ ...f, bp_diastolic: e.target.value }))} />
                        </div>
                    </div>
                    <div>
                        <label className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wide mb-1 block">Body Temperature (°F)</label>
                        <input type="number" step="0.1" className={inp} placeholder="e.g. 98.6" value={form.temp_f}
                            onChange={e => setForm(f => ({ ...f, temp_f: e.target.value }))} />
                    </div>
                </div>

                <div className="flex gap-3 mt-6">
                    <button onClick={onClose} className="flex-1 py-2.5 rounded-xl border border-slate-200 dark:border-slate-600 text-slate-600 dark:text-slate-300 text-sm font-medium hover:bg-slate-50 dark:hover:bg-slate-700">Cancel</button>
                    <button onClick={handleSave} disabled={saving}
                        className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-bold hover:from-blue-700 hover:to-indigo-700 disabled:opacity-60 transition-all">
                        {saving ? 'Saving...' : 'Save Vitals'}
                    </button>
                </div>
            </div>
        </div>
    );
};

// ── Emergency SOS Modal ──────────────────────────────────────────────────────
const SOSModal = ({ onClose }: { onClose: () => void }) => (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
        <div className="bg-white dark:bg-slate-800 rounded-3xl shadow-2xl w-full max-w-sm p-6 animate-fade-in border-2 border-red-200 dark:border-red-800">
            <div className="text-center mb-4">
                <div className="w-16 h-16 bg-red-100 dark:bg-red-900/40 rounded-full flex items-center justify-center mx-auto mb-3">
                    <AlertCircle className="w-8 h-8 text-red-600" />
                </div>
                <h2 className="text-2xl font-bold text-red-600">Emergency SOS</h2>
                <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Contact emergency services immediately</p>
            </div>
            <div className="space-y-3 mb-5">
                {[
                    { label: 'Ambulance (Sri Lanka)', number: '1990' },
                    { label: 'Suwaseriya', number: '1990' },
                    { label: 'Police', number: '119' },
                    { label: 'Fire & Rescue', number: '110' },
                    { label: 'National Hospital Colombo', number: '+94 11 269 1111' },
                ].map(({ label, number }) => (
                    <a key={label} href={`tel:${number.replace(/\s/g, '')}`}
                        className="flex items-center justify-between p-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-100 dark:border-red-800 hover:bg-red-100 dark:hover:bg-red-900/40 transition-colors">
                        <span className="text-sm font-semibold text-slate-700 dark:text-slate-200">{label}</span>
                        <span className="text-red-600 font-bold text-sm">{number}</span>
                    </a>
                ))}
            </div>
            <button onClick={onClose} className="w-full py-3 rounded-xl bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 font-semibold hover:bg-slate-200 dark:hover:bg-slate-600 transition-colors">
                Close
            </button>
        </div>
    </div>
);

// ── Score Circle ─────────────────────────────────────────────────────────────
const ScoreCircle = ({ score, label }: { score: number | null; label: string }) => {
    if (score === null) {
        return (
            <div className="relative w-40 h-40 flex items-center justify-center">
                <div className="w-32 h-32 rounded-full border-8 border-slate-200 dark:border-slate-600 flex items-center justify-center">
                    <div className="text-center">
                        <span className="text-2xl font-bold text-slate-400 dark:text-slate-500">N/A</span>
                        <p className="text-xs text-slate-400 dark:text-slate-500">No Data</p>
                    </div>
                </div>
            </div>
        );
    }

    const color = score >= 85 ? '#22c55e' : score >= 70 ? '#3b82f6' : score >= 55 ? '#f59e0b' : '#ef4444';
    const dash = 440;
    const offset = dash - (dash * score / 100);

    return (
        <div className="relative w-40 h-40 flex items-center justify-center">
            <svg className="w-full h-full transform -rotate-90">
                <circle cx="80" cy="80" r="70" stroke="#e2e8f0" strokeWidth="12" fill="transparent" />
                <circle cx="80" cy="80" r="70" stroke={color} strokeWidth="12" fill="transparent"
                    strokeDasharray={dash} strokeDashoffset={offset}
                    className="transition-all duration-1000 ease-out" strokeLinecap="round" />
            </svg>
            <div className="absolute flex flex-col items-center">
                <span className="text-4xl font-bold text-slate-800 dark:text-slate-100">{score}</span>
                <span className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-widest font-semibold">{label}</span>
            </div>
        </div>
    );
};

// ── Main Dashboard Component ─────────────────────────────────────────────────
const Dashboard = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [dashboardData, setDashboardData] = useState<any>(null);
    const [showVitalsModal, setShowVitalsModal] = useState(false);
    const [showSOS, setShowSOS] = useState(false);
    const [savedOk, setSavedOk] = useState(false);
    const [loading, setLoading] = useState(true);

    const fetchDashboard = async () => {
        if (!user) return;
        try {
            const res = await api.get('/dashboard/', {
                params: { userEmail: user.email, patientId: user.patientId }
            });
            setDashboardData(res.data);
        } catch (error) {
            console.error("Dashboard API Error:", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchDashboard(); }, [user]);

    const handleSaveVitals = async (vitals: any) => {
        if (!user) return;
        await api.post('/health/vitals', { email: user.email, ...vitals });
        setSavedOk(true);
        setTimeout(() => setSavedOk(false), 3000);
        await fetchDashboard();
    };

    const firstName = user?.name?.split(' ')[0] || 'Patient';
    const healthScore = dashboardData?.health_score;
    // vitals from API are pre-formatted strings: "75 bpm", "120/80", "98.6°F"
    const vitals = dashboardData?.vitals;
    const recentActivity = dashboardData?.recent_activity || [];
    const hasVitals = dashboardData?.has_vitals;

    const scoreVal = healthScore?.score ?? null;
    const scoreLabel = healthScore?.label ?? 'No Data';
    const scoreFactors = healthScore?.factors ?? [];
    const scoreTips = healthScore?.tips ?? [];

    const VitalCard = ({ icon, color, bgColor, label, value }: any) => (
        <div onClick={() => setShowVitalsModal(true)}
            className="p-5 rounded-2xl bg-white dark:bg-slate-800 border border-slate-100 dark:border-slate-700 shadow-md flex items-center gap-4 hover:shadow-lg transition-all cursor-pointer group">
            <div className={`w-12 h-12 rounded-full ${bgColor} flex items-center justify-center ${color} shrink-0`}>
                {icon}
            </div>
            <div className="min-w-0">
                <p className="text-sm text-slate-500 dark:text-slate-400 font-medium">{label}</p>
                <p className="text-xl font-bold text-slate-800 dark:text-slate-100 truncate">
                    {value || <span className="text-slate-400 dark:text-slate-500 text-base font-normal">Not set — tap to update</span>}
                </p>
            </div>
        </div>
    );

    return (
        <div className="space-y-6 pb-8">
            {/* Modals */}
            {showVitalsModal && (
                <VitalsModal
                    onClose={() => setShowVitalsModal(false)}
                    onSave={handleSaveVitals}
                    currentVitals={dashboardData?.raw_vitals || null}
                />
            )}
            {showSOS && <SOSModal onClose={() => setShowSOS(false)} />}

            {/* Save success toast */}
            {savedOk && (
                <div className="fixed top-6 right-6 z-50 flex items-center gap-2 px-4 py-3 bg-green-600 text-white rounded-xl shadow-xl animate-fade-in">
                    <CheckCircle className="w-4 h-4" /> Vitals saved successfully!
                </div>
            )}

            {/* Header */}
            <div className="flex justify-between items-start gap-4 flex-wrap">
                <div>
                    <h1 className="text-3xl font-bold text-slate-800 dark:text-slate-100">Welcome back, {firstName}</h1>
                    <p className="text-slate-500 dark:text-slate-400 mt-1">Here's your health overview for today.</p>
                </div>
                <button
                    onClick={() => setShowSOS(true)}
                    className="bg-red-500 hover:bg-red-600 text-white px-5 py-3 rounded-full font-bold shadow-lg shadow-red-500/30 flex items-center gap-2 transition-transform hover:scale-105 active:scale-95 animate-pulse"
                >
                    <AlertCircle className="w-5 h-5" /> Emergency SOS
                </button>
            </div>

            {/* Health Score + Vitals */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                {/* Health Score */}
                <div className="lg:col-span-2 p-7 rounded-3xl bg-white dark:bg-slate-800 border border-slate-100 dark:border-slate-700 shadow-xl flex flex-col md:flex-row items-center justify-between gap-6 relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-64 h-64 bg-blue-100/40 dark:bg-blue-900/10 rounded-full blur-3xl -z-10" />
                    <div className="flex-1 space-y-4">
                        <h2 className="text-2xl font-bold text-slate-800 dark:text-slate-100">Your Health Score</h2>
                        {scoreVal === null ? (
                            <div>
                                <p className="text-slate-500 dark:text-slate-400 text-sm mb-3">
                                    No vitals recorded yet. Add your health data to get a real score.
                                </p>
                                <button onClick={() => setShowVitalsModal(true)}
                                    className="flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors">
                                    <Plus className="w-4 h-4" /> Add Vitals Now
                                </button>
                            </div>
                        ) : (
                            <div className="space-y-3">
                                <div className="flex flex-wrap gap-2">
                                    {scoreFactors.map((f: string, i: number) => (
                                        <span key={i} className={`px-3 py-1 rounded-full text-xs font-semibold ${
                                            f.includes('Normal') || f.includes('Excellent') ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400' :
                                            f.includes('Abnormal') || f.includes('Critical') ? 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400' :
                                            'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400'
                                        }`}>{f}</span>
                                    ))}
                                </div>
                                {scoreTips.length > 0 && scoreTips[0] !== 'Keep maintaining a healthy lifestyle!' && (
                                    <p className="text-xs text-slate-500 dark:text-slate-400">{scoreTips[0]}</p>
                                )}
                                <button onClick={() => setShowVitalsModal(true)}
                                    className="text-xs text-blue-600 dark:text-blue-400 hover:underline font-medium">
                                    Update vitals →
                                </button>
                            </div>
                        )}
                    </div>
                    <ScoreCircle score={scoreVal} label={scoreLabel} />
                </div>

                {/* Vital Cards */}
                <div className="space-y-4">
                    <VitalCard icon={<Heart className="w-5 h-5" />} color="text-rose-600" bgColor="bg-rose-100 dark:bg-rose-900/30"
                        label="Heart Rate" value={vitals?.heart_rate} />
                    <VitalCard icon={<Activity className="w-5 h-5" />} color="text-orange-600" bgColor="bg-orange-100 dark:bg-orange-900/30"
                        label="Blood Pressure" value={vitals?.blood_pressure} />
                    <VitalCard icon={<Thermometer className="w-5 h-5" />} color="text-cyan-600" bgColor="bg-cyan-100 dark:bg-cyan-900/30"
                        label="Body Temp" value={vitals?.temp} />
                </div>
            </div>

            {/* Recent Activity + Connect with AI */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                {/* Recent Activity */}
                <div className="p-7 rounded-3xl bg-white dark:bg-slate-800 border border-slate-100 dark:border-slate-700 shadow-xl">
                    <div className="flex items-center justify-between mb-5">
                        <h3 className="text-xl font-bold text-slate-800 dark:text-slate-100">Recent Activity</h3>
                        {recentActivity.length > 0 && (
                            <button onClick={() => navigate('/chat')} className="text-xs text-blue-600 dark:text-blue-400 hover:underline font-medium">View all →</button>
                        )}
                    </div>

                    {loading ? (
                        <div className="space-y-3">
                            {[1,2,3].map(i => (
                                <div key={i} className="h-14 rounded-xl bg-slate-100 dark:bg-slate-700 animate-pulse" />
                            ))}
                        </div>
                    ) : recentActivity.length === 0 ? (
                        <div className="flex flex-col items-center justify-center py-8 text-center">
                            <MessageCircle className="w-10 h-10 text-slate-300 dark:text-slate-600 mb-3" />
                            <p className="text-slate-400 dark:text-slate-500 text-sm">No activity yet.</p>
                            <button onClick={() => navigate('/chat')}
                                className="mt-3 text-xs text-blue-600 dark:text-blue-400 hover:underline font-medium">
                                Start your first chat →
                            </button>
                        </div>
                    ) : (
                        <div className="space-y-3 relative before:absolute before:left-4 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-200 dark:before:bg-slate-600">
                            {recentActivity.map((activity: any, i: number) => (
                                <div key={i} className="relative pl-10">
                                    <div className="absolute left-[11px] top-2 w-3 h-3 rounded-full bg-blue-500 border-2 border-white dark:border-slate-800 shadow-sm" />
                                    <p className="text-xs text-slate-400 dark:text-slate-500 font-medium mb-1">{activity.time}</p>
                                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-700/50 border border-slate-100 dark:border-slate-600">
                                        <p className="font-semibold text-slate-800 dark:text-slate-200 text-sm">
                                            {activity.type === 'chat' && '💬 '}{activity.message}
                                        </p>
                                        {activity.response_preview && (
                                            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">{activity.response_preview}</p>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Quick Actions + Connect with AI */}
                <div className="space-y-4">
                    <div className="p-7 rounded-3xl bg-gradient-to-br from-indigo-600 to-blue-700 text-white shadow-xl flex flex-col justify-between relative overflow-hidden">
                        <div className="absolute top-0 right-0 w-64 h-64 bg-white/10 rounded-full blur-3xl" />
                        <div className="relative z-10">
                            <h3 className="text-2xl font-bold mb-2">Connect with AI</h3>
                            <p className="text-blue-100 mb-5 text-sm">Chat with MedBotPro to check symptoms, understand reports, or ask health questions instantly.</p>
                            <button onClick={() => navigate('/chat')}
                                className="bg-white text-blue-600 px-5 py-2.5 rounded-xl font-bold shadow-lg hover:bg-blue-50 transition-colors text-sm">
                                Start New Chat →
                            </button>
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        {[
                            { label: 'Lab Report', icon: <FlaskConical className="w-5 h-5" />, path: '/analyzer', color: 'from-emerald-500 to-teal-600' },
                            { label: 'Prescription', icon: <FileText className="w-5 h-5" />, path: '/prescription', color: 'from-purple-500 to-violet-600' },
                        ].map(({ label, icon, path, color }) => (
                            <button key={label} onClick={() => navigate(path)}
                                className={`p-4 rounded-2xl bg-gradient-to-br ${color} text-white shadow-lg flex flex-col items-center gap-2 hover:scale-105 transition-transform`}>
                                {icon}
                                <span className="text-xs font-bold">{label}</span>
                            </button>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;

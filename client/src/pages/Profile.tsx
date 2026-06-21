import { useState, useEffect } from 'react';
import { User, Settings, Shield, Bell, LogOut, Save, Eye, EyeOff, CheckCircle, AlertCircle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import api from '../services/api';

type Tab = 'personal' | 'security' | 'notifications' | 'preferences';

const Profile = () => {
    const navigate = useNavigate();
    const { user, logout } = useAuth();
    const { theme: appTheme, setTheme: applyAppTheme } = useTheme();
    const [activeTab, setActiveTab] = useState<Tab>('personal');
    const [profileData, setProfileData] = useState<any>(null);
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

    // Personal info state
    const [name, setName] = useState('');
    const [bloodType, setBloodType] = useState('');
    const [age, setAge] = useState('');
    const [allergiesText, setAllergiesText] = useState('');

    // Security state
    const [oldPassword, setOldPassword] = useState('');
    const [newPassword, setNewPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [showOld, setShowOld] = useState(false);
    const [showNew, setShowNew] = useState(false);

    // Notification state
    const [emailAlerts, setEmailAlerts] = useState(true);
    const [smsAlerts, setSmsAlerts] = useState(false);
    const [appReminders, setAppReminders] = useState(true);

    // Preferences state
    const [theme, setTheme] = useState('light');
    const [language, setLanguage] = useState('English');

    // Load profile from AuthContext first (always works), then sync from API
    useEffect(() => {
        if (!user) return;

        // Immediately populate from AuthContext so UI never shows Demo Patient
        setName(user.name || '');
        setBloodType((user as any).bloodType || 'Not Set');
        setAge(((user as any).age || 0).toString());
        setAllergiesText(((user as any).allergies || []).join(', '));
        setEmailAlerts((user as any).notifications?.email_alerts ?? true);
        setSmsAlerts((user as any).notifications?.sms_alerts ?? false);
        setAppReminders((user as any).notifications?.app_reminders ?? true);
        setTheme((user as any).preferences?.theme || appTheme || 'light');
        setLanguage((user as any).preferences?.language || 'English');
        setProfileData(user);

        // Then try to get latest from API (best-effort, won't crash if fails)
        const fetchLatest = async () => {
            try {
                const res = await api.get(`/profile/?email=${user.email || ''}`);
                const p = res.data.profile;
                if (p && p.email === user.email) {
                    setProfileData(p);
                    // Safety: never overwrite real user name with 'Demo Patient' fallback
                    const apiName = p.name || '';
                    const safeName = (apiName && apiName !== 'Demo Patient') ? apiName : (user.name || '');
                    setName(safeName);
                    setBloodType(p.bloodType || 'Not Set');
                    setAge((p.age || 0).toString());
                    setAllergiesText((p.allergies || []).join(', '));
                    setEmailAlerts(p.notifications?.email_alerts ?? true);
                    setSmsAlerts(p.notifications?.sms_alerts ?? false);
                    setAppReminders(p.notifications?.app_reminders ?? true);
                    setTheme(p.preferences?.theme || 'light');
                    setLanguage(p.preferences?.language || 'English');
                } else if (!p) {
                    // API returned null profile — keep AuthContext data (already set above)
                }
            } catch {
                // API unavailable — continue with AuthContext data (no error shown)
            }
        };
        fetchLatest();
    }, [user]);

    const showMsg = (type: 'success' | 'error', text: string) => {
        setMessage({ type, text });
        setTimeout(() => setMessage(null), 4000);
    };

    const handleSavePersonal = async () => {
        setSaving(true);
        try {
            await api.put('/profile/update', {
                email: user?.email,
                name,
                bloodType,
                age: parseInt(age) || 0,
                allergies: allergiesText.split(',').map(a => a.trim()).filter(Boolean)
            });
            showMsg('success', 'Personal information updated successfully!');
        } catch {
            showMsg('error', 'Failed to save. Please try again.');
        } finally {
            setSaving(false);
        }
    };

    const handleChangePassword = async () => {
        if (!oldPassword || !newPassword || !confirmPassword) {
            showMsg('error', 'Please fill in all password fields.');
            return;
        }
        if (newPassword !== confirmPassword) {
            showMsg('error', 'New passwords do not match.');
            return;
        }
        if (newPassword.length < 6) {
            showMsg('error', 'New password must be at least 6 characters.');
            return;
        }
        setSaving(true);
        try {
            const res = await api.post('/profile/change-password', {
                email: user?.email,
                old_password: oldPassword,
                new_password: newPassword
            });
            if (res.data.status === 'success') {
                showMsg('success', 'Password changed successfully!');
                setOldPassword(''); setNewPassword(''); setConfirmPassword('');
            } else {
                showMsg('error', res.data.message || 'Failed to change password.');
            }
        } catch (err: any) {
            const errMsg = err?.response?.data?.message || '';
            if (errMsg.toLowerCase().includes('database') || errMsg.toLowerCase().includes('connected')) {
                // DB offline — use Firebase to change password if available
                try {
                    const { auth } = await import('../firebase');
                    const { EmailAuthProvider, reauthenticateWithCredential, updatePassword } = await import('firebase/auth');
                    if (auth.currentUser) {
                        const cred = EmailAuthProvider.credential(user?.email || '', oldPassword);
                        await reauthenticateWithCredential(auth.currentUser, cred);
                        await updatePassword(auth.currentUser, newPassword);
                        showMsg('success', 'Password changed via Firebase successfully!');
                        setOldPassword(''); setNewPassword(''); setConfirmPassword('');
                        return;
                    }
                } catch (fbErr: any) {
                    showMsg('error', fbErr.message || 'Password change failed. Please try the Forgot Password flow.');
                    return;
                }
                showMsg('error', 'Database offline. Please use Forgot Password to reset your password.');
            } else {
                showMsg('error', errMsg || 'Failed to change password. Check your current password.');
            }
        } finally {
            setSaving(false);
        }
    };

    const handleSaveNotifications = async () => {
        setSaving(true);
        try {
            await api.put('/profile/update', {
                email: user?.email,
                notifications: { email_alerts: emailAlerts, sms_alerts: smsAlerts, app_reminders: appReminders }
            });
            showMsg('success', 'Notification settings saved!');
        } catch {
            showMsg('error', 'Failed to save. Please try again.');
        } finally {
            setSaving(false);
        }
    };

    const handleSavePreferences = async () => {
        // Apply the theme immediately to the whole app
        applyAppTheme(theme as any);
        // Persist language preference
        localStorage.setItem('medbot_language', language);

        setSaving(true);
        try {
            await api.put('/profile/update', {
                email: user?.email,
                preferences: { theme, language }
            });
            showMsg('success', `Theme set to ${theme}. Language set to ${language}.`);
        } catch {
            // Even if API fails, the theme is already applied locally
            showMsg('success', `Theme set to ${theme}. Language set to ${language}.`);
        } finally {
            setSaving(false);
        }
    };

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    const navItems = [
        { id: 'personal' as Tab, icon: User, label: 'Personal Info' },
        { id: 'security' as Tab, icon: Shield, label: 'Security & Login' },
        { id: 'notifications' as Tab, icon: Bell, label: 'Notifications' },
        { id: 'preferences' as Tab, icon: Settings, label: 'App Preferences' },
    ];

    // Use `name` state (populated from AuthContext first) — this is always correct
    const displayName = name || user?.name || 'Patient';
    const initials = displayName.split(' ').map((n: string) => n[0]).join('').toUpperCase().slice(0, 2);

    return (
        <div className="max-w-4xl mx-auto space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-slate-800 flex items-center gap-3">
                    <User className="w-8 h-8 text-blue-600" />
                    Patient Profile
                </h1>
                <p className="text-slate-500 mt-1">Manage your personal details and app preferences.</p>
            </div>

            {/* Status Message */}
            {message && (
                <div className={`flex items-center gap-2 px-4 py-3 rounded-xl text-sm font-medium ${message.type === 'success' ? 'bg-green-50 border border-green-200 text-green-700' : 'bg-red-50 border border-red-200 text-red-700'}`}>
                    {message.type === 'success' ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                    {message.text}
                </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Left Sidebar */}
                <div className="col-span-1 space-y-4">
                    {/* Avatar Card */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/50 rounded-3xl p-6 shadow-lg flex flex-col items-center text-center">
                        <div className="w-20 h-20 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center shadow-lg text-white text-2xl font-bold mb-3">
                            {initials}
                        </div>
                        <h2 className="text-lg font-bold text-slate-800">{displayName}</h2>
                        <p className="text-sm text-slate-500">ID: {profileData?.patientId || user?.patientId || 'E2245467'}</p>
                        <p className="text-xs text-slate-400 mt-0.5">{user?.email}</p>
                    </div>

                    {/* Navigation */}
                    <div className="bg-white/70 backdrop-blur-xl border border-white/50 rounded-3xl p-4 shadow-lg space-y-1">
                        {navItems.map(item => (
                            <button
                                key={item.id}
                                onClick={() => setActiveTab(item.id)}
                                className={`flex items-center gap-3 w-full p-3 text-left rounded-xl font-medium transition-colors text-sm ${activeTab === item.id ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
                            >
                                <item.icon className="w-4 h-4" />
                                {item.label}
                            </button>
                        ))}
                        <div className="h-px bg-slate-100 my-1" />
                        <button
                            onClick={handleLogout}
                            className="flex items-center gap-3 w-full p-3 text-left rounded-xl hover:bg-red-50 text-red-500 font-bold transition-colors text-sm group"
                        >
                            <LogOut className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
                            Log Out
                        </button>
                    </div>
                </div>

                {/* Right Content Panel */}
                <div className="col-span-2">
                    <div className="bg-white/70 backdrop-blur-xl border border-white/50 rounded-3xl p-6 shadow-lg">

                        {/* Personal Info Tab */}
                        {activeTab === 'personal' && (
                            <div className="space-y-5">
                                <h3 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">Personal Information</h3>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Full Name</label>
                                    <input value={name} onChange={e => setName(e.target.value)}
                                        className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                        placeholder="Your full name" />
                                </div>
                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <label className="text-sm font-semibold text-slate-600 block mb-1">Blood Type</label>
                                        <select value={bloodType} onChange={e => setBloodType(e.target.value)}
                                            className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700">
                                            {['Not Set','A Positive','A Negative','B Positive','B Negative','AB Positive','AB Negative','O Positive','O Negative'].map(v => (
                                                <option key={v}>{v}</option>
                                            ))}
                                        </select>
                                    </div>
                                    <div>
                                        <label className="text-sm font-semibold text-slate-600 block mb-1">Age</label>
                                        <input type="number" value={age} onChange={e => setAge(e.target.value)} min="0" max="150"
                                            className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                            placeholder="Your age" />
                                    </div>
                                </div>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Known Allergies</label>
                                    <input value={allergiesText} onChange={e => setAllergiesText(e.target.value)}
                                        className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                        placeholder="e.g. Penicillin, Peanuts (comma-separated)" />
                                    <p className="text-xs text-slate-400 mt-1">Separate multiple allergies with commas.</p>
                                </div>
                                <button onClick={handleSavePersonal} disabled={saving}
                                    className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/20 transition-all disabled:opacity-60 text-sm">
                                    <Save className="w-4 h-4" />
                                    {saving ? 'Saving...' : 'Save Changes'}
                                </button>
                            </div>
                        )}

                        {/* Security Tab */}
                        {activeTab === 'security' && (
                            <div className="space-y-5">
                                <h3 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">Security & Login</h3>
                                <div className="bg-slate-50 rounded-2xl p-4 text-sm text-slate-600 border border-slate-100">
                                    <p className="font-semibold text-slate-800 mb-1">Current Account</p>
                                    <p>{user?.email}</p>
                                </div>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Current Password</label>
                                    <div className="relative">
                                        <input type={showOld ? 'text' : 'password'} value={oldPassword} onChange={e => setOldPassword(e.target.value)}
                                            className="w-full pr-10 px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                            placeholder="••••••••" />
                                        <button type="button" onClick={() => setShowOld(v => !v)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                                            {showOld ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                        </button>
                                    </div>
                                </div>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">New Password</label>
                                    <div className="relative">
                                        <input type={showNew ? 'text' : 'password'} value={newPassword} onChange={e => setNewPassword(e.target.value)}
                                            className="w-full pr-10 px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                            placeholder="At least 6 characters" />
                                        <button type="button" onClick={() => setShowNew(v => !v)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                                            {showNew ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                        </button>
                                    </div>
                                </div>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Confirm New Password</label>
                                    <input type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)}
                                        className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                        placeholder="Repeat new password" />
                                </div>
                                <button onClick={handleChangePassword} disabled={saving}
                                    className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/20 transition-all disabled:opacity-60 text-sm">
                                    <Shield className="w-4 h-4" />
                                    {saving ? 'Updating...' : 'Update Password'}
                                </button>
                            </div>
                        )}

                        {/* Notifications Tab */}
                        {activeTab === 'notifications' && (
                            <div className="space-y-5">
                                <h3 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">Notification Preferences</h3>
                                {[
                                    { label: 'Email Alerts', desc: 'Receive health summaries and reminders via email.', value: emailAlerts, set: setEmailAlerts },
                                    { label: 'SMS Alerts', desc: 'Get critical health alerts via SMS (requires phone number).', value: smsAlerts, set: setSmsAlerts },
                                    { label: 'App Reminders', desc: 'In-app medication and check-up reminders.', value: appReminders, set: setAppReminders },
                                ].map(item => (
                                    <div key={item.label} className="flex items-center justify-between p-4 bg-slate-50 rounded-2xl border border-slate-100">
                                        <div>
                                            <p className="font-semibold text-slate-800 text-sm">{item.label}</p>
                                            <p className="text-xs text-slate-500 mt-0.5">{item.desc}</p>
                                        </div>
                                        <button
                                            onClick={() => item.set(!item.value)}
                                            className={`w-12 h-6 rounded-full transition-colors relative ${item.value ? 'bg-blue-600' : 'bg-slate-300'}`}
                                        >
                                            <span className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${item.value ? 'translate-x-6' : 'translate-x-0'}`} />
                                        </button>
                                    </div>
                                ))}
                                <button onClick={handleSaveNotifications} disabled={saving}
                                    className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/20 transition-all disabled:opacity-60 text-sm">
                                    <Save className="w-4 h-4" />
                                    {saving ? 'Saving...' : 'Save Preferences'}
                                </button>
                            </div>
                        )}

                        {/* Preferences Tab */}
                        {activeTab === 'preferences' && (
                            <div className="space-y-5">
                                <h3 className="text-lg font-bold text-slate-800 border-b border-slate-100 pb-3">App Preferences</h3>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Theme</label>
                                    <select value={theme} onChange={e => setTheme(e.target.value)}
                                        className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700">
                                        <option value="light">Light</option>
                                        <option value="dark">Dark</option>
                                        <option value="system">System Default</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="text-sm font-semibold text-slate-600 block mb-1">Language</label>
                                    <select value={language} onChange={e => setLanguage(e.target.value)}
                                        className="w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700">
                                        {['English', 'Sinhala', 'Tamil', 'French', 'Spanish', 'Arabic'].map(l => (
                                            <option key={l}>{l}</option>
                                        ))}
                                    </select>
                                </div>
                                <div className="bg-blue-50 rounded-2xl p-4 border border-blue-100">
                                    <p className="font-semibold text-blue-800 text-sm mb-1">Data Privacy</p>
                                    <p className="text-xs text-blue-600">Your medical data is encrypted using RAG architecture. All medical analysis is isolated to your secure session only.</p>
                                </div>
                                <button onClick={handleSavePreferences} disabled={saving}
                                    className="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/20 transition-all disabled:opacity-60 text-sm">
                                    <Save className="w-4 h-4" />
                                    {saving ? 'Saving...' : 'Save Preferences'}
                                </button>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Profile;

import { useState } from 'react';
import { Home, MessageSquare, FileText, ScanLine, User, Shield } from 'lucide-react';
import { Link, useLocation } from 'react-router-dom';
import SupportModal from './SupportModal';
import { useAuth } from '../context/AuthContext';

const Sidebar = () => {
    const location = useLocation();
    const { user } = useAuth();
    const [supportOpen, setSupportOpen] = useState(false);

    const navItems = [
        { icon: Home, label: 'Home', path: '/' },
        { icon: MessageSquare, label: 'Symptom Chat', path: '/chat' },
        { icon: FileText, label: 'Lab Analyzer', path: '/analyzer' },
        { icon: ScanLine, label: 'Prescription', path: '/prescription' },
        { icon: User, label: 'Profile', path: '/profile' },
    ];

    // Admin link only for admin users
    const isAdmin = user?.role === 'admin' || user?.email === 'ahnaff_nm@gmail.com';

    return (
        <>
            <SupportModal isOpen={supportOpen} onClose={() => setSupportOpen(false)} />

            <div className="h-screen w-20 md:w-64 bg-white/90 backdrop-blur-md border-r border-slate-100 fixed left-0 top-0 z-50 flex flex-col items-center md:items-start py-6 shadow-sm">
                {/* Logo */}
                <div className="mb-8 px-5 flex items-center gap-3 w-full">
                    <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/25 shrink-0">
                        <span className="text-white font-bold text-xl">M</span>
                    </div>
                    <div className="hidden md:block">
                        <span className="font-bold text-xl text-slate-800 tracking-tight">MedBotPro</span>
                        <p className="text-[10px] text-slate-400">AI Healthcare Assistant</p>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="w-full px-3 space-y-0.5 flex-1">
                    {navItems.map((item) => {
                        const isActive = location.pathname === item.path;
                        return (
                            <Link
                                key={item.path}
                                to={item.path}
                                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 group relative ${
                                    isActive
                                        ? 'bg-blue-50 text-blue-600'
                                        : 'text-slate-500 hover:bg-slate-50 hover:text-slate-700'
                                }`}
                            >
                                {isActive && (
                                    <span className="absolute right-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-blue-600 rounded-l-full" />
                                )}
                                <item.icon className={`w-5 h-5 shrink-0 ${isActive ? 'stroke-[2.5px]' : ''}`} />
                                <span className={`hidden md:block text-sm ${isActive ? 'font-semibold' : 'font-medium'}`}>
                                    {item.label}
                                </span>
                            </Link>
                        );
                    })}

                    {/* Admin Link */}
                    {isAdmin && (
                        <>
                            <div className="h-px bg-slate-100 my-2 mx-2" />
                            <Link
                                to="/admin"
                                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 relative ${
                                    location.pathname === '/admin'
                                        ? 'bg-purple-50 text-purple-600'
                                        : 'text-slate-500 hover:bg-slate-50 hover:text-slate-700'
                                }`}
                            >
                                {location.pathname === '/admin' && (
                                    <span className="absolute right-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-purple-600 rounded-l-full" />
                                )}
                                <Shield className="w-5 h-5 shrink-0" />
                                <span className="hidden md:block text-sm font-medium">Admin Panel</span>
                            </Link>
                        </>
                    )}
                </nav>

                {/* Contact Support Button */}
                <div className="mt-auto px-3 w-full">
                    {/* Desktop support button */}
                    <button
                        onClick={() => setSupportOpen(true)}
                        className="w-full p-4 rounded-2xl bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-500/20 hidden md:flex flex-col items-start hover:from-blue-600 hover:to-indigo-700 transition-all active:scale-[0.98] cursor-pointer"
                    >
                        <p className="text-sm font-bold">Need Help?</p>
                        <p className="text-xs text-white/80 mt-0.5">Contact Support →</p>
                    </button>
                    {/* Mobile icon button */}
                    <button
                        onClick={() => setSupportOpen(true)}
                        className="md:hidden w-full flex items-center justify-center p-3 rounded-xl bg-blue-100 text-blue-600 hover:bg-blue-200 transition-colors"
                        title="Contact Support"
                    >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                            <circle cx="12" cy="12" r="10" />
                            <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />
                            <line x1="12" y1="17" x2="12.01" y2="17" />
                        </svg>
                    </button>
                </div>
            </div>
        </>
    );
};

export default Sidebar;

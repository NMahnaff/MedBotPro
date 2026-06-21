import { useState } from 'react';
import { X, Send, CheckCircle, AlertCircle, HelpCircle } from 'lucide-react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';

interface SupportModalProps {
    isOpen: boolean;
    onClose: () => void;
}

const SupportModal = ({ isOpen, onClose }: SupportModalProps) => {
    const { user } = useAuth();
    const [name, setName] = useState(user?.name || '');
    const [email, setEmail] = useState(user?.email || '');
    const [subject, setSubject] = useState('');
    const [message, setMessage] = useState('');
    const [sending, setSending] = useState(false);
    const [status, setStatus] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

    if (!isOpen) return null;

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!name || !email || !message) {
            setStatus({ type: 'error', text: 'Please fill in Name, Email, and Message.' });
            return;
        }
        setSending(true);
        setStatus(null);
        try {
            const res = await api.post('/support/contact', { name, email, subject, message });
            setStatus({ type: 'success', text: res.data.message });
            setSubject('');
            setMessage('');
            setTimeout(onClose, 3000);
        } catch (err: any) {
            setStatus({ type: 'error', text: err?.response?.data?.message || 'Failed to send. Please try again.' });
        } finally {
            setSending(false);
        }
    };

    return (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
            {/* Backdrop */}
            <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />

            {/* Modal */}
            <div className="relative bg-white rounded-3xl shadow-2xl w-full max-w-md z-10 overflow-hidden">
                {/* Header */}
                <div className="bg-gradient-to-r from-blue-600 to-indigo-600 px-6 py-5 flex items-center justify-between">
                    <div className="flex items-center gap-3 text-white">
                        <HelpCircle className="w-6 h-6" />
                        <div>
                            <h2 className="font-bold text-lg">Contact Support</h2>
                            <p className="text-blue-100 text-xs">We'll respond within 24 hours</p>
                        </div>
                    </div>
                    <button onClick={onClose} className="text-white/80 hover:text-white transition-colors">
                        <X className="w-5 h-5" />
                    </button>
                </div>

                {/* Body */}
                <form onSubmit={handleSubmit} className="p-6 space-y-4">
                    {status && (
                        <div className={`flex items-start gap-2 px-4 py-3 rounded-xl text-sm ${status.type === 'success' ? 'bg-green-50 border border-green-200 text-green-700' : 'bg-red-50 border border-red-200 text-red-700'}`}>
                            {status.type === 'success' ? <CheckCircle className="w-4 h-4 shrink-0 mt-0.5" /> : <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />}
                            <span>{status.text}</span>
                        </div>
                    )}

                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-xs font-bold text-slate-600 block mb-1">Your Name *</label>
                            <input value={name} onChange={e => setName(e.target.value)}
                                className="w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                placeholder="Full name" />
                        </div>
                        <div>
                            <label className="text-xs font-bold text-slate-600 block mb-1">Email *</label>
                            <input type="email" value={email} onChange={e => setEmail(e.target.value)}
                                className="w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700"
                                placeholder="your@email.com" />
                        </div>
                    </div>

                    <div>
                        <label className="text-xs font-bold text-slate-600 block mb-1">Subject</label>
                        <select value={subject} onChange={e => setSubject(e.target.value)}
                            className="w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700">
                            <option value="">Select a topic...</option>
                            <option value="Technical Issue">Technical Issue</option>
                            <option value="Account Problem">Account Problem</option>
                            <option value="AI Response Quality">AI Response Quality</option>
                            <option value="Feature Request">Feature Request</option>
                            <option value="Privacy Concern">Privacy Concern</option>
                            <option value="Other">Other</option>
                        </select>
                    </div>

                    <div>
                        <label className="text-xs font-bold text-slate-600 block mb-1">Message *</label>
                        <textarea value={message} onChange={e => setMessage(e.target.value)} rows={4}
                            className="w-full px-3 py-2.5 border border-slate-200 rounded-xl text-sm bg-slate-50 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 text-slate-700 resize-none"
                            placeholder="Describe your issue or question in detail..." />
                    </div>

                    <button type="submit" disabled={sending}
                        className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/20 transition-all disabled:opacity-60 flex items-center justify-center gap-2 text-sm">
                        {sending ? (
                            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        ) : (
                            <><Send className="w-4 h-4" /> Send Message</>
                        )}
                    </button>
                </form>
            </div>
        </div>
    );
};

export default SupportModal;

import { useState, useEffect, useRef, useCallback } from 'react';
import { Send, Paperclip, Image as ImageIcon, Trash2, MessageSquare, Plus, AlertCircle, Copy, Edit2, Check, ChevronRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import MarkdownRenderer from '../components/MarkdownRenderer';

// ── Types ──────────────────────────────────────────────────────────────────────

interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: string;
}

interface ChatSession {
    session_id: string;
    first_message: string;
    time: string;
    message_count: number;
}

// ── Helpers ────────────────────────────────────────────────────────────────────

const newSessionId = () => `sess-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

const fileToBase64 = (file: File): Promise<string> =>
    new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.readAsDataURL(file);
        reader.onload = () => resolve(reader.result as string);
        reader.onerror = reject;
    });

const truncate = (s: string, n: number) => (s.length > n ? s.slice(0, n) + '…' : s);

// ── Welcome Message ────────────────────────────────────────────────────────────

const makeWelcome = (name?: string): Message => ({
    id: 'welcome',
    role: 'assistant',
    content: `Hello${name ? `, ${name.split(' ')[0]}` : ''}! I'm **MedBotPro**, your AI healthcare assistant.\n\nYou can ask me about symptoms, medications, lab results, or any health-related question. How can I help you today?`,
    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
});

// ── Main Component ─────────────────────────────────────────────────────────────

const Chat = () => {
    const { user } = useAuth();

    // ── State ──────────────────────────────────────────────────────────────────
    // Persist session across page refreshes — same as ChatGPT behaviour
    const [currentSessionId, setCurrentSessionId] = useState<string>(() => {
        const saved = localStorage.getItem('medbotpro_session_id');
        return saved || newSessionId();
    });
    const [messages, setMessages] = useState<Message[]>(() => [makeWelcome(user?.name)]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    // Sidebar
    const [sessions, setSessions] = useState<ChatSession[]>([]);
    const [sessionsLoading, setSessionsLoading] = useState(false);
    const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

    // File attachment
    const [attachedFile, setAttachedFile] = useState<File | null>(null);
    const fileRef = useRef<HTMLInputElement>(null);
    const imageRef = useRef<HTMLInputElement>(null);

    // Copy/edit
    const [copiedId, setCopiedId] = useState<string | null>(null);

    // Scroll
    const bottomRef = useRef<HTMLDivElement>(null);

    // ── Effects ────────────────────────────────────────────────────────────────

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    useEffect(() => {
        fetchSessions();
    }, [user]);

    // ── Session Fetching ───────────────────────────────────────────────────────

    const fetchSessions = useCallback(async () => {
        if (!user?.email) return;
        setSessionsLoading(true);
        try {
            const res = await api.get(`/chat/sessions?userEmail=${encodeURIComponent(user.email)}`);
            const list: ChatSession[] = res.data.sessions || [];
            setSessions(list);

            // Auto-restore: if localStorage has a session that exists in history, mark it active
            const saved = localStorage.getItem('medbotpro_session_id');
            if (saved && list.some(s => s.session_id === saved)) {
                setActiveSessionId(saved);
            }
        } catch (e) {
            console.error('Sessions fetch failed:', e);
        } finally {
            setSessionsLoading(false);
        }
    }, [user]);

    // ── Load a Session's Messages ──────────────────────────────────────────────

    const loadSession = async (session: ChatSession) => {
        if (session.session_id === activeSessionId) return;
        setActiveSessionId(session.session_id);
        setCurrentSessionId(session.session_id);
        localStorage.setItem('medbotpro_session_id', session.session_id);
        setError('');
        setLoading(true);

        try {
            const res = await api.get(
                `/chat/history?session_id=${encodeURIComponent(session.session_id)}&limit=200`
            );
            const hist = res.data.history || [];

            // Rebuild the full conversation thread — no header message
            const rebuilt: Message[] = [];
            hist.forEach((item: any) => {
                rebuilt.push({
                    id: `h-u-${item.id}`,
                    role: 'user',
                    content: item.user_message,
                    timestamp: item.timestamp,
                });
                rebuilt.push({
                    id: `h-a-${item.id}`,
                    role: 'assistant',
                    content: item.ai_response,
                    timestamp: item.timestamp,
                });
            });

            // If session is empty (shouldn't happen), show welcome
            setMessages(rebuilt.length > 0 ? rebuilt : [makeWelcome(user?.name)]);
        } catch (e) {
            console.error('Load session failed:', e);
            setError('Failed to load this session. Please try again.');
        } finally {
            setLoading(false);
        }
    };

    // ── New Chat ───────────────────────────────────────────────────────────────

    const startNewChat = () => {
        const sid = newSessionId();
        setCurrentSessionId(sid);
        setActiveSessionId(null);
        localStorage.setItem('medbotpro_session_id', sid);
        setMessages([makeWelcome(user?.name)]);
        setError('');
        setAttachedFile(null);
    };

    // ── Send Message ───────────────────────────────────────────────────────────

    const sendMessage = async () => {
        const text = input.trim();
        if (!text && !attachedFile) return;
        if (loading) return;

        const userMsg: Message = {
            id: `u-${Date.now()}`,
            role: 'user',
            content: attachedFile ? `${text} [Attached: ${attachedFile.name}]` : text,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        };

        setMessages(prev => [...prev, userMsg]);
        setInput('');
        const fileSnapshot = attachedFile;
        setAttachedFile(null);
        setLoading(true);
        setError('');

        try {
            let base64Image: string | undefined;
            if (fileSnapshot && fileSnapshot.type.startsWith('image/')) {
                const b64 = await fileToBase64(fileSnapshot);
                base64Image = b64.split(',')[1];
            }

            const res = await api.post('/chat/', {
                message: text,
                patientId: user?.patientId || 'anonymous',
                userEmail: user?.email || 'anonymous',
                session_id: currentSessionId,
                image_data: base64Image,
            });

            const botMsg: Message = {
                id: `a-${Date.now()}`,
                role: 'assistant',
                content: res.data.response || 'I received your message.',
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            };
            setMessages(prev => [...prev, botMsg]);

            // Persist this session ID and mark as active
            localStorage.setItem('medbotpro_session_id', currentSessionId);
            setActiveSessionId(currentSessionId);

            // Refresh sidebar so the new/updated session appears
            fetchSessions();
        } catch (err: any) {
            const errText =
                err?.response?.data?.error ||
                'Failed to reach the AI. Please check your connection.';
            setError(errText);
            setMessages(prev => [
                ...prev,
                {
                    id: `err-${Date.now()}`,
                    role: 'assistant',
                    content: "I'm having trouble connecting right now. Please try again in a moment.",
                    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                },
            ]);
        } finally {
            setLoading(false);
        }
    };

    // ── Delete Session ─────────────────────────────────────────────────────────

    const handleDeleteSession = async (e: React.MouseEvent, session_id: string) => {
        e.stopPropagation();
        try {
            await api.delete(`/chat/delete-session/${session_id}`, {
                data: { userEmail: user?.email },
            });
            setSessions(prev => prev.filter(s => s.session_id !== session_id));
            if (session_id === activeSessionId) startNewChat();
        } catch (e) {
            console.error('Delete session failed:', e);
        }
    };

    const handleDeleteAll = async () => {
        if (!window.confirm('Delete ALL chat history? This cannot be undone.')) return;
        try {
            await api.delete('/chat/delete-all', {
                data: { userEmail: user?.email, patientId: user?.patientId },
            });
            setSessions([]);
            startNewChat();
        } catch (e) {
            console.error('Delete all failed:', e);
        }
    };

    // ── Copy / Edit ────────────────────────────────────────────────────────────

    const handleCopy = (text: string, id: string) => {
        navigator.clipboard.writeText(text).catch(() => {});
        setCopiedId(id);
        setTimeout(() => setCopiedId(null), 2000);
    };

    const handleEdit = (text: string) => {
        setInput(text.replace(/ \[Attached: .*?\]$/, ''));
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    // ── Render ─────────────────────────────────────────────────────────────────

    return (
        <div className="flex h-[calc(100vh-2rem)] gap-4">
            {/* ── Left: Sessions Sidebar ─────────────────────────────────────── */}
            <div className="w-64 shrink-0 flex flex-col bg-white dark:bg-slate-800 rounded-2xl shadow-sm border border-slate-100 dark:border-slate-700 overflow-hidden">
                {/* Sidebar Header */}
                <div className="p-4 border-b border-slate-100 dark:border-slate-700 flex items-center justify-between">
                    <h2 className="font-bold text-slate-800 dark:text-slate-100 text-sm">Conversations</h2>
                    <button
                        onClick={startNewChat}
                        className="p-1.5 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-900/50 transition-colors"
                        title="New Conversation"
                    >
                        <Plus className="w-3.5 h-3.5" />
                    </button>
                </div>

                {/* New Chat CTA */}
                <button
                    onClick={startNewChat}
                    className={`mx-3 mt-3 mb-1 flex items-center gap-2 px-3 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                        activeSessionId === null
                            ? 'bg-blue-600 text-white shadow-md shadow-blue-500/20'
                            : 'bg-slate-50 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-50 dark:hover:bg-blue-900/20 hover:text-blue-600 dark:hover:text-blue-400'
                    }`}
                >
                    <Plus className="w-3.5 h-3.5" />
                    New Conversation
                </button>

                {/* Sessions List */}
                <div className="flex-1 overflow-y-auto p-2 space-y-0.5">
                    {sessionsLoading ? (
                        <div className="flex items-center justify-center py-8">
                            <div className="w-5 h-5 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
                        </div>
                    ) : sessions.length === 0 ? (
                        <div className="text-center py-8 px-3">
                            <MessageSquare className="w-8 h-8 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
                            <p className="text-xs text-slate-400 dark:text-slate-500">No past conversations yet.</p>
                            <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Start chatting!</p>
                        </div>
                    ) : (
                        sessions.map(session => (
                            <div
                                key={session.session_id}
                                onClick={() => loadSession(session)}
                                className={`group flex items-start gap-2 p-2.5 rounded-xl cursor-pointer transition-all relative ${
                                    activeSessionId === session.session_id
                                        ? 'bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800'
                                        : 'hover:bg-slate-50 dark:hover:bg-slate-700/50'
                                }`}
                            >
                                {activeSessionId === session.session_id && (
                                    <ChevronRight className="w-3 h-3 text-blue-500 shrink-0 mt-0.5" />
                                )}
                                <div className="flex-1 min-w-0">
                                    <p className={`text-xs font-medium leading-tight truncate ${
                                        activeSessionId === session.session_id
                                            ? 'text-blue-700 dark:text-blue-300'
                                            : 'text-slate-700 dark:text-slate-200'
                                    }`}>
                                        {truncate(session.first_message || 'New conversation', 38)}
                                    </p>
                                    <div className="flex items-center gap-1.5 mt-0.5">
                                        <p className="text-[10px] text-slate-400 dark:text-slate-500">
                                            {session.time}
                                        </p>
                                        <span className="text-[10px] text-slate-300 dark:text-slate-600">·</span>
                                        <p className="text-[10px] text-slate-400 dark:text-slate-500">
                                            {session.message_count} msg{session.message_count !== 1 ? 's' : ''}
                                        </p>
                                    </div>
                                </div>
                                <button
                                    onClick={e => handleDeleteSession(e, session.session_id)}
                                    className="opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 text-red-400 shrink-0"
                                    title="Delete conversation"
                                >
                                    <Trash2 className="w-3 h-3" />
                                </button>
                            </div>
                        ))
                    )}
                </div>

                {/* Clear All */}
                {sessions.length > 0 && (
                    <div className="p-3 border-t border-slate-100 dark:border-slate-700">
                        <button
                            onClick={handleDeleteAll}
                            className="w-full flex items-center justify-center gap-1.5 text-xs text-red-500 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-900/20 py-2 rounded-xl transition-colors font-medium"
                        >
                            <Trash2 className="w-3.5 h-3.5" />
                            Clear All History
                        </button>
                    </div>
                )}
            </div>

            {/* ── Right: Chat Panel ──────────────────────────────────────────── */}
            <div className="flex-1 flex flex-col bg-white dark:bg-slate-800 rounded-2xl shadow-sm border border-slate-100 dark:border-slate-700 overflow-hidden">
                {/* Header */}
                <div className="px-5 py-4 border-b border-slate-100 dark:border-slate-700 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center shadow-md">
                            <span className="text-white text-lg">🤖</span>
                        </div>
                        <div>
                            <h3 className="font-bold text-slate-800 dark:text-slate-100 text-sm">Symptom Chatbot</h3>
                            <div className="flex items-center gap-1.5">
                                <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                                <span className="text-xs text-green-600 dark:text-green-400 font-medium">AI Agent Online</span>
                            </div>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        <div className="flex items-center gap-2 px-3 py-1 bg-blue-50 dark:bg-blue-900/20 rounded-full">
                            <span className="text-[10px] text-blue-600 dark:text-blue-400 font-semibold">Gemini AI · Medical RAG</span>
                        </div>
                        <button
                            onClick={startNewChat}
                            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-50 dark:bg-slate-700 text-slate-600 dark:text-slate-300 hover:bg-blue-50 dark:hover:bg-blue-900/20 hover:text-blue-600 dark:hover:text-blue-400 rounded-xl transition-colors text-xs font-semibold"
                        >
                            <Plus className="w-3.5 h-3.5" />
                            New Chat
                        </button>
                    </div>
                </div>

                {/* Messages */}
                <div className="flex-1 overflow-y-auto p-4 space-y-4">
                    {/* Error Banner */}
                    {error && (
                        <div className="flex items-center gap-2 px-4 py-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl text-red-700 dark:text-red-400 text-xs">
                            <AlertCircle className="w-4 h-4 shrink-0" />
                            {error}
                            <button
                                onClick={() => setError('')}
                                className="ml-auto text-red-400 hover:text-red-600 dark:hover:text-red-300"
                            >
                                ×
                            </button>
                        </div>
                    )}

                    {messages.map(msg => (
                        <div
                            key={msg.id}
                            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} items-end gap-2`}
                        >
                            {/* Bot Avatar */}
                            {msg.role === 'assistant' && (
                                <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center shrink-0 shadow">
                                    <span className="text-xs">🤖</span>
                                </div>
                            )}

                            {/* Bubble */}
                            <div
                                className={`max-w-[75%] px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-sm group/msg relative ${
                                    msg.role === 'user'
                                        ? 'bg-blue-600 text-white rounded-br-sm'
                                        : 'bg-slate-50 dark:bg-slate-700/50 border border-slate-100 dark:border-slate-600 text-slate-700 dark:text-slate-200 rounded-bl-sm'
                                }`}
                            >
                                {msg.role === 'assistant' ? (
                                    <MarkdownRenderer content={msg.content} />
                                ) : (
                                    msg.content
                                )}

                                {/* Footer: timestamp + actions */}
                                <div
                                    className={`text-[10px] mt-1.5 flex items-center justify-between gap-3 ${
                                        msg.role === 'user' ? 'text-blue-200' : 'text-slate-400 dark:text-slate-500'
                                    }`}
                                >
                                    <span>{msg.timestamp}</span>
                                    <div className="opacity-0 group-hover/msg:opacity-100 transition-opacity flex gap-2">
                                        <button
                                            onClick={() => handleCopy(msg.content, msg.id)}
                                            className="hover:text-white transition-colors"
                                            title="Copy"
                                        >
                                            {copiedId === msg.id ? (
                                                <Check className="w-3 h-3" />
                                            ) : (
                                                <Copy className="w-3 h-3" />
                                            )}
                                        </button>
                                        {msg.role === 'user' && (
                                            <button
                                                onClick={() => handleEdit(msg.content)}
                                                className="hover:text-white transition-colors"
                                                title="Edit & resend"
                                            >
                                                <Edit2 className="w-3 h-3" />
                                            </button>
                                        )}
                                    </div>
                                </div>
                            </div>

                            {/* User Avatar */}
                            {msg.role === 'user' && (
                                <div className="w-8 h-8 bg-gradient-to-br from-slate-400 to-slate-600 rounded-full flex items-center justify-center shrink-0 text-white text-xs font-bold">
                                    {(user?.name || 'U')[0].toUpperCase()}
                                </div>
                            )}
                        </div>
                    ))}

                    {/* Loading Indicator */}
                    {loading && (
                        <div className="flex justify-start items-end gap-2">
                            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center shrink-0 shadow">
                                <span className="text-xs">🤖</span>
                            </div>
                            <div className="bg-slate-50 dark:bg-slate-700/50 border border-slate-100 dark:border-slate-600 px-4 py-3 rounded-2xl rounded-bl-sm shadow-sm">
                                <div className="flex items-center gap-1.5">
                                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                                    <span className="text-xs text-slate-500 dark:text-slate-400 ml-1">Analyzing…</span>
                                </div>
                            </div>
                        </div>
                    )}

                    <div ref={bottomRef} />
                </div>

                {/* Attached File Pill */}
                {attachedFile && (
                    <div className="px-4 pb-0 pt-2">
                        <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-700 rounded-lg text-xs text-blue-700 dark:text-blue-300">
                            <Paperclip className="w-3 h-3" />
                            {attachedFile.name}
                            <button
                                onClick={() => setAttachedFile(null)}
                                className="ml-1 text-blue-400 hover:text-blue-700 dark:hover:text-blue-200"
                            >
                                ×
                            </button>
                        </div>
                    </div>
                )}

                {/* Input Area */}
                <div className="p-4 border-t border-slate-100 dark:border-slate-700">
                    <div className="flex items-center gap-2 px-4 py-3 bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600 rounded-2xl focus-within:border-blue-400 focus-within:ring-2 focus-within:ring-blue-500/10 transition-all">
                        {/* Hidden file inputs */}
                        <input
                            type="file"
                            ref={fileRef}
                            className="hidden"
                            onChange={e => setAttachedFile(e.target.files?.[0] || null)}
                        />
                        <input
                            type="file"
                            ref={imageRef}
                            accept="image/*"
                            className="hidden"
                            onChange={e => setAttachedFile(e.target.files?.[0] || null)}
                        />

                        <button
                            onClick={() => fileRef.current?.click()}
                            className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                            title="Attach file"
                        >
                            <Paperclip className="w-4 h-4" />
                        </button>
                        <button
                            onClick={() => imageRef.current?.click()}
                            className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors"
                            title="Attach image"
                        >
                            <ImageIcon className="w-4 h-4" />
                        </button>

                        <input
                            type="text"
                            value={input}
                            onChange={e => setInput(e.target.value)}
                            onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                            placeholder="Ask your medical question…"
                            className="flex-1 bg-transparent outline-none text-sm text-slate-700 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-500"
                        />

                        <button
                            onClick={sendMessage}
                            disabled={loading || (!input.trim() && !attachedFile)}
                            className="p-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white rounded-xl transition-all disabled:cursor-not-allowed shadow-sm shadow-blue-500/20"
                        >
                            {loading ? (
                                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                            ) : (
                                <Send className="w-4 h-4" />
                            )}
                        </button>
                    </div>
                    <p className="text-center text-[11px] text-slate-400 dark:text-slate-500 mt-2">
                        AI can make mistakes. Always consult healthcare professionals for medical advice.
                    </p>
                </div>
            </div>
        </div>
    );
};

export default Chat;

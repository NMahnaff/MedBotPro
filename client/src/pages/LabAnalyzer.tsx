import { useState, useRef, useEffect } from 'react';
import { UploadCloud, FileText, CheckCircle, Activity, Heart, ArrowRight, X, Clock, Trash2, ChevronRight } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import MarkdownRenderer from '../components/MarkdownRenderer';

interface PastReport {
    id: string;
    filename: string;
    analyzed_at: string;
    title: string;
    summary?: string;
}

const LabAnalyzer = () => {
    const navigate = useNavigate();
    const { user } = useAuth();

    const [isUploading, setIsUploading] = useState(false);
    const [reportData, setReportData] = useState<null | any>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [error, setError] = useState('');
    const fileInputRef = useRef<HTMLInputElement>(null);

    // Past reports history
    const [pastReports, setPastReports] = useState<PastReport[]>([]);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [activeReportId, setActiveReportId] = useState<string | null>(null);

    // ── Fetch History ──────────────────────────────────────────────────────────
    useEffect(() => {
        fetchHistory();
    }, [user]);

    const fetchHistory = async () => {
        if (!user?.email) return;
        setHistoryLoading(true);
        try {
            const res = await api.get(`/lab/history?userEmail=${encodeURIComponent(user.email)}`);
            setPastReports(res.data.reports || []);
        } catch {
            // silently ignore — history is non-critical
        } finally {
            setHistoryLoading(false);
        }
    };

    // ── File Select / Drop ─────────────────────────────────────────────────────
    const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files?.[0]) {
            setSelectedFile(e.target.files[0]);
            setReportData(null);
            setError('');
            setActiveReportId(null);
        }
    };

    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file) {
            setSelectedFile(file);
            setReportData(null);
            setError('');
            setActiveReportId(null);
        }
    };

    // ── Upload & Analyze ───────────────────────────────────────────────────────
    const handleUpload = async () => {
        if (!selectedFile) { setError('Please select a file first.'); return; }
        setIsUploading(true);
        setError('');
        try {
            const formData = new FormData();
            formData.append('file', selectedFile);
            if (user?.email) formData.append('userEmail', user.email);
            if (user?.patientId) formData.append('patientId', user.patientId);

            const response = await api.post('/lab/analyze', formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
                timeout: 120000, // 2 min — vision AI can be slow
            });

            setReportData(response.data.data);
            fetchHistory(); // Refresh sidebar
        } catch (err: any) {
            const status = err?.response?.status;
            const msg =
                err?.response?.data?.error ||
                (status === 422
                    ? 'Could not extract text from the file. Please ensure the image is clear and well-lit, or try uploading a PDF version.'
                    : 'Could not connect to the backend. Ensure the Python server is running.');
            setError(msg);
        } finally {
            setIsUploading(false);
        }
    };

    // ── Load Past Report ───────────────────────────────────────────────────────
    const loadPastReport = async (report: PastReport) => {
        if (activeReportId === report.id) return;
        setActiveReportId(report.id);
        setSelectedFile(null);
        setError('');
        setIsUploading(true);
        try {
            // Fetch the full analysis from the server
            const res = await api.get(`/lab/report/${report.id}`);
            setReportData(res.data.data);
        } catch {
            // Fallback to summary view if full fetch fails
            setReportData({
                title: report.title || report.filename,
                date: report.analyzed_at,
                summary: report.summary || 'Previous analysis — upload the file again to re-analyze.',
                insights: [],
            });
        } finally {
            setIsUploading(false);
        }
    };

    // ── Ask in Chat ────────────────────────────────────────────────────────────
    const askInChat = () => {
        if (reportData) {
            sessionStorage.setItem(
                'medbot_lab_context',
                JSON.stringify({
                    title: reportData.title,
                    summary: reportData.summary,
                })
            );
        }
        navigate('/chat');
    };

    return (
        <div className="flex gap-4 h-full">
            {/* ── Left Sidebar: History ────────────────────────────────────── */}
            <div className="w-56 shrink-0 flex flex-col bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm overflow-hidden">
                <div className="p-4 border-b border-slate-100 dark:border-slate-700">
                    <h2 className="font-bold text-slate-800 dark:text-slate-100 text-sm flex items-center gap-2">
                        <Clock className="w-4 h-4 text-blue-500" />
                        Past Reports
                    </h2>
                </div>
                <div className="flex-1 overflow-y-auto p-2 space-y-1">
                    {historyLoading ? (
                        <div className="flex items-center justify-center py-6">
                            <div className="w-4 h-4 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
                        </div>
                    ) : pastReports.length === 0 ? (
                        <div className="text-center py-8 px-3">
                            <FileText className="w-8 h-8 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
                            <p className="text-xs text-slate-400 dark:text-slate-500">No past reports yet.</p>
                            <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Upload one to get started!</p>
                        </div>
                    ) : (
                        pastReports.map(report => (
                            <div
                                key={report.id}
                                onClick={() => loadPastReport(report)}
                                className={`group p-2.5 rounded-xl cursor-pointer transition-all ${
                                    activeReportId === report.id
                                        ? 'bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800'
                                        : 'hover:bg-slate-50 dark:hover:bg-slate-700/50'
                                }`}
                            >
                                <div className="flex items-start gap-1.5">
                                    {activeReportId === report.id && (
                                        <ChevronRight className="w-3 h-3 text-blue-500 mt-0.5 shrink-0" />
                                    )}
                                    <div className="min-w-0">
                                        <p className={`text-xs font-medium truncate ${
                                            activeReportId === report.id
                                                ? 'text-blue-700 dark:text-blue-300'
                                                : 'text-slate-700 dark:text-slate-200'
                                        }`}>
                                            {report.title || report.filename}
                                        </p>
                                        <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
                                            {report.analyzed_at?.slice(0, 10) || ''}
                                        </p>
                                    </div>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* ── Main Content ─────────────────────────────────────────────── */}
            <div className="flex-1 space-y-6">
                <div className="mb-2">
                    <h1 className="text-3xl font-bold text-slate-800 dark:text-slate-100 flex items-center gap-3">
                        <FileText className="w-8 h-8 text-blue-600" />
                        Lab Report Analyzer
                    </h1>
                    <p className="text-slate-500 dark:text-slate-400 mt-2">
                        Upload your PDF lab reports to get clear, plain-English summaries powered by Gemini AI.
                    </p>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* Upload Zone */}
                    <div className="flex flex-col gap-4">
                        <div
                            onClick={() => fileInputRef.current?.click()}
                            onDrop={handleDrop}
                            onDragOver={e => e.preventDefault()}
                            className={`w-full aspect-video rounded-3xl border-2 border-dashed transition-colors flex flex-col items-center justify-center cursor-pointer relative overflow-hidden ${
                                selectedFile
                                    ? 'border-blue-400 bg-blue-50/60 dark:bg-blue-900/10'
                                    : 'border-blue-300 bg-blue-50/50 dark:bg-slate-700/30 hover:bg-blue-50 dark:hover:bg-slate-700/50'
                            }`}
                        >
                            <input
                                type="file"
                                ref={fileInputRef}
                                onChange={handleFileSelect}
                                accept=".pdf,.jpg,.jpeg,.png"
                                className="hidden"
                            />
                            {isUploading ? (
                                <div className="flex flex-col items-center">
                                    <div className="w-16 h-16 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mb-4" />
                                    <p className="font-semibold text-blue-700 dark:text-blue-300">Analyzing with Gemini AI…</p>
                                    <p className="text-sm text-blue-500 dark:text-blue-400 mt-1">Extracting medical parameters</p>
                                </div>
                            ) : selectedFile ? (
                                <div className="flex flex-col items-center text-center px-6">
                                    <div className="w-16 h-16 bg-blue-100 dark:bg-blue-900/30 rounded-full flex items-center justify-center mb-4">
                                        <FileText className="w-8 h-8 text-blue-600" />
                                    </div>
                                    <p className="font-bold text-slate-700 dark:text-slate-200 text-lg truncate max-w-xs">{selectedFile.name}</p>
                                    <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
                                        {(selectedFile.size / 1024).toFixed(1)} KB — click to change
                                    </p>
                                    <button
                                        type="button"
                                        onClick={e => { e.stopPropagation(); setSelectedFile(null); }}
                                        className="mt-2 text-red-400 hover:text-red-600 flex items-center gap-1 text-sm"
                                    >
                                        <X className="w-4 h-4" /> Remove
                                    </button>
                                </div>
                            ) : (
                                <>
                                    <div className="w-20 h-20 bg-white dark:bg-slate-700 rounded-full flex items-center justify-center mb-5 shadow-sm">
                                        <UploadCloud className="w-10 h-10 text-blue-500" />
                                    </div>
                                    <h3 className="text-xl font-bold text-slate-700 dark:text-slate-200">Click or Drag & Drop</h3>
                                    <p className="text-slate-500 dark:text-slate-400 mt-2 text-center max-w-xs text-sm">
                                        Supports PDF, JPG, and PNG files up to 10 MB.
                                    </p>
                                </>
                            )}
                        </div>

                        {error && (
                            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-xl px-4 py-3 text-sm">
                                {error}
                            </div>
                        )}

                        <button
                            onClick={handleUpload}
                            disabled={!selectedFile || isUploading}
                            className="w-full py-3.5 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl shadow-lg shadow-blue-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {isUploading ? (
                                <>
                                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                    Analyzing…
                                </>
                            ) : (
                                <>
                                    <UploadCloud className="w-5 h-5" />
                                    Analyze Report
                                </>
                            )}
                        </button>
                    </div>

                    {/* Results Area */}
                    <div className="bg-white/80 dark:bg-slate-800 backdrop-blur-xl border border-white/50 dark:border-slate-700 rounded-3xl p-8 shadow-xl flex flex-col relative min-h-[400px]">
                        {!reportData ? (
                            <div className="flex-1 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500">
                                <Activity className="w-16 h-16 mb-4 opacity-50" />
                                <p className="font-medium text-lg">Waiting for report upload…</p>
                                <p className="text-sm mt-2 text-center max-w-xs">
                                    Your simplified AI summary will appear here after analysis.
                                </p>
                            </div>
                        ) : (
                            <div className="flex flex-col h-full">
                                <div className="flex items-start justify-between mb-5 pb-5 border-b border-slate-100 dark:border-slate-700">
                                    <div>
                                        <h3 className="text-xl font-bold text-slate-800 dark:text-slate-100">{reportData.title}</h3>
                                        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Analyzed on {reportData.date}</p>
                                        {reportData.summary && (
                                            <div className="mt-2">
                                                <MarkdownRenderer content={reportData.summary} className="text-sm text-slate-600 dark:text-slate-300" />
                                            </div>
                                        )}
                                    </div>
                                    <div className="bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider flex items-center gap-1 shrink-0">
                                        <CheckCircle className="w-4 h-4" /> Verified
                                    </div>
                                </div>

                                {reportData.insights && reportData.insights.length > 0 && (
                                    <div className="space-y-3 flex-1 overflow-y-auto">
                                        <h4 className="font-semibold text-slate-700 dark:text-slate-200 flex items-center gap-2">
                                            <Heart className="w-4 h-4 text-rose-500" /> Key Insights
                                        </h4>
                                        {reportData.insights.map((item: any, idx: number) => (
                                            <div key={idx} className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-700/50 border border-slate-100 dark:border-slate-600 hover:shadow-md transition-shadow">
                                                <div className="flex justify-between items-start mb-1.5 gap-2">
                                                    <span className="font-bold text-slate-800 dark:text-slate-100 text-sm">{item.name}</span>
                                                    <span className={`px-2.5 py-0.5 rounded-lg text-xs font-bold shrink-0 ${
                                                        item.status === 'Normal'
                                                            ? 'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400'
                                                            : item.status === 'High' || item.status === 'Critical'
                                                            ? 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
                                                            : item.status === 'Low'
                                                            ? 'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400'
                                                            : 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400'
                                                    }`}>
                                                        {item.value} — {item.status}
                                                    </span>
                                                </div>
                                                {item.reference && (
                                                    <p className="text-[11px] text-slate-400 dark:text-slate-500 mb-1">Reference: {item.reference}</p>
                                                )}
                                                <p className="text-sm text-slate-600 dark:text-slate-300">{item.msg}</p>
                                            </div>
                                        ))}
                                    </div>
                                )}

                                {reportData.recommendations && (
                                    <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-xl border border-blue-100 dark:border-blue-800">
                                        <p className="text-xs font-semibold text-blue-700 dark:text-blue-400 mb-1">Recommendations</p>
                                        <p className="text-xs text-slate-600 dark:text-slate-300">{reportData.recommendations}</p>
                                    </div>
                                )}

                                <button
                                    onClick={askInChat}
                                    className="mt-5 w-full py-3 text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20 hover:bg-blue-100 dark:hover:bg-blue-900/30 font-semibold rounded-xl flex items-center justify-center gap-2 transition-colors text-sm"
                                >
                                    Ask follow-up questions in Chat <ArrowRight className="w-4 h-4" />
                                </button>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default LabAnalyzer;

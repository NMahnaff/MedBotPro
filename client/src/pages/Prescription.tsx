import { useState, useRef, useEffect } from 'react';
import { Camera, ScanLine, Clock, UploadCloud, X, AlertTriangle, ArrowRight, ChevronRight, FileText } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import MarkdownRenderer from '../components/MarkdownRenderer';

interface PastPrescription {
    id: string;
    filename: string;
    analyzed_at: string;
    patient_name?: string;
    doctor_name?: string;
    raw_text?: string;
}

const PrescriptionReader = () => {
    const navigate = useNavigate();
    const { user } = useAuth();

    const [isScanning, setIsScanning] = useState(false);
    const [scanResult, setScanResult] = useState<null | any>(null);
    const [activeTab, setActiveTab] = useState<'camera' | 'upload'>('upload');
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [preview, setPreview] = useState<string | null>(null);
    const [error, setError] = useState('');
    const fileInputRef = useRef<HTMLInputElement>(null);

    // Past prescriptions history
    const [pastPrescriptions, setPastPrescriptions] = useState<PastPrescription[]>([]);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [activePrescId, setActivePrescId] = useState<string | null>(null);

    // ── Fetch History ──────────────────────────────────────────────────────────
    useEffect(() => {
        fetchHistory();
    }, [user]);

    const fetchHistory = async () => {
        if (!user?.email) return;
        setHistoryLoading(true);
        try {
            const res = await api.get(`/prescription/history?userEmail=${encodeURIComponent(user.email)}`);
            setPastPrescriptions(res.data.prescriptions || []);
        } catch {
            // silently ignore
        } finally {
            setHistoryLoading(false);
        }
    };

    // ── File Select / Drop ─────────────────────────────────────────────────────
    const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files?.[0]) {
            const file = e.target.files[0];
            setSelectedFile(file);
            setScanResult(null);
            setError('');
            setActivePrescId(null);
            const reader = new FileReader();
            reader.onload = ev => setPreview(ev.target?.result as string);
            reader.readAsDataURL(file);
        }
    };

    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        const file = e.dataTransfer.files[0];
        if (file) {
            setSelectedFile(file);
            setScanResult(null);
            setError('');
            setActivePrescId(null);
            const reader = new FileReader();
            reader.onload = ev => setPreview(ev.target?.result as string);
            reader.readAsDataURL(file);
        }
    };

    // ── Scan & Digitize ────────────────────────────────────────────────────────
    const handleScan = async () => {
        if (!selectedFile) {
            setError('Please select or upload a prescription image first.');
            return;
        }
        setIsScanning(true);
        setError('');
        try {
            const formData = new FormData();
            formData.append('file', selectedFile);
            if (user?.email) formData.append('userEmail', user.email);
            if (user?.patientId) formData.append('patientId', user.patientId);

            const response = await api.post('/prescription/digitize', formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });

            setScanResult(response.data);
            fetchHistory(); // Refresh sidebar
        } catch (err: any) {
            const msg =
                err?.response?.data?.error ||
                'Could not connect to the backend server.';
            setError(msg);
        } finally {
            setIsScanning(false);
        }
    };

    // ── Load Past Prescription ─────────────────────────────────────────────────
    const loadPastPrescription = (p: PastPrescription) => {
        setActivePrescId(p.id);
        setSelectedFile(null);
        setPreview(null);
        setError('');
        setScanResult({
            raw_text: p.raw_text || 'Previous prescription — upload the image again to re-analyze.',
            reminders: [],
            patient_name: p.patient_name,
            doctor_name: p.doctor_name,
        });
    };

    // ── Ask in Chat ────────────────────────────────────────────────────────────
    const askInChat = () => {
        if (scanResult) {
            sessionStorage.setItem(
                'medbot_prescription_context',
                JSON.stringify({
                    raw_text: scanResult.raw_text,
                    reminders: scanResult.reminders,
                })
            );
        }
        navigate('/chat');
    };

    // ── Confirm & Add to Dashboard ─────────────────────────────────────────────
    const confirmAndAdd = async () => {
        if (!scanResult) return;
        try {
            // Store a note in session and navigate home
            sessionStorage.setItem('medbot_prescription_added', '1');
            navigate('/');
        } catch {
            // ignore
        }
    };

    return (
        <div className="flex gap-4 h-full">
            {/* ── Left Sidebar: History ────────────────────────────────────── */}
            <div className="w-56 shrink-0 flex flex-col bg-white dark:bg-slate-800 rounded-2xl border border-slate-100 dark:border-slate-700 shadow-sm overflow-hidden">
                <div className="p-4 border-b border-slate-100 dark:border-slate-700">
                    <h2 className="font-bold text-slate-800 dark:text-slate-100 text-sm flex items-center gap-2">
                        <Clock className="w-4 h-4 text-indigo-500" />
                        Past Prescriptions
                    </h2>
                </div>
                <div className="flex-1 overflow-y-auto p-2 space-y-1">
                    {historyLoading ? (
                        <div className="flex items-center justify-center py-6">
                            <div className="w-4 h-4 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
                        </div>
                    ) : pastPrescriptions.length === 0 ? (
                        <div className="text-center py-8 px-3">
                            <FileText className="w-8 h-8 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
                            <p className="text-xs text-slate-400 dark:text-slate-500">No past prescriptions yet.</p>
                            <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">Upload one to get started!</p>
                        </div>
                    ) : (
                        pastPrescriptions.map(p => (
                            <div
                                key={p.id}
                                onClick={() => loadPastPrescription(p)}
                                className={`group p-2.5 rounded-xl cursor-pointer transition-all ${
                                    activePrescId === p.id
                                        ? 'bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-800'
                                        : 'hover:bg-slate-50 dark:hover:bg-slate-700/50'
                                }`}
                            >
                                <div className="flex items-start gap-1.5">
                                    {activePrescId === p.id && (
                                        <ChevronRight className="w-3 h-3 text-indigo-500 mt-0.5 shrink-0" />
                                    )}
                                    <div className="min-w-0">
                                        <p className={`text-xs font-medium truncate ${
                                            activePrescId === p.id
                                                ? 'text-indigo-700 dark:text-indigo-300'
                                                : 'text-slate-700 dark:text-slate-200'
                                        }`}>
                                            {p.doctor_name ? `Dr. ${p.doctor_name}` : p.filename}
                                        </p>
                                        <p className="text-[10px] text-slate-400 dark:text-slate-500 mt-0.5">
                                            {p.analyzed_at?.slice(0, 10) || ''}
                                        </p>
                                    </div>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            </div>

            {/* ── Main Content ─────────────────────────────────────────────── */}
            <div className="flex-1 space-y-6 max-w-4xl">
                <div className="text-center mb-4">
                    <div className="w-16 h-16 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl mx-auto flex items-center justify-center shadow-xl shadow-purple-500/30 mb-4">
                        <ScanLine className="w-8 h-8 text-white" />
                    </div>
                    <h1 className="text-3xl font-bold text-slate-800 dark:text-slate-100">Prescription Digitization</h1>
                    <p className="text-slate-500 dark:text-slate-400 mt-2 max-w-lg mx-auto">
                        Upload your doctor's handwritten prescription. Gemini Vision AI will decode the handwriting and extract medication details.
                    </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Upload / Camera Section */}
                    <div className="bg-white/60 dark:bg-slate-800 backdrop-blur-md rounded-3xl border border-white/50 dark:border-slate-700 shadow-xl overflow-hidden flex flex-col">
                        {/* Tabs */}
                        <div className="flex bg-slate-100/60 dark:bg-slate-700/50 p-2 m-3 mb-0 rounded-2xl gap-2">
                            <button
                                onClick={() => setActiveTab('camera')}
                                className={`flex-1 py-2.5 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-colors ${
                                    activeTab === 'camera'
                                        ? 'bg-white dark:bg-slate-700 shadow-sm text-indigo-600 dark:text-indigo-400'
                                        : 'text-slate-500 dark:text-slate-400 hover:bg-slate-200/50 dark:hover:bg-slate-600/50'
                                }`}
                            >
                                <Camera className="w-4 h-4" /> Camera
                            </button>
                            <button
                                onClick={() => setActiveTab('upload')}
                                className={`flex-1 py-2.5 rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-colors ${
                                    activeTab === 'upload'
                                        ? 'bg-white dark:bg-slate-700 shadow-sm text-indigo-600 dark:text-indigo-400'
                                        : 'text-slate-500 dark:text-slate-400 hover:bg-slate-200/50 dark:hover:bg-slate-600/50'
                                }`}
                            >
                                <UploadCloud className="w-4 h-4" /> Upload
                            </button>
                        </div>

                        {/* Content */}
                        <div className="flex-1 p-4 flex flex-col gap-3">
                            {activeTab === 'upload' ? (
                                <div
                                    onClick={() => fileInputRef.current?.click()}
                                    onDrop={handleDrop}
                                    onDragOver={e => e.preventDefault()}
                                    className="flex-1 min-h-[220px] flex items-center justify-center border-2 border-dashed border-indigo-200 dark:border-indigo-700 rounded-2xl cursor-pointer hover:bg-indigo-50/50 dark:hover:bg-indigo-900/10 hover:border-indigo-400 dark:hover:border-indigo-500 transition-all relative overflow-hidden"
                                >
                                    <input
                                        type="file"
                                        ref={fileInputRef}
                                        onChange={handleFileSelect}
                                        accept="image/*,.pdf"
                                        className="hidden"
                                    />
                                    {preview ? (
                                        <div className="relative w-full h-full">
                                            <img src={preview} alt="Preview" className="w-full h-48 object-contain rounded-xl" />
                                            <button
                                                onClick={e => { e.stopPropagation(); setSelectedFile(null); setPreview(null); }}
                                                className="absolute top-2 right-2 bg-white dark:bg-slate-700 rounded-full p-1 shadow text-red-400 hover:text-red-600"
                                            >
                                                <X className="w-4 h-4" />
                                            </button>
                                        </div>
                                    ) : (
                                        <div className="flex flex-col items-center text-center px-4">
                                            <UploadCloud className="w-10 h-10 text-indigo-400 mb-3" />
                                            <p className="font-bold text-slate-700 dark:text-slate-200">Upload Prescription</p>
                                            <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Drag & drop or click to browse</p>
                                            <p className="text-slate-400 dark:text-slate-500 text-xs mt-1">JPG, PNG, PDF accepted</p>
                                        </div>
                                    )}
                                </div>
                            ) : (
                                <div className="flex-1 min-h-[220px] flex items-center justify-center bg-slate-100 dark:bg-slate-700/50 rounded-2xl">
                                    <div className="flex flex-col items-center text-slate-400 dark:text-slate-500 text-center px-4">
                                        <Camera className="w-10 h-10 mb-3 opacity-50" />
                                        <p className="font-medium text-sm">Camera access requires a device with a camera.</p>
                                        <p className="text-xs mt-1">Switch to Upload tab to select a photo.</p>
                                    </div>
                                </div>
                            )}

                            {error && (
                                <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-xl px-3 py-2 text-sm flex items-center gap-2">
                                    <AlertTriangle className="w-4 h-4 shrink-0" />
                                    {error}
                                </div>
                            )}

                            <button
                                onClick={handleScan}
                                disabled={isScanning || !selectedFile}
                                className="w-full py-3 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white font-bold rounded-xl shadow-lg shadow-indigo-500/25 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                            >
                                {isScanning ? (
                                    <>
                                        <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                        Scanning…
                                    </>
                                ) : (
                                    <>
                                        <ScanLine className="w-5 h-5" />
                                        Scan & Digitize
                                    </>
                                )}
                            </button>
                        </div>
                    </div>

                    {/* Results Section */}
                    <div className="bg-white dark:bg-slate-800 rounded-3xl border border-slate-100 dark:border-slate-700 shadow-xl p-6 flex flex-col min-h-[400px]">
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-100 mb-5 flex items-center gap-2">
                            <Clock className="w-5 h-5 text-indigo-500" />
                            Extracted Details
                        </h3>

                        {!scanResult ? (
                            <div className="flex-1 border-2 border-dashed border-slate-200 dark:border-slate-600 rounded-2xl flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 gap-2">
                                <ScanLine className="w-10 h-10 opacity-30" />
                                <p className="text-sm">No prescription scanned yet.</p>
                            </div>
                        ) : (
                            <div className="flex flex-col flex-1 gap-3">
                                {scanResult.warnings && (
                                    <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 text-amber-700 dark:text-amber-400 rounded-xl px-4 py-3 text-sm flex items-start gap-2">
                                        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                                        <span>{scanResult.warnings}</span>
                                    </div>
                                )}

                                {/* Medication Reminders */}
                                {scanResult.reminders && scanResult.reminders.length > 0 && (
                                    <div className="flex-1 overflow-y-auto space-y-3">
                                        {scanResult.reminders.map((item: any, idx: number) => (
                                            <div key={idx} className="p-4 bg-indigo-50 dark:bg-indigo-900/20 rounded-2xl border border-indigo-100/60 dark:border-indigo-800">
                                                <div className="flex items-center gap-3 mb-2">
                                                    <span className="text-2xl">{item.icon || '💊'}</span>
                                                    <div>
                                                        <h4 className="font-bold text-indigo-900 dark:text-indigo-200 text-sm">{item.med}</h4>
                                                        {item.frequency && (
                                                            <p className="text-xs text-indigo-500 dark:text-indigo-400">
                                                                {item.frequency} · {item.duration}
                                                            </p>
                                                        )}
                                                    </div>
                                                </div>
                                                <p className="text-sm text-indigo-700 dark:text-indigo-300 pl-10">{item.instruction}</p>
                                            </div>
                                        ))}
                                    </div>
                                )}

                                {/* Raw Extracted Text */}
                                {scanResult.raw_text && (
                                    <div className="mt-2">
                                        <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 mb-2">
                                            📄 Extracted Text:
                                        </p>
                                        <div className="bg-slate-50 dark:bg-slate-700/50 rounded-xl p-3 text-slate-700 dark:text-slate-200 max-h-36 overflow-y-auto border border-slate-100 dark:border-slate-600">
                                            <MarkdownRenderer content={scanResult.raw_text} />
                                        </div>
                                    </div>
                                )}

                                {/* Actions */}
                                <div className="flex gap-2 mt-2">
                                    <button
                                        onClick={confirmAndAdd}
                                        className="flex-1 py-2.5 border-2 border-dashed border-indigo-200 dark:border-indigo-700 text-indigo-600 dark:text-indigo-400 font-bold rounded-xl flex items-center justify-center gap-2 hover:bg-indigo-50 dark:hover:bg-indigo-900/20 transition-colors text-sm"
                                    >
                                        ✓ Added to Dashboard
                                    </button>
                                    <button
                                        onClick={askInChat}
                                        className="flex-1 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-bold rounded-xl flex items-center justify-center gap-2 transition-colors text-sm shadow-lg shadow-indigo-500/20"
                                    >
                                        Ask in Chat <ArrowRight className="w-4 h-4" />
                                    </button>
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default PrescriptionReader;

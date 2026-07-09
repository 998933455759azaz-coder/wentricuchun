import React, { useState, useEffect } from "react";
import { 
  Terminal, Shield, UserCheck, Users, Key, FileText, Brain, 
  Download, Play, CheckCircle, AlertTriangle, Cpu, Copy, 
  Plus, Lock, Unlock, Settings, Activity, FileCode, ExternalLink, RefreshCw
} from "lucide-react";
import { motion, AnimatePresence } from "motion/react";

// Types for the Web Simulator
interface InviteCode {
  code: string;
  role: string;
  used: boolean;
  usedBy?: string;
  usedAt?: string;
}

interface Resident {
  id: string;
  fullName: string;
  username: string;
  email: string;
  role: string;
  rating: number;
  status: string;
  portfolio: string;
  avatarUrl: string;
  isAnonymous: boolean;
  warnings: number;
}

interface FileMeta {
  name: string;
  desc: string;
}

export default function App() {
  const [activeTab, setActiveTab] = useState<"overview" | "code" | "ai" | "deploy">("overview");
  const [systemStatus, setSystemStatus] = useState<any>({
    status: "online",
    bot_engine: "Aiogram v3 (Python 3.11+)",
    userbot_engine: "Telethon (Python)",
    db_file_status: "Created & Connected",
    gemini_key_configured: true,
    system_group_id: "-1001234567890",
  });

  const [files, setFiles] = useState<FileMeta[]>([]);
  const [selectedFile, setSelectedFile] = useState<string>("bot.py");
  const [fileContent, setFileContent] = useState<string>("");
  const [isLoadingFile, setIsLoadingFile] = useState<boolean>(false);
  const [copiedFile, setCopiedFile] = useState<boolean>(false);
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null);

  // Simulated Code state
  const [simulatedCodes, setSimulatedCodes] = useState<InviteCode[]>([]);
  const [newCodeName, setNewCodeName] = useState("");
  const [newCodeRole, setNewCodeRole] = useState("Resident");

  // Simulated Residents state
  const [simulatedResidents, setSimulatedResidents] = useState<Resident[]>([]);
  const [newResId, setNewResId] = useState("");
  const [newResName, setNewResName] = useState("");
  const [newResEmail, setNewResEmail] = useState("");
  const [newResRole, setNewResRole] = useState("Resident");
  const [newResBio, setNewResBio] = useState("");

  // AI Analysis State
  const [aiReport, setAiReport] = useState<string>("");
  const [isAnalyzing, setIsAnalyzing] = useState<boolean>(false);
  const [sampleLogs, setSampleLogs] = useState<string>(
    `[2026-07-07T08:01:00] Jasurbek (@jasur_admin): Shaxzoda loyihaning bot.py qismini tugatdingizmi?\n` +
    `[2026-07-07T08:01:45] Shaxzoda (@shax_dev): Ha, Jasurbek aka, SQLite bazasiga ulanish va /reward buyruqlari to'liq ishladi.\n` +
    `[2026-07-07T08:02:15] Mehmon (ID: 88776655): Hammaga salom, bu guruhga qanday kirdim men? Menga kran kerak edi...\n` +
    `[2026-07-07T08:02:20] WCEMS_Bot: ⚠️ DIQQAT! NORESIDENT HARAKATI! Mehmon (ID: 88776655) tizimda tasdiqlanmagan. Xabar o'chirildi.\n` +
    `[2026-07-07T08:03:00] Jasurbek (@jasur_admin): /warn 88776655 Guruhga ruxsatsiz kirish va reklama qilish.\n` +
    `[2026-07-07T08:04:10] Dilshodbek (@Dilshod_Owner): Barakalla jamoa! Ishlar yaxshi ketyapti. Bugun haftalik KPI PDF hisobotni yuklaymiz.`
  );

  // Employee appraisal KPI state
  const [selectedResidentForKpi, setSelectedResidentForKpi] = useState<Resident | null>(null);
  const [kpiReport, setKpiReport] = useState<string>("");
  const [isKpiLoading, setIsKpiLoading] = useState<boolean>(false);

  // Load Status, Files, Codes, Residents
  const fetchStatus = async () => {
    try {
      const res = await fetch("/api/status");
      const data = await res.json();
      setSystemStatus(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchFiles = async () => {
    try {
      const res = await fetch("/api/files");
      const data = await res.json();
      setFiles(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchCodes = async () => {
    try {
      const res = await fetch("/api/codes");
      const data = await res.json();
      setSimulatedCodes(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchResidents = async () => {
    try {
      const res = await fetch("/api/residents");
      const data = await res.json();
      setSimulatedResidents(data);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchFileContent = async (name: string) => {
    setIsLoadingFile(true);
    try {
      const res = await fetch(`/api/files/${name}`);
      const data = await res.json();
      if (data.content) {
        setFileContent(data.content);
      } else {
        setFileContent("Fayl o'qishda xatolik.");
      }
    } catch (e) {
      setFileContent("Fayl yuklashda server xatosi.");
    } finally {
      setIsLoadingFile(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    fetchFiles();
    fetchCodes();
    fetchResidents();
  }, []);

  useEffect(() => {
    if (selectedFile) {
      fetchFileContent(selectedFile);
    }
  }, [selectedFile]);

  // Handle generating simulated invite codes
  const handleGenerateCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const codePattern = newCodeName ? newCodeName.toUpperCase() : `WENTRIC-DEV-${Math.floor(100 + Math.random() * 900)}`;
    try {
      const res = await fetch("/api/codes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: codePattern, role: newCodeRole }),
      });
      const data = await res.json();
      if (res.ok) {
        setSimulatedCodes([data, ...simulatedCodes]);
        setNewCodeName("");
      } else {
        alert(data.error);
      }
    } catch (err) {
      alert("Xatolik yuz berdi");
    }
  };

  // Handle registering simulated residents
  const handleRegisterResident = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newResId || !newResName || !newResEmail) {
      alert("Iltimos, barcha majburiy maydonlarni to'ldiring!");
      return;
    }

    try {
      const res = await fetch("/api/residents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: newResId,
          fullName: newResName,
          email: newResEmail,
          role: newResRole,
          portfolio: newResBio,
          username: newResName.toLowerCase().replace(" ", "_"),
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setSimulatedResidents([...simulatedResidents, data]);
        setNewResId("");
        setNewResName("");
        setNewResEmail("");
        setNewResBio("");
        // Flag the corresponding code as used
        const codeToUpdate = `WENTRIC-${newResRole.toUpperCase()}-${newResId.substring(0, 3)}`;
        setSimulatedCodes(prev => prev.map(c => c.code === codeToUpdate ? { ...c, used: true, usedBy: newResName, usedAt: new Date().toISOString() } : c));
      } else {
        alert(data.error);
      }
    } catch (err) {
      alert("Xatolik yuz berdi");
    }
  };

  // Execute Gemini AI Chat Analysis via backend proxy
  const handleAnalyzeChat = async () => {
    setIsAnalyzing(true);
    setAiReport("");
    try {
      const res = await fetch("/api/gemini/analyze-chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ logs: sampleLogs }),
      });
      const data = await res.json();
      if (res.ok) {
        setAiReport(data.report);
      } else {
        setAiReport(`⚠️ Xato: ${data.error}`);
      }
    } catch (err) {
      setAiReport("⚠️ Server bilan ulanishda xatolik yuz berdi!");
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Execute Gemini KPI Performance Evaluation via backend proxy
  const handleEvaluateKpi = async (resObj: Resident) => {
    setSelectedResidentForKpi(resObj);
    setIsKpiLoading(true);
    setKpiReport("");
    try {
      const res = await fetch("/api/gemini/evaluate-kpi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ resident: resObj }),
      });
      const data = await res.json();
      if (res.ok) {
        setKpiReport(data.evaluation);
      } else {
        setKpiReport(`⚠️ Xato: ${data.error}`);
      }
    } catch (err) {
      setKpiReport("⚠️ Serverga ulanib bo'lmadi!");
    } finally {
      setIsKpiLoading(false);
    }
  };

  const getBadgeColor = (rating: number) => {
    if (rating >= 80) return "bg-emerald-500/10 text-emerald-400 border-emerald-500/20";
    if (rating >= 50) return "bg-amber-500/10 text-amber-400 border-amber-500/20";
    if (rating >= 25) return "bg-slate-300/10 text-slate-300 border-slate-300/20";
    if (rating >= 10) return "bg-orange-500/10 text-orange-400 border-orange-500/20";
    return "bg-rose-500/10 text-rose-400 border-rose-500/20";
  };

  const getMilestoneName = (rating: number) => {
    if (rating >= 80) return "Emerald (Zumrad) 🟢";
    if (rating >= 50) return "Gold (Oltin) 🟡";
    if (rating >= 25) return "Silver (Kumush) ⚪";
    if (rating >= 10) return "Iron (Temir) 🟤";
    return "Novice (Boshlang'ich) 🔴";
  };

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedCmd(id);
    setTimeout(() => setCopiedCmd(null), 2000);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-indigo-500 selection:text-white">
      {/* 1. Header Banner */}
      <header className="border-b border-slate-900 bg-slate-950/80 backdrop-blur sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-indigo-600 rounded-xl shadow-lg shadow-indigo-600/20 ring-1 ring-indigo-400/20">
              <Shield className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                WCEMS v1.0
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                  Production-Ready
                </span>
              </h1>
              <p className="text-xs text-slate-400">Wentric Corporation Employee Management System</p>
            </div>
          </div>
          <nav className="flex items-center gap-1.5 p-1 bg-slate-900 rounded-lg border border-slate-800/80">
            <button
              onClick={() => setActiveTab("overview")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "overview" 
                  ? "bg-indigo-600 text-white shadow-sm" 
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              🖥️ Boshqaruv & Roster
            </button>
            <button
              onClick={() => setActiveTab("code")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "code" 
                  ? "bg-indigo-600 text-white shadow-sm" 
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              📂 Python Kodlar
            </button>
            <button
              onClick={() => setActiveTab("ai")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "ai" 
                  ? "bg-indigo-600 text-white shadow-sm" 
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              🤖 AI Chat Tahlili
            </button>
            <button
              onClick={() => setActiveTab("deploy")}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "deploy" 
                  ? "bg-indigo-600 text-white shadow-sm" 
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              🚀 Linux Deployment
            </button>
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        <AnimatePresence mode="wait">
          {/* TAB 1: OVERVIEW & SIMULATED ROSTER */}
          {activeTab === "overview" && (
            <motion.div
              key="overview"
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.2 }}
              className="space-y-8"
            >
              {/* Health Grid */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-slate-900/40 border border-slate-900 rounded-xl p-4 flex items-center gap-4">
                  <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-lg">
                    <Activity className="h-5 w-5" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-medium">Telegram Bot</span>
                    <span className="text-sm font-semibold text-white">Aiogram v3 (Active)</span>
                  </div>
                </div>

                <div className="bg-slate-900/40 border border-slate-900 rounded-xl p-4 flex items-center gap-4">
                  <div className="p-3 bg-indigo-500/10 text-indigo-400 rounded-lg">
                    <Users className="h-5 w-5" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-medium">Userbot Auditor</span>
                    <span className="text-sm font-semibold text-white">Telethon (Active)</span>
                  </div>
                </div>

                <div className="bg-slate-900/40 border border-slate-900 rounded-xl p-4 flex items-center gap-4">
                  <div className="p-3 bg-sky-500/10 text-sky-400 rounded-lg">
                    <Cpu className="h-5 w-5" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-medium">SQLite DB File</span>
                    <span className="text-sm font-semibold text-white">{systemStatus.db_file_status}</span>
                  </div>
                </div>

                <div className="bg-slate-900/40 border border-slate-900 rounded-xl p-4 flex items-center gap-4">
                  <div className="p-3 bg-amber-500/10 text-amber-400 rounded-lg">
                    <Brain className="h-5 w-5" />
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase tracking-wider block font-medium">Gemini AI Client</span>
                    <span className="text-sm font-semibold text-white">
                      {systemStatus.gemini_key_configured ? "Ulandi (Models 3.5)" : "Key topilmadi"}
                    </span>
                  </div>
                </div>
              </div>

              {/* Grid split */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Codes & Registration Column */}
                <div className="lg:col-span-1 space-y-6">
                  {/* Create Invite Code */}
                  <div className="bg-slate-900/50 border border-slate-900 rounded-2xl p-5 space-y-4">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <Key className="h-4 w-4 text-indigo-400" />
                      Yangi Taklif Kodi Yaratish
                    </h3>
                    <p className="text-xs text-slate-400">
                      Taklif kodlari (Resident Code) yangi xodimlarning ro'yxatdan o'tishi va tizimdagi rollarini belgilash uchun xizmat qiladi.
                    </p>
                    <form onSubmit={handleGenerateCode} className="space-y-3">
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Maxsus Kod (Ixtiyoriy)</label>
                        <input
                          type="text"
                          value={newCodeName}
                          onChange={(e) => setNewCodeName(e.target.value)}
                          placeholder="WENTRIC-DEV-999"
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Ajratiladigan Rol</label>
                        <select
                          value={newCodeRole}
                          onChange={(e) => setNewCodeRole(e.target.value)}
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                        >
                          <option value="Resident">Resident (Xodim)</option>
                          <option value="Admin">Admin (Boshqaruvchi)</option>
                          <option value="Owner">Owner (Loyiha Egasi)</option>
                        </select>
                      </div>
                      <button
                        type="submit"
                        className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs py-2 rounded-lg transition flex items-center justify-center gap-1.5"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        Taklif Kodini Chiqarish
                      </button>
                    </form>
                  </div>

                  {/* Simulated Codes List */}
                  <div className="bg-slate-900/50 border border-slate-900 rounded-2xl p-5 space-y-4">
                    <h3 className="text-xs font-semibold uppercase text-slate-400 tracking-wider">
                      Mavjud Taklif Kodlari
                    </h3>
                    <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                      {simulatedCodes.map((c) => (
                        <div key={c.code} className="bg-slate-950 border border-slate-900 rounded-lg p-2.5 flex items-center justify-between text-xs">
                          <div>
                            <span className="font-mono font-semibold text-indigo-300 block">{c.code}</span>
                            <span className="text-[10px] text-slate-500">Rol: {c.role}</span>
                          </div>
                          <div>
                            {c.used ? (
                              <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
                                Ishlatilgan ({c.usedBy})
                              </span>
                            ) : (
                              <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                Aktiv
                              </span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Roster Column */}
                <div className="lg:col-span-2 space-y-6">
                  {/* Register Simulated Resident */}
                  <div className="bg-slate-900/50 border border-slate-900 rounded-2xl p-5 space-y-4">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <UserCheck className="h-4 w-4 text-emerald-400" />
                      Rezident Simulyatori (Ro'yxatga olish)
                    </h3>
                    <p className="text-xs text-slate-400">
                      Ushbu forma bot orqali rezidentlik onboarding jarayonini SQLite-ga simulyatsiya qiladi.
                    </p>
                    <form onSubmit={handleRegisterResident} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Telegram ID</label>
                        <input
                          type="text"
                          required
                          value={newResId}
                          onChange={(e) => setNewResId(e.target.value)}
                          placeholder="88447733"
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">To'liq F.I.Sh</label>
                        <input
                          type="text"
                          required
                          value={newResName}
                          onChange={(e) => setNewResName(e.target.value)}
                          placeholder="Azizbek Karimov"
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Korporativ E-mail</label>
                        <input
                          type="email"
                          required
                          value={newResEmail}
                          onChange={(e) => setNewResEmail(e.target.value)}
                          placeholder="aziz@wentric.com"
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Lavozim</label>
                        <select
                          value={newResRole}
                          onChange={(e) => setNewResRole(e.target.value)}
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                        >
                          <option value="Resident">Resident (Xodim)</option>
                          <option value="Admin">Admin (Boshqaruvchi)</option>
                          <option value="Owner">Owner (Loyiha Egasi)</option>
                        </select>
                      </div>
                      <div className="md:col-span-2">
                        <label className="text-[10px] uppercase font-semibold text-slate-400 block mb-1">Portfolio & Bio</label>
                        <textarea
                          value={newResBio}
                          onChange={(e) => setNewResBio(e.target.value)}
                          placeholder="Dasturlash sohasidagi 3 yillik tajribasi, korporativ loyihalar..."
                          rows={2}
                          className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <div className="md:col-span-2">
                        <button
                          type="submit"
                          className="w-full bg-emerald-600 hover:bg-emerald-500 text-white font-medium text-xs py-2 rounded-lg transition"
                        >
                          Xodimni Ro'yxatdan O'tkazish
                        </button>
                      </div>
                    </form>
                  </div>

                  {/* Residents Table */}
                  <div className="bg-slate-900/50 border border-slate-900 rounded-2xl p-5 space-y-4">
                    <h3 className="text-sm font-semibold text-white flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <Users className="h-4 w-4 text-sky-400" />
                        Korporatsiya Xodimlari (Roster)
                      </span>
                      <span className="text-xs text-slate-400 font-normal">
                        Jami: {simulatedResidents.length} xodim
                      </span>
                    </h3>
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs text-left text-slate-300">
                        <thead className="bg-slate-950 text-[10px] uppercase text-slate-400 border-b border-slate-900">
                          <tr>
                            <th className="px-3 py-2.5 font-semibold">Xodim</th>
                            <th className="px-3 py-2.5 font-semibold">Guruh Roli</th>
                            <th className="px-3 py-2.5 font-semibold">Obro' & Unvon</th>
                            <th className="px-3 py-2.5 font-semibold">Intizom</th>
                            <th className="px-3 py-2.5 font-semibold text-right">KPI Tahlili</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-900">
                          {simulatedResidents.map((r) => (
                            <tr key={r.id} className="hover:bg-slate-900/30 transition">
                              <td className="px-3 py-3 flex items-center gap-2.5">
                                <img
                                  src={r.avatarUrl}
                                  alt={r.fullName}
                                  referrerPolicy="no-referrer"
                                  className="w-8 h-8 rounded-full border border-slate-800 object-cover"
                                />
                                <div>
                                  <span className="font-semibold text-white block">
                                    {r.fullName}
                                    {r.isAnonymous && (
                                      <span className="ml-1.5 text-[9px] bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 px-1 py-0.5 rounded">
                                        ANON
                                      </span>
                                    )}
                                  </span>
                                  <span className="text-[10px] text-slate-500 block">@{r.username}</span>
                                </div>
                              </td>
                              <td className="px-3 py-3 font-medium text-indigo-300">{r.role}</td>
                              <td className="px-3 py-3">
                                <span className={`inline-block text-[10px] px-2 py-0.5 rounded-full border ${getBadgeColor(r.rating)}`}>
                                  {r.rating} ball | {getMilestoneName(r.rating).split(" ")[0]}
                                </span>
                              </td>
                              <td className="px-3 py-3">
                                {r.warnings > 0 ? (
                                  <span className="text-rose-400 font-medium flex items-center gap-1">
                                    <AlertTriangle className="h-3 w-3 text-rose-500" />
                                    {r.warnings} ogohlantirish
                                  </span>
                                ) : (
                                  <span className="text-emerald-400 font-medium flex items-center gap-1">
                                    <CheckCircle className="h-3 w-3 text-emerald-500" />
                                    Toza
                                  </span>
                                )}
                              </td>
                              <td className="px-3 py-3 text-right">
                                <button
                                  onClick={() => handleEvaluateKpi(r)}
                                  className="bg-indigo-600/10 hover:bg-indigo-600/20 border border-indigo-600/20 text-indigo-400 text-[10px] font-semibold px-2 py-1 rounded-md transition"
                                >
                                  Tahlil qilish
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </div>

              {/* Roster Individual KPI analysis panel overlay/section */}
              {selectedResidentForKpi && (
                <div className="bg-slate-900/80 border border-slate-900 rounded-2xl p-6 space-y-4">
                  <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                    <div className="flex items-center gap-3">
                      <img
                        src={selectedResidentForKpi.avatarUrl}
                        alt="appraisal"
                        referrerPolicy="no-referrer"
                        className="w-10 h-10 rounded-full border border-slate-700"
                      />
                      <div>
                        <h4 className="text-md font-bold text-white">HR AI KPI Dosye: {selectedResidentForKpi.fullName}</h4>
                        <p className="text-xs text-indigo-400">@{selectedResidentForKpi.username} • {selectedResidentForKpi.role}</p>
                      </div>
                    </div>
                    <button
                      onClick={() => setSelectedResidentForKpi(null)}
                      className="text-slate-400 hover:text-slate-200 text-xs"
                    >
                      Yopish [x]
                    </button>
                  </div>
                  {isKpiLoading ? (
                    <div className="flex flex-col items-center justify-center py-12 gap-3">
                      <RefreshCw className="h-8 w-8 text-indigo-500 animate-spin" />
                      <p className="text-xs text-slate-400">Gemini {selectedResidentForKpi.fullName} faoliyati va Bio ma'lumotlarini o'rganmoqda...</p>
                    </div>
                  ) : (
                    <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-4 text-xs leading-relaxed max-h-[400px] overflow-y-auto font-sans text-slate-300">
                      <div className="whitespace-pre-line text-sm">{kpiReport}</div>
                    </div>
                  )}
                </div>
              )}
            </motion.div>
          )}

          {/* TAB 2: CODE EXPLORER */}
          {activeTab === "code" && (
            <motion.div
              key="code"
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.2 }}
              className="grid grid-cols-1 lg:grid-cols-4 gap-8"
            >
              {/* File list */}
              <div className="lg:col-span-1 space-y-3">
                <div className="bg-slate-900/40 border border-slate-900 rounded-xl p-4 space-y-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                    <FileCode className="h-4 w-4 text-indigo-400" />
                    Loyiha Fayllari
                  </h3>
                  <div className="space-y-1">
                    {files.map((f) => (
                      <button
                        key={f.name}
                        onClick={() => setSelectedFile(f.name)}
                        className={`w-full text-left px-3 py-2.5 rounded-lg text-xs font-medium transition flex flex-col gap-0.5 ${
                          selectedFile === f.name
                            ? "bg-indigo-600 text-white"
                            : "bg-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-900/30"
                        }`}
                      >
                        <span className="font-mono font-semibold">{f.name}</span>
                        <span className="text-[10px] opacity-75 truncate">{f.desc}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Code viewer */}
              <div className="lg:col-span-3 space-y-4">
                <div className="bg-slate-900/40 border border-slate-900 rounded-2xl overflow-hidden">
                  <div className="bg-slate-950 border-b border-slate-900 px-5 py-3 flex items-center justify-between">
                    <div className="flex items-center gap-2 font-mono text-xs font-semibold text-white">
                      <FileText className="h-4 w-4 text-indigo-400" />
                      {selectedFile}
                    </div>
                    <button
                      onClick={() => {
                        copyToClipboard(fileContent, "file");
                        setCopiedFile(true);
                        setTimeout(() => setCopiedFile(false), 2000);
                      }}
                      className="text-xs bg-slate-900 border border-slate-800 hover:border-slate-700 px-3 py-1.5 rounded-lg text-slate-300 font-medium transition flex items-center gap-1.5"
                    >
                      <Copy className="h-3.5 w-3.5" />
                      {copiedFile ? "Nusxa olindi!" : "Kodni nusxalash"}
                    </button>
                  </div>
                  <div className="p-4 bg-slate-950/80 overflow-x-auto max-h-[550px]">
                    {isLoadingFile ? (
                      <div className="flex justify-center items-center py-32 text-xs text-slate-500 font-mono">
                        Fayl tarkibi o'qilmoqda...
                      </div>
                    ) : (
                      <pre className="text-xs font-mono text-indigo-200/95 leading-relaxed">
                        <code>{fileContent}</code>
                      </pre>
                    )}
                  </div>
                </div>
              </div>
            </motion.div>
          )}

          {/* TAB 3: GEMINI AI MONITOR SIMULATION */}
          {activeTab === "ai" && (
            <motion.div
              key="ai"
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.2 }}
              className="grid grid-cols-1 lg:grid-cols-2 gap-8"
            >
              {/* Chat Simulation panel */}
              <div className="bg-slate-900/40 border border-slate-900 rounded-2xl p-6 space-y-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Terminal className="h-5 w-5 text-indigo-400" />
                  Telegram Guruh Chat Loglari (Simulyator)
                </h3>
                <p className="text-xs text-slate-400">
                  Ushbu loglar Telegram guruhida xodimlar yozganda bot tomonidan SQLite-ga yozib boriladi. Siz bu yerda istalgan xabarlarni tahrirlab, Gemini AI monitoring hisobotini tekshirib ko'rishingiz mumkin:
                </p>
                <textarea
                  value={sampleLogs}
                  onChange={(e) => setSampleLogs(e.target.value)}
                  rows={12}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-4 font-mono text-xs text-slate-200 focus:outline-none focus:border-indigo-500 leading-relaxed"
                />
                <button
                  onClick={handleAnalyzeChat}
                  disabled={isAnalyzing}
                  className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:bg-indigo-600/50 text-white font-semibold text-xs py-3 rounded-xl transition flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/25"
                >
                  {isAnalyzing ? (
                    <>
                      <RefreshCw className="h-4 w-4 animate-spin" />
                      Gemini loglarni o'rganib chiqmoqda...
                    </>
                  ) : (
                    <>
                      <Brain className="h-4 w-4" />
                      Gemini AI Tahlil Hisoboti Tayyorlash
                    </>
                  )}
                </button>
              </div>

              {/* AI response panel */}
              <div className="bg-slate-900/40 border border-slate-900 rounded-2xl p-6 space-y-4 flex flex-col">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Brain className="h-5 w-5 text-emerald-400" />
                  Bosh AI Tahlilchisi Hisoboti (Uzbek)
                </h3>
                <div className="flex-1 bg-slate-950 border border-slate-800 rounded-xl p-4 min-h-[300px] overflow-y-auto leading-relaxed text-xs">
                  {aiReport ? (
                    <div className="whitespace-pre-line text-slate-300 font-sans text-sm">
                      {aiReport}
                    </div>
                  ) : (
                    <div className="h-full flex flex-col justify-center items-center text-slate-600 text-center gap-2 py-24">
                      <Brain className="h-8 w-8 opacity-40" />
                      <p>Hozircha tahlil hisoboti tayyor emas. Chap tarafdan xabarlarni yozib, tahlil tugmasini bosing.</p>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          )}

          {/* TAB 4: DEPLOYMENT GUIDE */}
          {activeTab === "deploy" && (
            <motion.div
              key="deploy"
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.2 }}
              className="space-y-6"
            >
              <div className="bg-slate-900/40 border border-slate-900 rounded-2xl p-6 space-y-4">
                <h2 className="text-lg font-bold text-white flex items-center gap-2">
                  <Cpu className="h-5 w-5 text-indigo-400" />
                  Linux Ubuntu 24.04 LTS Serverda ishga tushirish (Deploy)
                </h2>
                <p className="text-xs text-slate-400">
                  Wentric Corporation Employee Management System (WCEMS) telegram tizimini real vps/vds serverga muvaffaqiyatli, xavfsiz va to'liq o'rnatish uchun quyidagi qat'iy ko'rsatmalarni bajaring. Biz yaratgan interaktiv <code className="text-indigo-400 font-mono">setup.sh</code> skripti barcha jarayonlarni avtomatlashtiradi.
                </p>

                {/* Steps */}
                <div className="space-y-6 pt-4">
                  <div className="bg-slate-950 border border-slate-900 rounded-xl p-4 space-y-2">
                    <span className="text-[10px] uppercase font-bold text-indigo-400 block tracking-widest">1-qadam: Papka yaratish va kodlarni yuklash</span>
                    <p className="text-xs text-slate-300">
                      Serveringizda loyiha uchun maxsus papka yarating va barcha fayllarni (<code className="text-sky-300">bot.py, database.py, userbot.py, gemini_analyzer.py, pdf_generator.py, setup.sh, requirements.txt</code>) shu papkaga joylang.
                    </p>
                    <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-xs">
                      <span className="text-slate-300">mkdir -p /opt/wentric-bot && cd /opt/wentric-bot</span>
                      <button
                        onClick={() => copyToClipboard("mkdir -p /opt/wentric-bot && cd /opt/wentric-bot", "step1")}
                        className="text-[10px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-2 py-1 rounded transition"
                      >
                        {copiedCmd === "step1" ? "Nusxalandi!" : "Nusxalash"}
                      </button>
                    </div>
                  </div>

                  <div className="bg-slate-950 border border-slate-900 rounded-xl p-4 space-y-2">
                    <span className="text-[10px] uppercase font-bold text-indigo-400 block tracking-widest">2-qadam: setup.sh skriptiga ruxsat berish</span>
                    <p className="text-xs text-slate-300">
                      Yuklangan o'rnatish skriptini Linuxda ishga tushiriluvchi qilib belgilang.
                    </p>
                    <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-xs">
                      <span className="text-slate-300">chmod +x setup.sh</span>
                      <button
                        onClick={() => copyToClipboard("chmod +x setup.sh", "step2")}
                        className="text-[10px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-2 py-1 rounded transition"
                      >
                        {copiedCmd === "step2" ? "Nusxalandi!" : "Nusxalash"}
                      </button>
                    </div>
                  </div>

                  <div className="bg-slate-950 border border-slate-900 rounded-xl p-4 space-y-2">
                    <span className="text-[10px] uppercase font-bold text-indigo-400 block tracking-widest">3-qadam: Interaktiv skriptni ishga tushirish</span>
                    <p className="text-xs text-slate-300">
                      Skriptni sudo orqali ishga tushiring. U sizdan interaktiv tarzda <code className="text-sky-300">BOT_TOKEN, OWNER_ID, API_ID, API_HASH, SYSTEM_GROUP_ID, GEMINI_API_KEY</code> larni so'raydi, <code className="text-sky-300">.env</code> ni yaratadi, python virtual muhitini sozlaydi va systemd xizmatini ro'yxatdan o'tkazadi.
                    </p>
                    <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-xs">
                      <span className="text-slate-300">sudo ./setup.sh</span>
                      <button
                        onClick={() => copyToClipboard("sudo ./setup.sh", "step3")}
                        className="text-[10px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-2 py-1 rounded transition"
                      >
                        {copiedCmd === "step3" ? "Nusxalandi!" : "Nusxalash"}
                      </button>
                    </div>
                  </div>

                  <div className="bg-slate-950 border border-slate-900 rounded-xl p-4 space-y-2">
                    <span className="text-[10px] uppercase font-bold text-indigo-400 block tracking-widest">4-qadam: Userbot auth jarayoni (Muhim)</span>
                    <p className="text-xs text-slate-300">
                      Userbot (Telethon) birinchi marta ishlaganda sizdan telefon raqami va tasdiqlash kodini so'raydi. Buning uchun tizim xizmatiga ulanishdan oldin uni bir marta qo'lda ishga tushiring, kodni kiriting (sessiyani yaratadi), so'ngra xizmatga topshiring:
                    </p>
                    <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-xs">
                      <span className="text-slate-300">./venv/bin/python userbot.py</span>
                      <button
                        onClick={() => copyToClipboard("./venv/bin/python userbot.py", "step4")}
                        className="text-[10px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-2 py-1 rounded transition"
                      >
                        {copiedCmd === "step4" ? "Nusxalandi!" : "Nusxalash"}
                      </button>
                    </div>
                  </div>

                  <div className="bg-slate-950 border border-slate-900 rounded-xl p-4 space-y-2">
                    <span className="text-[10px] uppercase font-bold text-indigo-400 block tracking-widest">5-qadam: Ishga tushgan xizmatlarni monitoring qilish</span>
                    <p className="text-xs text-slate-300">
                      Xizmatlar fonda xatolarsiz ishlayotganini va telegram drayverlari loglarini kuzatish uchun journalctl dan foydalaning:
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-[11px]">
                        <span className="text-slate-300">journalctl -u wentric-bot.service -f</span>
                        <button
                          onClick={() => copyToClipboard("journalctl -u wentric-bot.service -f", "step5a")}
                          className="text-[9px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-1.5 py-0.5 rounded transition"
                        >
                          {copiedCmd === "step5a" ? "OK!" : "Copy"}
                        </button>
                      </div>
                      <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800/80 flex items-center justify-between font-mono text-[11px]">
                        <span className="text-slate-300">journalctl -u wentric-userbot.service -f</span>
                        <button
                          onClick={() => copyToClipboard("journalctl -u wentric-userbot.service -f", "step5b")}
                          className="text-[9px] bg-slate-950 hover:bg-slate-800 text-slate-400 border border-slate-800 px-1.5 py-0.5 rounded transition"
                        >
                          {copiedCmd === "step5b" ? "OK!" : "Copy"}
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="border-t border-slate-900/60 bg-slate-950 py-8 text-center text-xs text-slate-500">
        <p>© 2026 Wentric Corporation. All rights reserved. Designed for elite employee auditing.</p>
      </footer>
    </div>
  );
}

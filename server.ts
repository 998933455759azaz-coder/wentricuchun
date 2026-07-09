import express from "express";
import path from "path";
import fs from "fs";
import { GoogleGenAI } from "@google/genai";
import { createServer as createViteServer } from "vite";
import dotenv from "dotenv";

dotenv.config();

const app = express();
const PORT = 3000;

app.use(express.json());

// Safe initialization of Google GenAI SDK (prevents crashes if key is missing)
let ai: GoogleGenAI | null = null;
const getGeminiClient = (): GoogleGenAI => {
  if (!ai) {
    const key = process.env.GEMINI_API_KEY;
    if (!key) {
      throw new Error("GEMINI_API_KEY environment variable is missing!");
    }
    ai = new GoogleGenAI({
      apiKey: key,
      httpOptions: {
        headers: {
          "User-Agent": "aistudio-build",
        },
      },
    });
  }
  return ai;
};

// --- SIMULATED DATA STORE FOR WEB DEMO ---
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

const SIMULATED_CODES: InviteCode[] = [
  { code: "WENTRIC-DEV-999", role: "Resident", used: false },
  { code: "WENTRIC-ADMIN-111", role: "Admin", used: true, usedBy: "Jasurbek", usedAt: "2026-07-06T14:20:00" },
  { code: "WENTRIC-QA-333", role: "Resident", used: false },
  { code: "WENTRIC-EXEC-777", role: "Admin", used: false },
  { code: "WENTRIC-OWNER-000", role: "Owner", used: true, usedBy: "Owner_Dev", usedAt: "2026-07-05T09:00:00" },
];

const SIMULATED_RESIDENTS: Resident[] = [
  {
    id: "987654321",
    fullName: "Dilshodbek Wentric",
    username: "Dilshod_Owner",
    email: "dilshod@wentric.com",
    role: "Owner",
    rating: 120,
    status: "Fully Verified",
    portfolio: "Wentric Corporation Bosh Direktori va WCEMS loyiha asoschisi. Python va AI bo'yicha 10 yillik tajriba.",
    avatarUrl: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?q=80&w=200&auto=format&fit=crop",
    isAnonymous: false,
    warnings: 0,
  },
  {
    id: "555123456",
    fullName: "Jasurbek Olimov",
    username: "jasur_admin",
    email: "jasur@wentric.com",
    role: "Admin",
    rating: 45,
    status: "Fully Verified",
    portfolio: "Senior Backend Engineer. Bot tizimlari va korporativ xavfsizlik admini.",
    avatarUrl: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?q=80&w=200&auto=format&fit=crop",
    isAnonymous: false,
    warnings: 0,
  },
  {
    id: "111222333",
    fullName: "Shaxzoda Aliyeva",
    username: "shax_dev",
    email: "shaxzoda@wentric.com",
    role: "Resident",
    rating: 15,
    status: "Fully Verified",
    portfolio: "Fullstack Python dasturchi. Aiogram v3 bo'yicha mutaxassis.",
    avatarUrl: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?q=80&w=200&auto=format&fit=crop",
    isAnonymous: true,
    warnings: 1,
  },
];

// --- API ENDPOINTS ---

// 1. Tizim Statusi
app.get("/api/status", (req, res) => {
  const sqliteExists = fs.existsSync(path.join(process.cwd(), "wentric_corp.db"));
  res.json({
    status: "online",
    bot_engine: "Aiogram v3 (Python 3.11+)",
    userbot_engine: "Telethon (Python)",
    db_file_status: sqliteExists ? "Created & Connected" : "Will initialize on startup",
    gemini_key_configured: !!process.env.GEMINI_API_KEY,
    system_group_id: process.env.SYSTEM_GROUP_ID || "-1001234567890",
  });
});

// 2. Loyiha fayllari ro'yxati
app.get("/api/files", (req, res) => {
  const targetFiles = [
    { name: "bot.py", desc: "Asosiy Telegram Bot (Aiogram v3) va barcha buyruq handlerlari" },
    { name: "database.py", desc: "SQLite3 ma'lumotlar bazasi logic layer, CRUD va backup funksiyalari" },
    { name: "userbot.py", desc: "Telethon Userbot fon rejimidagi guruh a'zolari auditi drayveri" },
    { name: "gemini_analyzer.py", desc: "Google GenAI SDK va gemini-3.5-flash orqali chat tahlili xizmati" },
    { name: "pdf_generator.py", desc: "ReportLab orqali professional haftalik korporativ KPI hisoboti PDF drayveri" },
    { name: "setup.sh", desc: "Linux (Ubuntu 24.04 LTS) interaktiv o'rnatish va Systemd registratori" },
    { name: "requirements.txt", desc: "Loyiha ishlashi uchun barcha kerakli Python kutubxonalari" },
    { name: ".env.example", desc: "Konfiguratsiya parametrlari andozasi" },
  ];

  res.json(targetFiles);
});

// 3. Alohida fayl matnini olish
app.get("/api/files/:filename", (req, res) => {
  const filename = req.params.filename;
  const safePath = path.join(process.cwd(), filename);
  
  // Xavfsizlik uchun faqat joriy papkadagi belgilangan fayllarni beramiz
  const allowed = [
    "bot.py",
    "database.py",
    "userbot.py",
    "gemini_analyzer.py",
    "pdf_generator.py",
    "setup.sh",
    "requirements.txt",
    ".env.example"
  ];

  if (!allowed.includes(filename)) {
    return res.status(403).json({ error: "Faylni o'qish taqiqlangan!" });
  }

  if (!fs.existsSync(safePath)) {
    return res.status(404).json({ error: "Fayl topilmadi!" });
  }

  const content = fs.readFileSync(safePath, "utf-8");
  res.json({ filename, content });
});

// 4. Invite Codes olish va yaratish (Simulyatsiya uchun)
app.get("/api/codes", (req, res) => {
  res.json(SIMULATED_CODES);
});

app.post("/api/codes", (req, res) => {
  const { code, role } = req.body;
  if (!code || !role) {
    return res.status(400).json({ error: "Kod va rol kiritilishi shart!" });
  }

  const newCode: InviteCode = {
    code: code.toUpperCase(),
    role,
    used: false,
  };
  SIMULATED_CODES.unshift(newCode);
  res.json(newCode);
});

// 5. Residents olish va yaratish (Simulyatsiya uchun)
app.get("/api/residents", (req, res) => {
  res.json(SIMULATED_RESIDENTS);
});

app.post("/api/residents", (req, res) => {
  const { id, fullName, username, email, role, portfolio, avatarUrl } = req.body;
  
  if (!id || !fullName || !email) {
    return res.status(400).json({ error: "Barcha majburiy maydonlarni to'ldiring!" });
  }

  const newResident: Resident = {
    id,
    fullName,
    username: username || "user_" + id,
    email,
    role: role || "Resident",
    rating: 0,
    status: "Fully Verified",
    portfolio: portfolio || "Tavsif berilmagan.",
    avatarUrl: avatarUrl || "https://images.unsplash.com/photo-1534528741775-53994a69daeb?q=80&w=200&auto=format&fit=crop",
    isAnonymous: false,
    warnings: 0,
  };

  SIMULATED_RESIDENTS.push(newResident);
  res.json(newResident);
});

// 6. Gemini proxy orqali real AI chat tahlili va xodim baholash
app.post("/api/gemini/analyze-chat", async (req, res) => {
  try {
    const { logs } = req.body;
    if (!logs) {
      return res.status(400).json({ error: "Tahlil qilish uchun loglar taqdim etilmadi!" });
    }

    const client = getGeminiClient();
    const systemInstruction = "Siz Wentric Corporation kompaniyasining Bosh AI Tahlilchisisiz. Kompaniya rahbariyati uchun Telegram yozishmalaridan batafsil va o'ta professional tahliliy hisobot tayyorlaysiz.";
    
    const response = await client.models.generateContent({
      model: "gemini-3.5-flash",
      contents: `
Tahlil qilish uchun guruh xabarlari loglari:
${logs}

Ushbu xabarlarni chuqur tahlil qiling va kompaniya rahbariyati uchun o'zbek tilida batafsil "CHAT MONITORING VA INTELLEKTUAL TAHLIL HISOBOTI"ni tayyorlang. Hisobot quyidagi tarkibiy qismlardan iborat bo'lishi shart:
1. 📊 CHAT FAOLIYATI VA ASOSIY MAVZULAR: (muhokama bo'lgan muhim savollar yoki muammolar)
2. 🧠 JAMOAVIY SENTIMENT: (xodimlarning psixologik va korporativ kayfiyati)
3. 🏆 ENG FAOL ISHTIROKCHILAR (username orqali)
4. ⚠️ QOIDALAR BUZILIShI VA ETIKA (haqorat, maxfiy ma'lumotlar xavfi)
5. 💡 RAHBARIYAT UCHUN REKOMENDATSIYALAR

Hisobot uslubi rasmiy, korporativ va mukammal o'zbek tilida bo'lsin.
`,
      config: {
        systemInstruction,
        temperature: 0.7,
      },
    });

    res.json({ report: response.text });
  } catch (error: any) {
    console.error("Gemini proxy xatosi:", error);
    res.status(500).json({ error: error.message || "Gemini API chaqiruvida xatolik yuz berdi!" });
  }
});

app.post("/api/gemini/evaluate-kpi", async (req, res) => {
  try {
    const { resident } = req.body;
    if (!resident) {
      return res.status(400).json({ error: "Baholash uchun xodim ma'lumoti yetarli emas!" });
    }

    const client = getGeminiClient();
    const response = await client.models.generateContent({
      model: "gemini-3.5-flash",
      contents: `
Xodim ma'lumotlari:
- To'liq ismi: ${resident.fullName}
- Username: @${resident.username}
- Roli: ${resident.role}
- Email: ${resident.email}
- Bio/Portfolio: ${resident.portfolio}
- Obro' reytingi: ${resident.rating} ball
- Ogohlantirishlar soni: ${resident.warnings} marta

Ushbu xodimning faoliyatini tahlil qiling:
1. Uning kuchli va zaif tomonlarini bio va reytingiga qarab baholang.
2. Unga 100% lik shkalada KPI foizi bering (Masalan: 88% - A'lo, yoki 40% - Qoniqarsiz deb sabablari bilan).
3. Unga va boshqaruvchilarga lavozim o'sishi va ish samaradorligini oshirish bo'yicha professional o'zbek tilida tavsiyalar bering.
`,
      config: {
        temperature: 0.7,
      },
    });

    res.json({ evaluation: response.text });
  } catch (error: any) {
    res.status(500).json({ error: error.message || "Gemini KPI tahlilida xatolik yuz berdi!" });
  }
});

// --- VITE MIDDLEWARE SETUP ---
async function startServer() {
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`Web server running on port ${PORT}`);
  });
}

startServer();

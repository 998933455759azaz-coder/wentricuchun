import os
import json
from datetime import datetime

# Google GenAI SDK'dan foydalanish talabi
try:
    from google import genai
    from google.genai import types
    NEW_SDK_AVAILABLE = True
except ImportError:
    try:
        import google.generativeai as genai_legacy
        NEW_SDK_AVAILABLE = False
    except ImportError:
        NEW_SDK_AVAILABLE = False

def get_gemini_client():
    """Gemini mijozini konfiguratsiya qiladi."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    
    if NEW_SDK_AVAILABLE:
        try:
            # Yangi Google GenAI SDK (google-genai) orqali ulanish
            client = genai.Client(api_key=api_key)
            return client
        except Exception as e:
            print(f"Yangi GenAI SDK yuklashda xato: {e}. Legacy SDK ga o'tilmoqda.")
    
    # Legacy google-generativeai API fallback
    if 'genai_legacy' in globals():
        try:
            genai_legacy.configure(api_key=api_key)
            return "LEGACY"
        except Exception as e:
            print(f"Legacy Gemini API konfiguratsiyada xato: {e}")
    return None

def analyze_chat_logs(logs_list):
    """
    Kompaniyaning Telegram guruhidagi oxirgi yozishmalarni tahlil qiladi.
    Tahlil natijalarini professional o'zbek tilida Markdown formatda qaytaradi.
    """
    if not logs_list:
        return "Tahlil qilish uchun hech qanday xabar mavjud emas."

    # Xabarlarni matn formatiga o'tkazish
    formatted_logs = []
    for log in logs_list:
        sender = f"{log.get('full_name')} (@{log.get('username') or 'username_yoq'})"
        msg = log.get('message', '')
        sent_at = log.get('sent_at', '')
        formatted_logs.append(f"[{sent_at}] {sender}: {msg}")
    
    logs_text = "\n".join(formatted_logs)
    
    prompt = f"""
Siz Wentric Corporation kompaniyasining Bosh AI Tahlilchisisiz. Quyida kompaniyaning maxfiylik guruhidan olingan oxirgi Telegram chat loglari keltirilgan:

```
{logs_text}
```

Ushbu xabarlarni chuqur tahlil qiling va kompaniya rahbariyati (Owner & Admins) uchun professional o'zbek tilida batafsil "CHAT MONITORING VA INTELLEKTUAL TAHLIL HISOBOTI"ni tayyorlang. Hisobot quyidagi tarkibiy qismlardan iborat bo'lishi shart:

1. 📊 CHAT FAOLIYATI VA ASOSIY MAVZULAR:
   - Chatda muhokama qilingan eng dolzarb texnik/biznes mavzular nimalardan iborat bo'ldi?
   - Qanday savollar yoki muammolar yuzaga keldi?

2. 🧠 JAMOAVIY SENTIMENT VA MUHIT:
   - Guruhdagi umumiy atmosfera qanday (ijobiy, agressiv, xavotirli, xotirjam)?
   - Xodimlarning motivatsiyasi yoki asabiylashish darajasi haqida xulosalar.

3. 🏆 ENG FAOL ISHTIROKCHILAR (Top 3):
   - Foydali ma'lumot bergan yoki boshqalarga yordam bergan faol xodimlarni username orqali belgilang.

4. ⚠️ XAVFSIZLIK VA ETIKA QOIDALARI BUZILIShLARI (Xavf tahlili):
   - Guruh qoidalarini buzganlar, haqoratomuz so'zlar yoki ruxsatsiz begona shaxslar harakatlari bor-yo'qligi.
   - Maxfiy ma'lumotlar tarqalishi xavfi bormi?

5. 💡 RAHBARIYAT UCHUN REKOMENDATSIYALAR:
   - Kompaniya muhitini va xodimlarning ish faoliyatini yaxshilash bo'yicha rahbariyatga aniq amaliy tavsiyalar.

Hisobot uslubi rasmiy, korporativ va mukammal o'zbek tili adabiy me'yorlariga mos bo'lsin.
"""

    client = get_gemini_client()
    if not client:
        return "Tahlil amalga oshirilmadi: GEMINI_API_KEY o'rnatilmagan yoki kutubxona mos emas."

    try:
        if NEW_SDK_AVAILABLE and isinstance(client, genai.Client):
            # Yangi SDK chaqiruvi
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    system_instruction="Siz Wentric Corporation kompaniyasining Bosh AI Tahlilchisisiz. Faqat tushunarli va chiroyli o'zbek tilida hisobot berasiz."
                )
            )
            return response.text
        else:
            # Legacy SDK chaqiruvi
            model = genai_legacy.GenerativeModel(
                model_name="gemini-1.5-flash",  # Legacy fallback
                system_instruction="Siz Wentric Corporation kompaniyasining Bosh AI Tahlilchisisiz. Faqat tushunarli va chiroyli o'zbek tilida hisobot berasiz."
            )
            response = model.generate_content(prompt)
            return response.text
    except Exception as e:
        return f"AI tahlili vaqtida xatolik yuz berdi: {str(e)}"

def evaluate_resident_kpi(resident_info, warnings_count=0):
    """
    Xodimning umumiy reytingi, bio va ogohlantirishlari bo'yicha uning KPI ko'rsatkichini
    sun'iy intellekt yordamida baholaydi va tavsiyalar tayyorlaydi.
    """
    prompt = f"""
Siz Wentric Corporation kompaniyasining HR va KPI bo'yicha yetakchi AIsiz. Quyidagi xodimning faoliyatini tahlil qilib bering:

- To'liq ismi: {resident_info.get('full_name')}
- Telegram Username: @{resident_info.get('username') or 'username_yoq'}
- Lavozimi/Roli: {resident_info.get('role')}
- Shaxsiy Email: {resident_info.get('email')}
- Tajribasi va Portfolio: {resident_info.get('portfolio')}
- Mavjud obro' reytingi (Karma): {resident_info.get('rating')} ball
- Olgan ogohlantirishlari soni (Disciplinary): {warnings_count} marta

Ushbu xodimning ish sifatini, uning jamoaga keltirayotgan foydasini va intizomini baholang:
1. Xodimning kuchli tomonlarini va potentsialini uning bio ma'lumotlaridan va reytingidan kelib chiqib belgilang.
2. Olgan ogohlantirishlari va reytingini inobatga olib, uning korporativ sodiqligi va intizomini baholang.
3. Unga KPI bahosi bering (Masalan: 95% - A'lo, yoki 45% - Qoniqarsiz deb sabablari bilan).
4. Kompaniyadagi lavozim o'sishi (Career path) bo'yicha unga va rahbariyatga tavsiyalar bering.

Hisobotni chiroyli, professional va tizimli o'zbek tilida qaytaring.
"""

    client = get_gemini_client()
    if not client:
        return "Baholash amalga oshirilmadi: GEMINI_API_KEY o'rnatilmagan."

    try:
        if NEW_SDK_AVAILABLE and isinstance(client, genai.Client):
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                )
            )
            return response.text
        else:
            model = genai_legacy.GenerativeModel(model_name="gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text
    except Exception as e:
        return f"Xodim KPI tahlilida xatolik yuz berdi: {str(e)}"

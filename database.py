import sqlite3
import os
import shutil
from datetime import datetime

DATABASE_FILE = os.getenv("DATABASE_FILE", "wentric_corp.db")

def get_db_connection():
    """Yangi SQLite ulanishini yaratadi va Dict row formatida qaytaradi."""
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Barcha jadvallarni yaratadi va boshlang'ich ma'lumotlarni (seed) yuklaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Residents (Xodimlar) jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS residents (
        telegram_id INTEGER PRIMARY KEY,
        username TEXT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        profile_pic TEXT, -- Telegram rasm file_id si
        portfolio TEXT,   -- Ish tajribasi va bio
        role TEXT NOT NULL DEFAULT 'Resident', -- Owner, Admin, Resident
        rating INTEGER NOT NULL DEFAULT 0,    -- Obro' reytingi (boshida 0)
        status TEXT NOT NULL DEFAULT 'Pending', -- Pending, Fully Verified
        is_anonymous INTEGER NOT NULL DEFAULT 0, -- 1 bo'lsa /anon, faqat ID va unvon ko'rinadi
        registered_at TEXT NOT NULL,
        verified_at TEXT
    )
    """)

    # 2. Taklif Kodlari (Resident Codes) jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS invite_codes (
        code TEXT PRIMARY KEY,
        role_assigned TEXT NOT NULL DEFAULT 'Resident',
        used_by INTEGER,
        used_at TEXT,
        created_at TEXT NOT NULL
    )
    """)

    # 3. Ogohlantirishlar (Warnings) jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS warnings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id INTEGER NOT NULL,
        reason TEXT NOT NULL,
        given_by INTEGER NOT NULL,
        given_at TEXT NOT NULL,
        FOREIGN KEY(telegram_id) REFERENCES residents(telegram_id)
    )
    """)

    # 4. Chat Loglari (AI tahlili uchun) jadvali
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id INTEGER NOT NULL,
        username TEXT,
        full_name TEXT,
        message TEXT NOT NULL,
        sent_at TEXT NOT NULL
    )
    """)

    # 5. Tizim sozlamalari (AI holati va h.k.)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)

    conn.commit()

    # Boshlang'ich taklif kodlarini qo'shish (faqat mavjud bo'lmasa)
    cursor.execute("SELECT COUNT(*) FROM invite_codes")
    if cursor.fetchone()[0] == 0:
        default_codes = [
            ("WENTRIC-DEV-999", "Resident"),
            ("WENTRIC-ADMIN-111", "Admin"),
            ("WENTRIC-QA-333", "Resident"),
            ("WENTRIC-EXEC-777", "Admin"),
            ("WENTRIC-OWNER-000", "Owner")
        ]
        now_str = datetime.now().isoformat()
        for code, role in default_codes:
            cursor.execute(
                "INSERT INTO invite_codes (code, role_assigned, created_at) VALUES (?, ?, ?)",
                (code, role, now_str)
            )
        conn.commit()

    # Tizim sozlamalarini seed qilish
    cursor.execute("SELECT COUNT(*) FROM system_settings WHERE key = 'ai_monitoring'")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO system_settings (key, value) VALUES ('ai_monitoring', 'on')")
        conn.commit()

    conn.close()
    print("SQLite ma'lumotlar bazasi muvaffaqiyatli ishga tushirildi va jadvallar tekshirildi.")

def add_pending_resident(telegram_id, username, full_name, email, profile_pic, portfolio):
    """Xodimni vaqtinchalik ro'yxatga oladi (Fully Verified maqomigacha)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT OR REPLACE INTO residents (telegram_id, username, full_name, email, profile_pic, portfolio, role, status, registered_at)
        VALUES (?, ?, ?, ?, ?, ?, 'Resident', 'Pending', ?)
        """, (telegram_id, username, full_name, email, profile_pic, portfolio, now_str))
        conn.commit()
    finally:
        conn.close()

def get_resident(telegram_id):
    """Telegram ID bo'yicha rezident ma'lumotlarini qaytaradi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM residents WHERE telegram_id = ?", (telegram_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_resident_by_username(username):
    """Username bo'yicha rezident ma'lumotlarini qaytaradi (masalan: @username yoki username)."""
    if username.startswith("@"):
        username = username[1:]
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM residents WHERE LOWER(username) = LOWER(?)", (username,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def get_role_hierarchy(role):
    """Rolning darajasini qaytaradi (Owner=3, Admin=2, Resident=1, Begona=0)."""
    hierarchy = {"Owner": 3, "Admin": 2, "Resident": 1}
    return hierarchy.get(role, 0)

def set_user_role(target_id, role, updater_id):
    """Foydalanuvchining rolini o'zgartiradi (Faqat Owner uchun yoki ierarxiyaga mos ravishda)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE residents SET role = ? WHERE telegram_id = ?", (role, target_id))
        conn.commit()
    finally:
        conn.close()

def verify_resident(telegram_id, code):
    """Rezident kodini tekshiradi, uni band qiladi va rezidentni 'Fully Verified' qiladi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    try:
        # Kodni tekshirish
        cursor.execute("SELECT * FROM invite_codes WHERE code = ?", (code,))
        invite = cursor.fetchone()
        if not invite:
            return False, "Bunday taklif kodi mavjud emas."
        if invite["used_by"] is not None:
            return False, "Ushbu taklif kodi allaqachon ishlatilgan."

        # Kodni band qilish
        cursor.execute("""
        UPDATE invite_codes 
        SET used_by = ?, used_at = ? 
        WHERE code = ?
        """, (telegram_id, now_str, code))

        # Rezidentni tasdiqlash va uning rolini kodga ajratilgan rolga moslashtirish
        assigned_role = invite["role_assigned"]
        cursor.execute("""
        UPDATE residents 
        SET status = 'Fully Verified', role = ?, verified_at = ? 
        WHERE telegram_id = ?
        """, (assigned_role, now_str, telegram_id))

        conn.commit()
        return True, assigned_role
    finally:
        conn.close()

def clear_resident_registration(telegram_id):
    """Chala ro'yxatdan o'tgan foydalanuvchining barcha ma'lumotlarini tozalaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Avval u ishlatgan taklif kodlarini qayta bo'shatish
        cursor.execute("UPDATE invite_codes SET used_by = NULL, used_at = NULL WHERE used_by = ?", (telegram_id,))
        # Keyin rezidentni o'chirish
        cursor.execute("DELETE FROM residents WHERE telegram_id = ?", (telegram_id,))
        conn.commit()
    finally:
        conn.close()

def update_rating(telegram_id, value):
    """Xodimning obro' reytingini yangilaydi (+ yoki - ball)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE residents SET rating = rating + ? WHERE telegram_id = ?", (value, telegram_id))
        conn.commit()
        # Yangi reytingni olib qaytarish
        cursor.execute("SELECT rating FROM residents WHERE telegram_id = ?", (telegram_id,))
        row = cursor.fetchone()
        return row[0] if row else 0
    finally:
        conn.close()

def toggle_anonymity(telegram_id, val):
    """Rezidentning anonimlik holatini o'zgartiradi (0 - ochiq, 1 - yashirin)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE residents SET is_anonymous = ? WHERE telegram_id = ?", (val, telegram_id))
        conn.commit()
    finally:
        conn.close()

def add_warning(telegram_id, reason, given_by):
    """Ogohlantirish beradi va qayd etadi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT INTO warnings (telegram_id, reason, given_by, given_at)
        VALUES (?, ?, ?, ?)
        """, (telegram_id, reason, given_by, now_str))
        conn.commit()
        # Umumiy ogohlantirishlar sonini hisoblash
        cursor.execute("SELECT COUNT(*) FROM warnings WHERE telegram_id = ?", (telegram_id,))
        return cursor.fetchone()[0]
    finally:
        conn.close()

def log_chat_message(telegram_id, username, full_name, message):
    """Guruhda yozilgan xabarni SQLite loglariga saqlaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT INTO chat_logs (telegram_id, username, full_name, message, sent_at)
        VALUES (?, ?, ?, ?, ?)
        """, (telegram_id, username, full_name, message, now_str))
        conn.commit()
    finally:
        conn.close()

def get_chat_logs(limit=300):
    """Gemini AI tahlil qilishi uchun oxirgi xabarlar loglarini qaytaradi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        SELECT * FROM chat_logs 
        ORDER BY id DESC 
        LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        # Biz ularni to'g'ri xronologik tartibda (eski xabardan yangiga) qaytaramiz
        return [dict(row) for row in reversed(rows)]
    finally:
        conn.close()

def clear_chat_logs():
    """Chat loglarini tozalaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.delete("DELETE FROM chat_logs")
        conn.commit()
    except:
        cursor.execute("DELETE FROM chat_logs")
        conn.commit()
    finally:
        conn.close()

def get_system_setting(key, default_value="on"):
    """Tizim sozlamasini oladi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT value FROM system_settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else default_value
    finally:
        conn.close()

def set_system_setting(key, value):
    """Tizim sozlamasini o'zgartiradi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT OR REPLACE INTO system_settings (key, value)
        VALUES (?, ?)
        """, (key, value))
        conn.commit()
    finally:
        conn.close()

def get_all_residents():
    """Barcha tasdiqlangan va pending xodimlarni qaytaradi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM residents ORDER BY role DESC, rating DESC")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def get_business_stats():
    """Kompaniya biznes statistikasini hisoblaydi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Umumiy xodimlar soni
        cursor.execute("SELECT COUNT(*) FROM residents WHERE status = 'Fully Verified'")
        verified_count = cursor.fetchone()[0]

        # Faol xodimlar roli bo'yicha
        cursor.execute("SELECT role, COUNT(*) as cnt FROM residents WHERE status = 'Fully Verified' GROUP BY role")
        role_counts = {row["role"]: row["cnt"] for row in cursor.fetchall()}

        # O'rtacha ish sifati / reyting
        cursor.execute("SELECT AVG(rating) FROM residents WHERE status = 'Fully Verified'")
        avg_rating = cursor.fetchone()[0] or 0.0

        # Taklif kodlari holati
        cursor.execute("SELECT COUNT(*) FROM invite_codes WHERE used_by IS NULL")
        available_codes = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM invite_codes WHERE used_by IS NOT NULL")
        used_codes = cursor.fetchone()[0]

        return {
            "verified_residents": verified_count,
            "roles": role_counts,
            "average_rating": round(avg_rating, 2),
            "available_codes": available_codes,
            "used_codes": used_codes,
            "total_revenue_simulated": verified_count * 1500  # Har bir resident uchun simulyativ $1500 revenue
        }
    finally:
        conn.close()

def add_invite_code(code, role="Resident"):
    """Yangi taklif kodini yaratadi."""
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    try:
        cursor.execute("""
        INSERT OR REPLACE INTO invite_codes (code, role_assigned, created_at)
        VALUES (?, ?, ?)
        """, (code.upper(), role, now_str))
        conn.commit()
        return True
    except Exception as e:
        print(f"Taklif kodi yaratishda xato: {e}")
        return False
    finally:
        conn.close()

def create_db_backup():
    """Ma'lumotlar bazasini zaxira nusxasini (.db) yaratadi va fayl nomini qaytaradi."""
    if not os.path.exists(DATABASE_FILE):
        return None
    backup_dir = "backups"
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"{backup_dir}/wentric_corp_backup_{timestamp}.db"
    shutil.copy2(DATABASE_FILE, backup_filename)
    return backup_filename

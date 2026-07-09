import os
import re
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Biz yozgan qo'shimcha modullar
import database
import gemini_analyzer
import pdf_generator

# Logging konfiguratsiyasi
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("WCEMS_Bot")

def safe_int(val, default=0):
    if not val:
        return default
    try:
        return int(str(val).strip())
    except ValueError:
        return default

# .env dagi barcha o'zgaruvchilarni olish
BOT_TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = safe_int(os.getenv("OWNER_ID"), 0)
SYSTEM_GROUP_ID = safe_int(os.getenv("SYSTEM_GROUP_ID"), 0)
ADMIN_CHAT_ID = safe_int(os.getenv("ADMIN_CHAT_ID"), 0)

if not BOT_TOKEN:
    logger.error("BOT_TOKEN muhit o'zgaruvchisi (.env) topilmadi!")

# Bot va Dispatcher obyektlari
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# FSM states - Ro'yxatdan o'tish (Onboarding) bosqichlari
class OnboardingState(StatesGroup):
    waiting_for_code = State()
    waiting_for_full_name = State()
    waiting_for_email = State()
    waiting_for_profile_pic = State()
    waiting_for_portfolio = State()

# Milestone (Unvonlar) hisoblovchi yordamchi funksiya
def get_milestone_badge(rating):
    if rating >= 80:
        return "Emerald (Zumrad) 🟢"
    elif rating >= 50:
        return "Gold (Oltin) 🟡"
    elif rating >= 25:
        return "Silver (Kumush) ⚪"
    elif rating >= 10:
        return "Iron (Temir) 🟤"
    else:
        return "Novice (Boshlang'ich) 🔴"

# --------------------------------------------------------------------
# 1. RO'YXATDAN O'TISh (ONBOARDING) VA START QURILMASI
# --------------------------------------------------------------------

@dp.message(Command("start"), F.chat.type == "private")
async def cmd_start(message: types.Message, state: FSMContext):
    """Bot bilan muloqotni boshlash."""
    user_id = message.from_user.id
    username = message.from_user.username
    
    # Ma'lumotlar bazasini tekshirish
    resident = database.get_resident(user_id)
    
    if resident and resident["status"] == "Fully Verified":
        badge = get_milestone_badge(resident["rating"])
        await message.answer(
            f"Xush kelibsiz, {resident['full_name']}!\n"
            f"Siz allaqachon **{resident['role']}** sifatida to'liq ro'yxatdan o'tgansiz.\n\n"
            f"Unvoningiz: {badge}\n"
            f"Obro' reytingingiz: {resident['rating']} ball.\n"
            f"Guruh va kanallarda to'liq muloqot qilishingiz mumkin."
        )
        return

    # Agar hali tasdiqlanmagan bo'lsa, taklif kodini so'raymiz
    await message.answer(
        "👋 **Wentric Corporation Employee Management System (WCEMS) v1.0** tizimiga xush kelibsiz!\n\n"
        "Tizimdan foydalanish va korporativ guruhga kirish uchun maxsus 'Resident Card' (Rezidentlik Guvohnomasi) yaratishingiz lozim.\n\n"
        "Iltimos, sizga taqdim etilgan 15 xonali raqamli/harfli **Taklif kodini (Resident Code)** kiriting:\n"
        "(Masalan: WENTRIC-DEV-999)"
    )
    await state.set_state(OnboardingState.waiting_for_code)

@dp.message(Command("cancel"), F.chat.type == "private")
@dp.message(Command("clear"), F.chat.type == "private")
async def cmd_cancel(message: types.Message, state: FSMContext):
    """FSM holatlarini va kiritilgan chala ma'lumotlarni butunlay tozalash."""
    user_id = message.from_user.id
    current_state = await state.get_state()
    
    if current_state is None:
        await message.answer("Sizda faol ro'yxatdan o'tish jarayoni mavjud emas.")
        return

    # Ma'lumotlarni bazadan va holatdan o'chirish
    database.clear_resident_registration(user_id)
    await state.clear()
    await message.answer(
        "❌ Ro'yxatdan o'tish jarayoni bekor qilindi va barcha kiritilgan vaqtinchalik ma'lumotlaringiz butunlay o'chirildi.\n"
        "Qayta ro'yxatdan o'tish uchun /start buyrug'ini bosing."
    )

# 1-qadam: Taklif kodini qabul qilish
@dp.message(OnboardingState.waiting_for_code, F.chat.type == "private")
async def process_code(message: types.Message, state: FSMContext):
    code = message.text.strip().upper()
    
    # SQLite dagi kodni tekshirish
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invite_codes WHERE code = ?", (code,))
    invite = cursor.fetchone()
    conn.close()

    if not invite:
        await message.answer("❌ Bunday taklif kodi mavjud emas. Iltimos, kodni to'g'ri kiriting:")
        return
    
    if invite["used_by"] is not None:
        await message.answer("❌ Ushbu taklif kodi allaqachon boshqa xodim tomonidan ishlatilgan. Yangi kod kiriting:")
        return

    # Kod to'g'ri, keyingi qadamga o'tamiz va kodni state-da saqlaymiz
    await state.update_data(invite_code=code, assigned_role=invite["role_assigned"])
    await message.answer(
        "✅ Taklif kodi tasdiqlandi!\n\n"
        "Endi profilingiz uchun **To'liq Ism-Familiyangizni (F.I.Sh)** kiriting:\n"
        "(Masalan: Eshmatov Toshmat)"
    )
    await state.set_state(OnboardingState.waiting_for_full_name)

# 2-qadam: To'liq ismni qabul qilish
@dp.message(OnboardingState.waiting_for_full_name, F.chat.type == "private")
async def process_full_name(message: types.Message, state: FSMContext):
    full_name = message.text.strip()
    if len(full_name) < 3:
        await message.answer("❌ Ism juda qisqa. Iltimos, haqiqiy to'liq ism-familiyangizni kiriting:")
        return
    
    await state.update_data(full_name=full_name)
    await message.answer(
        "✍️ Rahmat! Endi korporativ yoki shaxsiy **E-mail** manzilingizni kiriting:\n"
        "(Masalan: employee@wentric.com)"
    )
    await state.set_state(OnboardingState.waiting_for_email)

# 3-qadam: E-mailni qabul qilish
@dp.message(OnboardingState.waiting_for_email, F.chat.type == "private")
async def process_email(message: types.Message, state: FSMContext):
    email = message.text.strip()
    # Email Regex tekshiruvi
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        await message.answer("❌ E-mail formati noto'g'ri. Iltimos, qaytadan kiriting:")
        return

    await state.update_data(email=email)
    await message.answer(
        "📸 Professional profil rasmingizni yuboring:\n"
        "(Iltimos, selfi emas, rasmiy ish rasmi bo'lsin. Rasm formatida 'Compress' qilib yuborilishi shart.)"
    )
    await state.set_state(OnboardingState.waiting_for_profile_pic)

# 4-qadam: Profil rasmini qabul qilish
@dp.message(OnboardingState.waiting_for_profile_pic, F.chat.type == "private")
async def process_profile_pic(message: types.Message, state: FSMContext):
    if not message.photo:
        await message.answer("❌ Iltimos, rasm faylini yuboring (fayl sifatida emas, rasm sifatida siqilgan holda):")
        return
    
    # Eng yuqori sifatli rasmni olish
    photo_file_id = message.photo[-1].file_id
    await state.update_data(profile_pic=photo_file_id)
    
    await message.answer(
        "💼 Oxirgi qadam! Shaxsiy **Portfolio/Bio** ma'lumotingizni kiriting:\n"
        "Tajribangiz, sohangiz, kompaniyadagi lavozimingiz haqida qisqacha ma'lumot bering."
    )
    await state.set_state(OnboardingState.waiting_for_portfolio)

# 5-qadam: Portfolioni qabul qilish va tasdiqlash
@dp.message(OnboardingState.waiting_for_portfolio, F.chat.type == "private")
async def process_portfolio(message: types.Message, state: FSMContext):
    portfolio = message.text.strip()
    if len(portfolio) < 10:
        await message.answer("❌ Iltimos, o'zingiz haqingizda bir oz kengroq ma'lumot bering (kamida 10 ta belgi):")
        return

    # FSM dagi barcha ma'lumotlarni yig'amiz
    user_data = await state.get_data()
    telegram_id = message.from_user.id
    username = message.from_user.username
    
    full_name = user_data["full_name"]
    email = user_data["email"]
    profile_pic = user_data["profile_pic"]
    invite_code = user_data["invite_code"]

    # 1. Avval pending sifatida bazaga yozish
    database.add_pending_resident(telegram_id, username, full_name, email, profile_pic, portfolio)

    # 2. Kodni band qilib, xodimni 'Fully Verified' holatiga o'tkazish
    success, assigned_role = database.verify_resident(telegram_id, invite_code)

    if success:
        await state.clear()
        badge = get_milestone_badge(0) # Boshida 0 ball
        
        # Owner ID bilan mos kelsa, rolni avtomat Owner qilish (agar kod ruxsat bersa)
        if telegram_id == OWNER_ID:
            database.set_user_role(telegram_id, "Owner", telegram_id)
            assigned_role = "Owner"

        await message.answer_photo(
            photo=profile_pic,
            caption=(
                f"🎉 **RO'YXATDAN O'TISh MUVAFFAQIYATLI YAKUNLANDI!** 🎉\n\n"
                f"Sizga **Fully Verified** rezidentlik guvohnomasi berildi:\n\n"
                f"👤 **Ism:** {full_name}\n"
                f"🆔 **ID:** `{telegram_id}`\n"
                f"📧 **E-mail:** {email}\n"
                f"🛡️ **Lavozim:** {assigned_role}\n"
                f"🏆 **Unvon:** {badge}\n"
                f"⭐️ **Obro':** 0 ball\n\n"
                f"Endi siz korporativ guruh va kanallarda yozish hamda bot buyruqlaridan foydalanish huquqiga egasiz."
            )
        )
        
        # Administrativ guruhga xabar berish
        try:
            await bot.send_message(
                ADMIN_CHAT_ID,
                f"🆕 **Yangi tasdiqlangan Rezident:**\n"
                f"F.I.Sh: {full_name}\n"
                f"Username: @{username or 'yoq'}\n"
                f"Rol: {assigned_role}\n"
                f"Kod: {invite_code}"
            )
        except Exception as e:
            logger.warning(f"Admin guruhga xabar yuborishda xato: {e}")
    else:
        await message.answer(f"❌ Ro'yxatdan o'tishda xatolik yuz berdi: {assigned_role}")

# --------------------------------------------------------------------
# 2. GURUH NAZORATI VA ADMIN ALERTS TIZIMI
# --------------------------------------------------------------------

@dp.message(F.chat.type.in_({"group", "supergroup"}))
async def group_message_handler(message: types.Message):
    """Guruhda yozilgan har bir xabarni tekshiradi va log qiladi."""
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name
    text = message.text or message.caption or ""

    # Botning o'z xabarlarini tekshirmaydi
    if message.from_user.is_bot:
        return

    # Rezidentni bazadan qidirish
    resident = database.get_resident(user_id)

    # 1. Ruxsat tekshiruvi: Agar xodim ro'yxatdan o'tmagan yoki 'Pending' bo'lsa
    if not resident or resident["status"] != "Fully Verified":
        # Noresident xabarini darhol o'chirish
        try:
            await message.delete()
        except Exception as e:
            logger.warning(f"Xabarni o'chirib bo'lmadi: {e}")

        # Ogohlantirish xabari va adminlar uchun inline tugmalar yaratish
        alert_builder = InlineKeyboardBuilder()
        alert_builder.button(text="Kick (Chiqarish) 🚫", callback_data=f"gact_kick_{user_id}")
        alert_builder.button(text="Mute (Muzlatish) 🔇", callback_data=f"gact_mute_{user_id}")
        alert_builder.adjust(2)

        alert_msg = await message.answer(
            f"⚠️ **DIQQAT! NORESIDENT HARAKATI!** ⚠️\n\n"
            f"Foydalanuvchi: {full_name} (@{username or 'username_yoq'})\n"
            f"ID: `{user_id}`\n\n"
            f"Ushbu shaxs tizimda ro'yxatdan o'tmagan va guruhda yozish ruxsatiga ega emas. Xabar o'chirildi.",
            reply_markup=alert_builder.as_markup()
        )
        return

    # 2. Agar AI monitoringi yoqilgan bo'lsa, xabarlarni logga saqlaymiz
    ai_status = database.get_system_setting("ai_monitoring", "on")
    if ai_status == "on" and text:
        database.log_chat_message(user_id, username, full_name, text)

# 3. Admin Callback tugmalarini boshqarish (Kick & Mute)
@dp.callback_query(F.data.startswith("gact_"))
async def process_admin_action(callback_query: types.CallbackQuery):
    admin_id = callback_query.from_user.id
    
    # Tugmani bosgan shaxs admin yoki owner ekanini tekshiramiz
    admin_resident = database.get_resident(admin_id)
    if not admin_resident or admin_resident["role"] not in ["Admin", "Owner"]:
        if admin_id != OWNER_ID:
            await callback_query.answer("❌ Ushbu amalni bajarish uchun sizda ruxsat yo'q!", show_alert=True)
            return

    data = callback_query.data.split("_")
    action = data[1]
    target_id = int(data[2])

    chat_id = callback_query.message.chat.id

    if action == "kick":
        try:
            await bot.ban_chat_member(chat_id=chat_id, user_id=target_id)
            await bot.unban_chat_member(chat_id=chat_id, user_id=target_id) # Bu faqat kick qiladi (guruhdan chiqaradi, qayta kira oladi)
            await callback_query.message.edit_text(
                callback_query.message.text + f"\n\n⚡️ **Harakat:** Foydalanuvchi guruhdan chiqarib yuborildi (Kicked).\n"
                f"Ijrochi Admin: {callback_query.from_user.full_name}"
            )
            await callback_query.answer("Foydalanuvchi guruhdan chiqarildi.")
        except Exception as e:
            await callback_query.answer(f"Xato: {e}", show_alert=True)

    elif action == "mute":
        try:
            # 24 soatga mute qilish
            until_date = int(datetime.now().timestamp() + 86400)
            permissions = types.ChatPermissions(
                can_send_messages=False,
                can_send_audios=False,
                can_send_documents=False,
                can_send_photos=False,
                can_send_videos=False,
                can_send_video_notes=False,
                can_send_voice_notes=False,
                can_send_polls=False,
                can_send_other_messages=False
            )
            await bot.restrict_chat_member(chat_id=chat_id, user_id=target_id, permissions=permissions, until_date=until_date)
            await callback_query.message.edit_text(
                callback_query.message.text + f"\n\n⚡️ **Harakat:** Foydalanuvchi 24 soatga bloklandi (Muted).\n"
                f"Ijrochi Admin: {callback_query.from_user.full_name}"
            )
            await callback_query.answer("Foydalanuvchi 24 soatga ovozsiz rejimga o'tkazildi.")
        except Exception as e:
            await callback_query.answer(f"Xato: {e}", show_alert=True)

# --------------------------------------------------------------------
# 3. KORPORATIV BUYRUQLAR (ABOUT, PROFILE, ROLE MANAGEMENT, GAMIFICATION)
# --------------------------------------------------------------------

@dp.message(Command("about"))
async def cmd_about(message: types.Message, command: CommandObject):
    """Xodimning Rezident Card ma'lumotlarini qaytaradi."""
    user_id = message.from_user.id
    args = command.args
    
    # Kim so'rayotganini tekshirish (faqat tasdiqlanganlar so'ray oladi)
    asker = database.get_resident(user_id)
    if not asker or asker["status"] != "Fully Verified":
        if user_id != OWNER_ID:
            await message.answer("❌ Siz hali tasdiqlanmagansiz. Ushbu ma'lumotni ko'rish taqiqlanadi.")
            return

    target_resident = None

    if args:
        # Argument username yoki ID bo'lishi mumkin
        arg_clean = args.strip()
        if arg_clean.startswith("@") or not arg_clean.isdigit():
            target_resident = database.get_resident_by_username(arg_clean)
        else:
            target_resident = database.get_resident(int(arg_clean))
        
        if not target_resident:
            await message.answer("❌ Tizimda bunday foydalanuvchi topilmadi.")
            return
    else:
        # Agar argument berilmagan bo'lsa, foydalanuvchining o'zini profilingiz ko'rsatiladi
        target_resident = asker

    # Anonimlikni tekshirish (faqat Owner va Admin uning ochiq ma'lumotlarini ko'ra oladi, qolganlar uchun yashiriladi)
    is_anon = target_resident["is_anonymous"] == 1
    viewer_role = asker["role"] if asker else "Resident"
    is_privileged = viewer_role in ["Admin", "Owner"] or user_id == OWNER_ID
    
    badge = get_milestone_badge(target_resident["rating"])
    
    if is_anon and not is_privileged and target_resident["telegram_id"] != user_id:
        # Faqat ID va Unvon ko'rinadi
        await message.answer(
            f"👤 **Yashirin Rezident Karti**\n\n"
            f"🆔 **ID:** `{target_resident['telegram_id']}`\n"
            f"🏆 **Unvon:** {badge}\n"
            f"⭐️ **Obro':** {target_resident['rating']} ball\n"
            f"🛡️ **Status:** Fully Verified\n\n"
            f"🔒 _Ushbu rezident o'z ma'lumotlarini anonim saqlashni tanlagan._"
        )
    else:
        # To'liq ma'lumot ko'rsatiladi
        caption = (
            f"🪪 **WENTRIC RESIDENT CARD**\n\n"
            f"👤 **F.I.Sh:** {target_resident['full_name']}\n"
            f"🆔 **ID:** `{target_resident['telegram_id']}`\n"
            f"🌐 **Username:** @{target_resident['username'] or 'yoq'}\n"
            f"📧 **E-mail:** {target_resident['email']}\n"
            f"🛡️ **Lavozim:** {target_resident['role']}\n"
            f"🏆 **Unvon:** {badge}\n"
            f"⭐️ **Obro':** {target_resident['rating']} ball\n"
            f"📝 **Bio:** {target_resident['portfolio']}\n"
            f"🗓️ **Tasdiqlangan sana:** {target_resident['verified_at'][:10] if target_resident['verified_at'] else 'Nomalum'}"
        )
        
        if target_resident["profile_pic"]:
            try:
                await message.answer_photo(photo=target_resident["profile_pic"], caption=caption)
            except Exception as e:
                # Agar rasm o'chib ketgan bo'lsa, faqat matn yuboriladi
                await message.answer(caption)
        else:
            await message.answer(caption)

@dp.message(Command("anon"))
async def cmd_anon(message: types.Message, command: CommandObject):
    """Anonimlik rejimini yoqish yoki o'chirish."""
    user_id = message.from_user.id
    args = command.args
    
    resident = database.get_resident(user_id)
    if not resident or resident["status"] != "Fully Verified":
        await message.answer("❌ Siz tizimda ro'yxatdan o'tmagansiz.")
        return

    if not args:
        current_status = "Yoqilgan (Yashirin)" if resident["is_anonymous"] == 1 else "O'chirilgan (Ochiq)"
        await message.answer(
            f"🔒 **Anonimlik Rejimi**\n\n"
            f"Hozirgi holat: **{current_status}**\n\n"
            f"O'zgartirish uchun buyruqlar:\n"
            f"`/anon anonymous` - Kartochkangizni guruh a'zolaridan yashirish (Faqat ID va unvon ko'rinadi)\n"
            f"`/anon off` - Profilingizni hamma uchun ochiq qilish."
        )
        return

    arg = args.strip().lower()
    if arg in ["anonymous", "on"]:
        database.toggle_anonymity(user_id, 1)
        await message.answer("🔒 Anonimlik rejimi yoqildi. Guruhda /about so'ralganda faqat ID va unvoningiz ko'rsatiladi.")
    elif arg in ["off", "owner_only"]:
        database.toggle_anonymity(user_id, 0)
        await message.answer("🔓 Anonimlik rejimi o'chirildi. Profilingiz barcha guruh a'zolariga ochiq ko'rinadi.")
    else:
        await message.answer("❌ Noto'g'ri buyruq parametrlari. `/anon anonymous` yoki `/anon off` kiriting.")

# --------------------------------------------------------------------
# 4. ROLLAR IERARXIYASI BOSHQARUVI (Owner Commands)
# --------------------------------------------------------------------

@dp.message(Command("owner"))
@dp.message(Command("admin"))
async def cmd_change_role(message: types.Message, command: CommandObject):
    """Rollar ierarxiyasini o'zgartirish (Faqat Owner uchun)."""
    user_id = message.from_user.id
    
    # Faqat tizim Owneri yoki .env dagi OWNER_ID bajara oladi
    if user_id != OWNER_ID:
        await message.answer("❌ Ushbu buyruq mutloq vakolat egasi (Owner) uchun cheklangan.")
        return

    args = command.args
    if not args:
        await message.answer("❌ Iltimos, foydalanuvchi username yoki ID sini kiriting. (Masalan: `/admin @username`)")
        return

    target_user = None
    arg_clean = args.strip()
    if arg_clean.startswith("@") or not arg_clean.isdigit():
        target_user = database.get_resident_by_username(arg_clean)
    else:
        target_user = database.get_resident(int(arg_clean))

    if not target_user:
        await message.answer("❌ Tizimda bunday foydalanuvchi topilmadi.")
        return

    new_role = "Admin" if message.text.startswith("/admin") else "Owner"
    database.set_user_role(target_user["telegram_id"], new_role, user_id)
    
    await message.answer(
        f"⚡️ **Rollar ierarxiyasi yangilandi!**\n\n"
        f"Xodim: {target_user['full_name']} (@{target_user['username'] or 'yoq'})\n"
        f"Yangi Rol: **{new_role}**\n"
        f"O'zgartiruvchi: Tizim Egasi (Owner)"
    )

# --------------------------------------------------------------------
# 5. GAMIFIKATSIYA VA REYTING TIZIMI (/reward & /warn)
# --------------------------------------------------------------------

@dp.message(Command("reward"))
async def cmd_reward(message: types.Message, command: CommandObject):
    """Xodim faoliyatiga qarab reytingni oshirish yoki kamaytirish (Admin va Owner uchun)."""
    user_id = message.from_user.id
    
    # Ruxsat tekshiruvi
    asker = database.get_resident(user_id)
    if not asker or asker["role"] not in ["Admin", "Owner"]:
        if user_id != OWNER_ID:
            await message.answer("❌ Ushbu buyruq faqat Admin va Ownerlar uchun ruxsat etilgan.")
            return

    args = command.args
    if not args:
        await message.answer(
            "❌ Reyting berish formati noto'g'ri.\n"
            "Format: `/reward @username +15` yoki `/reward @username -5`"
        )
        return

    # Regex orqali username va qiymatni ajratib olish
    match = re.match(r"(@\w+|[0-9]+)\s+([+-]\d+)", args.strip())
    if not match:
        await message.answer("❌ Format xato. Masalan: `/reward @username +10` yoki reply qilib `/reward +10` deb yozing.")
        return

    target_identifier = match.group(1)
    val = int(match.group(2))

    # Maqsadli rezidentni aniqlash
    target_resident = None
    if target_identifier.startswith("@") or not target_identifier.isdigit():
        target_resident = database.get_resident_by_username(target_identifier)
    else:
        target_resident = database.get_resident(int(target_identifier))

    if not target_resident:
        await message.answer("❌ Tizimda bunday foydalanuvchi topilmadi.")
        return

    # O'z-o'ziga reyting berishni taqiqlash
    if target_resident["telegram_id"] == user_id:
        await message.answer("❌ O'z-o'zingizga ball bera olmaysiz!")
        return

    # Reytingni yangilash
    new_rating = database.update_rating(target_resident["telegram_id"], val)
    badge = get_milestone_badge(new_rating)

    action_word = "rag'batlantirildi" if val > 0 else "jarimaga tortildi"
    icon = "📈" if val > 0 else "📉"

    await message.answer(
        f"{icon} **KORPORATIV REYTING YANGILANDI!**\n\n"
        f"Rezident: {target_resident['full_name']} (@{target_resident['username'] or 'yoq'})\n"
        f"Harakat: **{val:+}** ball bilan {action_word}.\n"
        f"Yangi Obro' Reytingi: **{new_rating} ball**\n"
        f"Yangi Unvon (Milestone): **{badge}**\n\n"
        f"Ijrochi Boshqaruvchi: {message.from_user.full_name}"
    )

@dp.message(Command("warn"))
async def cmd_warn(message: types.Message, command: CommandObject):
    """Xodimga intizomiy ogohlantirish berish (Faqat Admin va Ownerlar)."""
    user_id = message.from_user.id
    
    # Ruxsat tekshiruvi
    asker = database.get_resident(user_id)
    if not asker or asker["role"] not in ["Admin", "Owner"]:
        if user_id != OWNER_ID:
            await message.answer("❌ Ushbu buyruq faqat Admin va Ownerlar uchun.")
            return

    args = command.args
    reason = "Guruh qoidalarini buzish yoki noo'rin xatti-harakat."
    
    # Maqsadli rezidentni aniqlash (username va sababni olish)
    target_identifier = None
    if args:
        parts = args.strip().split(" ", 1)
        target_identifier = parts[0]
        if len(parts) > 1:
            reason = parts[1]
    
    if not target_identifier and message.reply_to_message:
        target_identifier = str(message.reply_to_message.from_user.id)

    if not target_identifier:
        await message.answer("❌ Iltimos, ogohlantiriladigan xodimning username/ID sini kiriting yoki xabarga javob bering.")
        return

    target_resident = None
    if target_identifier.startswith("@") or not target_identifier.isdigit():
        target_resident = database.get_resident_by_username(target_identifier)
    else:
        target_resident = database.get_resident(int(target_identifier))

    if not target_resident:
        await message.answer("❌ Tizimda bunday foydalanuvchi topilmadi.")
        return

    # Ogohlantirishni SQLite-da saqlash
    warns_count = database.add_warning(target_resident["telegram_id"], reason, user_id)
    
    # Intizomiy ball kamaytirish
    database.update_rating(target_resident["telegram_id"], -10) # Har bir ogohlantirish -10 ball obro'ni tushiradi

    await message.answer(
        f"⚠️ **INTIZOMIY OGOHLANTIRISh!** ⚠️\n\n"
        f"Xodim: {target_resident['full_name']} (@{target_resident['username'] or 'yoq'})\n"
        f"Sababi: **{reason}**\n"
        f"Jami Ogohlantirishlari soni: **{warns_count} marta**\n"
        f"Chora: Obro' reytingidan **-10** ball olib tashlandi.\n"
        f"Boshqaruvchi: {message.from_user.full_name}\n\n"
        f"🚨 _Eslatma: Ogohlantirishlar 3 taga yetsa, tizimdan va guruhdan chiqarish chorasi ko'riladi._"
    )

# --------------------------------------------------------------------
# 6. BIZNES STATISTIKA VA AI TAHLIL BUYRUQLARI (/stats, /ai_report, /backup, /pdf_report)
# --------------------------------------------------------------------

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Biznes statistikasi va gamifikatsiya umumiy ko'rsatkichlari."""
    user_id = message.from_user.id
    
    # Faqat tizim rezidentlari ko'ra oladi
    resident = database.get_resident(user_id)
    if not resident and user_id != OWNER_ID:
        await message.answer("❌ Ushbu ma'lumotni ko'rish taqiqlanadi.")
        return

    stats = database.get_business_stats()
    
    await message.answer(
        f"📊 **WENTRIC CORP BIZNES STATISTIKASI** 📊\n\n"
        f"👥 **Faol Rezidentlar jami:** {stats['verified_residents']} nafar\n"
        f"👑 **Ownerlar:** {stats['roles'].get('Owner', 0)} nafar\n"
        f"👮‍♂️ **Adminlar:** {stats['roles'].get('Admin', 0)} nafar\n"
        f"🧑‍💻 **Oddiy Residentlar:** {stats['roles'].get('Resident', 0)} nafar\n\n"
        f"📈 **O'rtacha KPI Sifati:** {stats['average_rating']} ball\n"
        f"🎟️ **Taklif kodlari holati:** Bo'sh: {stats['available_codes']} | Ishlatilgan: {stats['used_codes']}\n"
        f"💰 **Sintetik Revenue:** ${stats['total_revenue_simulated']} USD (simulyativ)\n"
        f"🛡️ **AI Monitoring Status:** {database.get_system_setting('ai_monitoring', 'on').upper()}"
    )

@dp.message(Command("ai_on"))
async def cmd_ai_on(message: types.Message):
    """Chat loglarini AI tomonidan kuzatishni yoqadi."""
    if message.from_user.id != OWNER_ID:
        await message.answer("❌ Ushbu amalni faqat Owner bajara oladi.")
        return
    database.set_system_setting("ai_monitoring", "on")
    await message.answer("🤖 AI Chat Monitoring muvaffaqiyatli yoqildi. Guruh loglari saqlanadi.")

@dp.message(Command("ai_off"))
async def cmd_ai_off(message: types.Message):
    """Chat loglarini AI tomonidan kuzatishni o'chiradi."""
    if message.from_user.id != OWNER_ID:
        await message.answer("❌ Ushbu amalni faqat Owner bajara oladi.")
        return
    database.set_system_setting("ai_monitoring", "off")
    await message.answer("🤖 AI Chat Monitoring o'chirildi. Guruh xabarlari loglanmaydi.")

@dp.message(Command("ai_report"))
async def cmd_ai_report(message: types.Message):
    """Oxirgi loglarni Gemini orqali tahlil qilib hisobot qaytaradi."""
    user_id = message.from_user.id
    
    # Faqat Owner va Adminlar uchun
    resident = database.get_resident(user_id)
    if not resident or resident["role"] not in ["Admin", "Owner"]:
        if user_id != OWNER_ID:
            await message.answer("❌ Ruxsat berilmagan.")
            return

    await message.answer("🤖 Gemini AI chat loglarini tahlil qilmoqda, kuting...")
    
    # Loglarni bazadan yuklash (oxirgi 200 ta xabar)
    logs = database.get_chat_logs(limit=200)
    if not logs:
        await message.answer("Tahlil uchun hech qanday guruh xabarlari logi topilmadi.")
        return

    # Tahlil hisoboti
    report = gemini_analyzer.analyze_chat_logs(logs)
    await message.answer(report)

@dp.message(Command("backup"))
async def cmd_backup(message: types.Message):
    """Ma'lumotlar bazasini backup faylini zaxira qilib yuboradi."""
    user_id = message.from_user.id
    if user_id != OWNER_ID:
        await message.answer("❌ Ushbu amalni faqat Owner bajara oladi.")
        return

    await message.answer("📦 SQLite3 ma'lumotlar bazasini zaxiralash boshlandi...")
    backup_file = database.create_db_backup()
    
    if backup_file and os.path.exists(backup_file):
        # Telegram orqali faylni egasiga yuboramiz
        file_input = types.FSInputFile(backup_file)
        await message.answer_document(
            document=file_input,
            caption=f"📦 **WCEMS SQLite3 Database Backup**\nSana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
    else:
        await message.answer("❌ Zaxira nusxasini yaratishda xatolik yuz berdi.")

@dp.message(Command("pdf_report"))
async def cmd_pdf_report(message: types.Message):
    """Xodimlarning KPI PDF hisobotini tayyorlaydi."""
    user_id = message.from_user.id
    
    resident = database.get_resident(user_id)
    if not resident or resident["role"] not in ["Admin", "Owner"]:
        if user_id != OWNER_ID:
            await message.answer("❌ Ushbu hisobotni faqat boshqaruvchilar ko'ra oladi.")
            return

    await message.answer("📄 Xodimlarning haftalik KPI PDF hisoboti tayyorlanmoqda...")
    
    residents = database.get_all_residents()
    stats = database.get_business_stats()
    
    pdf_path = f"kpi_report_{datetime.now().strftime('%Y%m%d')}.pdf"
    success, result = pdf_generator.generate_weekly_kpi_pdf(residents, stats, pdf_path)
    
    if success and os.path.exists(result):
        file_input = types.FSInputFile(result)
        await message.answer_document(
            document=file_input,
            caption=f"📄 **WCEMS Haftalik KPI va Obro' Hisoboti**\nSana: {datetime.now().strftime('%Y-%m-%d')}"
        )
        # Yaratilgan faylni tozalash
        os.remove(result)
    else:
        await message.answer(f"❌ PDF hisobotini yaratishda xatolik: {result}")

# --------------------------------------------------------------------
# 7. BOTNI ISHGA TUShIRISh ENGINE
# --------------------------------------------------------------------

async def main():
    # SQLite jadvallarini ishga tushirish
    database.init_db()
    
    logger.info("Aiogram Bot muvaffaqiyatli ishga tushdi va guruhlarni kuzatishni boshladi.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

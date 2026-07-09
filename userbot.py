import os
import asyncio
import logging
from datetime import datetime

# Telethon kutubxonasini import qilish
try:
    from telethon import TelegramClient, events
    from telethon.tl.types import ChannelParticipantsSearch
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False

# Biz yozgan ma'lumotlar bazasi moduli
import database

# Logger o'rnatish
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("WCEMS_Userbot")

API_ID = os.getenv("TELETHON_API_ID")
API_HASH = os.getenv("TELETHON_API_HASH")
SYSTEM_GROUP_ID = os.getenv("SYSTEM_GROUP_ID")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")

# Tizim guruh ID larini butun songa o'tkazish
try:
    SYSTEM_GROUP_ID = int(SYSTEM_GROUP_ID) if SYSTEM_GROUP_ID else None
    ADMIN_CHAT_ID = int(ADMIN_CHAT_ID) if ADMIN_CHAT_ID else None
except ValueError:
    logger.error("SYSTEM_GROUP_ID yoki ADMIN_CHAT_ID noto'g'ri formatda!")

class WentricUserbot:
    def __init__(self):
        self.client = None
        if not TELETHON_AVAILABLE:
            logger.error("Telethon kutubxonasi o'rnatilmagan. Userbot ishlamaydi.")
            return

        if not API_ID or not API_HASH:
            logger.warning("TELETHON_API_ID yoki TELETHON_API_HASH .env da mavjud emas!")
            return

        # Session fayli nomi 'wentric_userbot.session'
        self.client = TelegramClient('wentric_userbot', int(API_ID), API_HASH)

    async def run_audit(self):
        """
        Guruhdagi barcha foydalanuvchilarni SQLite bazasidagi rezidentlar bilan solishtiradi.
        Begona/Tasdiqlanmagan foydalanuvchilarni aniqlaydi va Adminlar guruhiga ogohlantirish yuboradi.
        """
        if not self.client or not SYSTEM_GROUP_ID:
            logger.warning("Userbot mijozi yoki SYSTEM_GROUP_ID o'rnatilmagan.")
            return

        logger.info("Guruh a'zolarini audit qilish boshlandi...")
        
        try:
            # Guruhni olish
            entity = await self.client.get_entity(SYSTEM_GROUP_ID)
            
            # Guruhdagi barcha ishtirokchilarni yuklash
            participants = await self.client.get_participants(entity)
            
            intruders = []
            verified_count = 0
            pending_count = 0
            
            for p in participants:
                if p.bot:
                    continue  # Botlarni hisobga olmaymiz
                
                # SQLite dan rezidentni olish
                resident = database.get_resident(p.id)
                
                if not resident:
                    intruders.append(p)
                elif resident["status"] != "Fully Verified":
                    pending_count += 1
                    intruders.append(p)
                else:
                    verified_count += 1
            
            # Agar begona aniqlansa, Admin guruhiga hisobot yuboramiz
            if intruders and ADMIN_CHAT_ID:
                alert_text = (
                    f"🕵️‍♂️ **WCEMS USERBOT - GURUH AUDIT HISOBOTI** 🕵️‍♂️\n"
                    f"Sana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                    f"📊 **Guruh Statusi:**\n"
                    f"✅ Tasdiqlangan rezidentlar: {verified_count} nafar\n"
                    f"🟡 Chala/Pending holatidagilar: {pending_count} nafar\n"
                    f"🚨 **Tizimda ro'yxatdan o'tmagan begonalar: {len(intruders)} nafar!**\n\n"
                    f"🔻 **Ruxsatsiz ishtirokchilar ro'yxati:**\n"
                )
                
                for idx, intruder in enumerate(intruders, 1):
                    username_str = f"@{intruder.username}" if intruder.username else "username_yoq"
                    alert_text += f"{idx}. {intruder.first_name or ''} {intruder.last_name or ''} ({username_str}) | ID: `{intruder.id}`\n"
                
                alert_text += "\n⚠️ _Boshqaruvchilardan ushbu foydalanuvchilarni tekshirishlari va kerak bo'lsa guruhdan chiqarishlari (Kick/Ban) so'raladi._"
                
                # Admin chatiga xabar yuborish
                await self.client.send_message(ADMIN_CHAT_ID, alert_text)
                logger.info(f"Audit yakunlandi. {len(intruders)} ta begona aniqlandi va xabar berildi.")
            else:
                logger.info("Audit yakunlandi. Guruhda begona shaxslar aniqlanmadi.")
                
        except Exception as e:
            logger.error(f"Guruh auditini amalga oshirishda xatolik: {e}")

    async def start(self):
        """Userbotni ishga tushiradi va doimiy kuzatuv rejimini yoqadi."""
        if not self.client:
            return

        logger.info("Telethon Userbot ulanmoqda...")
        await self.client.start()
        logger.info("Telethon Userbot muvaffaqiyatli ulandi va avtorizatsiya qilindi!")

        # 1. Guruhda yangi a'zo qo'shilishini kuzatish (Yangi shaxs kirsa darhol ogohlantirish)
        @self.client.on(events.ChatAction)
        async def handler(event):
            if event.user_joined or event.user_added:
                user = await event.get_user()
                if user.bot:
                    return
                
                logger.info(f"Yangi foydalanuvchi guruhga qo'shildi: {user.id} (@{user.username})")
                
                # SQLite dan tekshirish
                resident = database.get_resident(user.id)
                if not resident or resident["status"] != "Fully Verified":
                    if ADMIN_CHAT_ID:
                        # Admin guruhiga ogohlantirish yuborish
                        username_str = f"@{user.username}" if user.username else "username_yoq"
                        alert_msg = (
                            f"🚨 **DIQQAT! NORESIDENT GURUHGA KIRDI!** 🚨\n\n"
                            f"Ismi: {user.first_name or ''} {user.last_name or ''}\n"
                            f"Username: {username_str}\n"
                            f"ID: `{user.id}`\n\n"
                            f"Ushbu shaxs tizimda **Fully Verified** emas! Iltimos, unga ro'yxatdan o'tishni eslatib qo'ying."
                        )
                        await self.client.send_message(ADMIN_CHAT_ID, alert_msg)

        # 2. Har 1 soatda avtomatik audit o'tkazish
        async def periodic_audit():
            while True:
                await self.run_audit()
                # 3600 soniya (1 soat) kutish
                await asyncio.sleep(3600)

        # Davriy auditni background task sifatida ishga tushirish
        asyncio.create_task(periodic_audit())
        
        # Userbotning doimiy ishlashini ta'minlash
        await self.client.run_until_disconnected()

if __name__ == "__main__":
    if TELETHON_AVAILABLE:
        ubot = WentricUserbot()
        try:
            loop = asyncio.get_event_loop()
            loop.run_until_complete(ubot.start())
        except KeyboardInterrupt:
            logger.info("Userbot to'xtatildi.")
    else:
        print("Telethon mavjud emas. Userbotni ishga tushirib bo'lmadi.")

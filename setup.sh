#!/usr/bin/env bash

# ====================================================================
# Wentric Corporation Employee Management System (WCEMS) v1.0
# Linux Ubuntu 24.04 LTS Deployment Script
# ====================================================================

# Matn ranglari
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}==================================================================${NC}"
echo -e "${GREEN}      WENTRIC CORPORATION EMPLOYEE MANAGEMENT SYSTEM (WCEMS)      ${NC}"
echo -e "${GREEN}                Deployment & Installation Script                  ${NC}"
echo -e "${BLUE}==================================================================${NC}"

# 1. ROOT HUQUQI TEKShIRUVI
if [ "$EUID" -ne 0 ]; then
  echo -e "${RED}XATO: Ushbu skriptni ishga tushirish uchun root (sudo) huquqi talab etiladi!${NC}"
  echo "Iltimos: sudo ./setup.sh ko'rinishida qaytadan urinib ko'ring."
  exit 1
fi

# 2. SISTEMA PROGRAMMALARINI TEKShIRISh VA O'RNATISh
echo -e "\n${YELLOW}[1/6] Tizim paketlarini tekshirish va yangilash...${NC}"
apt-get update -y

for pkg in python3 python3-pip python3-venv sqlite3; do
  if ! dpkg -s $pkg >/dev/null 2>&1; then
    echo -e "${YELLOW}O'rnatilmoqda: $pkg...${NC}"
    apt-get install -y $pkg
  else
    echo -e "${GREEN}Mavjud: $pkg${NC}"
  fi
done

# 3. LOYIHA PAPKASINI TAYYORLASh
INSTALL_DIR="/opt/wentric-bot"
echo -e "\n${YELLOW}[2/6] O'rnatish papkasini sozlash: ${INSTALL_DIR}...${NC}"
mkdir -p "$INSTALL_DIR"

# Joriy papkadagi barcha fayllarni /opt/wentric-bot ga nusxalash
cp -r ./* "$INSTALL_DIR"/ 2>/dev/null || true
cd "$INSTALL_DIR" || exit 1

# 4. INTERAKTIV PARAMETRLARNI SO'RASh VA .ENV YARATISh
echo -e "\n${YELLOW}[3/6] Konfiguratsiya sozlamalarini kiritish (Interaktiv):${NC}"

# .env mavjud bo'lsa zaxiralash
if [ -f .env ]; then
  echo -e "${YELLOW}Mavjud bo'lgan .env fayli zaxira qilinmoqda (.env.bak)...${NC}"
  cp .env .env.bak
fi

read -p "❓ Telegram Bot Tokenini kiriting (BotFather'dan): " BOT_TOKEN
read -p "❓ Tizim Owneri (Loyiha Egasi) Telegram ID sini kiriting: " OWNER_ID
read -p "❓ Google Gemini API Keyini kiriting: " GEMINI_API_KEY
read -p "❓ Telethon API ID (Integer) kiriting (my.telegram.org'dan): " TELETHON_API_ID
read -p "❓ Telethon API HASH (String) kiriting (my.telegram.org'dan): " TELETHON_API_HASH
read -p "❓ Nazorat qilinadigan Guruh ID sini kiriting (SYSTEM_GROUP_ID): " SYSTEM_GROUP_ID
read -p "❓ Administrativ ogohlantirishlar Guruh ID sini kiriting (ADMIN_CHAT_ID): " ADMIN_CHAT_ID

# .env faylini yozish
cat <<EOF > .env
# ====================================================================
# WCEMS Production Environment Settings
# Generated automatically by setup.sh on $(date)
# ====================================================================
BOT_TOKEN=${BOT_TOKEN}
OWNER_ID=${OWNER_ID}
GEMINI_API_KEY=${GEMINI_API_KEY}
TELETHON_API_ID=${TELETHON_API_ID}
TELETHON_API_HASH=${TELETHON_API_HASH}
SYSTEM_GROUP_ID=${SYSTEM_GROUP_ID}
ADMIN_CHAT_ID=${ADMIN_CHAT_ID}
DATABASE_FILE=wentric_corp.db
EOF

echo -e "${GREEN}✅ .env fayli muvaffaqiyatli yaratildi!${NC}"

# 5. PYTHON VIRTUAL ENVIRONMENT VA KUTUBXONALARNI O'RNATISh
echo -e "\n${YELLOW}[4/6] Python virtual muhitini (venv) yaratish...${NC}"
python3 -m venv venv
source venv/bin/activate

echo -e "${YELLOW}Kutubxonalarni o'rnatish (pip install -r requirements.txt)...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# 6. SYSTEMD XIZMATLARINI REGINSTRATSIYA QILISh
echo -e "\n${YELLOW}[5/6] Systemd xizmatlarini (systemctl) sozlash...${NC}"

# Bot xizmati
cat <<EOF > /etc/systemd/system/wentric-bot.service
[Unit]
Description=Wentric Corporation Employee Management Bot (WCEMS)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${INSTALL_DIR}
ExecStart=${INSTALL_DIR}/venv/bin/python ${INSTALL_DIR}/bot.py
Restart=always
RestartSec=10
EnvironmentFile=${INSTALL_DIR}/.env

[Install]
WantedBy=multi-user.target
EOF

# Userbot xizmati
cat <<EOF > /etc/systemd/system/wentric-userbot.service
[Unit]
Description=Wentric Corporation Group Auditor Userbot (WCEMS-Userbot)
After=network.target wentric-bot.service

[Service]
Type=simple
User=root
WorkingDirectory=${INSTALL_DIR}
ExecStart=${INSTALL_DIR}/venv/bin/python ${INSTALL_DIR}/userbot.py
Restart=always
RestartSec=15
EnvironmentFile=${INSTALL_DIR}/.env

[Install]
WantedBy=multi-user.target
EOF

# Systemd daemoni qayta yuklash va xizmatlarni yoqish
echo -e "${YELLOW}Xizmatlarni yoqish va ishga tushirish...${NC}"
systemctl daemon-reload

systemctl enable wentric-bot.service
systemctl start wentric-bot.service

systemctl enable wentric-userbot.service
systemctl start wentric-userbot.service

# 7. YAKUNIY STATUSTLAR VA CHUQUR KO'RSATMALAR
echo -e "\n${YELLOW}[6/6] O'rnatish yakunlandi. Xizmatlar holati:${NC}"

if systemctl is-active --quiet wentric-bot; then
  echo -e "${GREEN}● wentric-bot.service - FAOL VA ISHLAMOQDA${NC}"
else
  echo -e "${RED}● wentric-bot.service - XATO: ISHLAMAYAPTI${NC}"
fi

if systemctl is-active --quiet wentric-userbot; then
  echo -e "${GREEN}● wentric-userbot.service - FAOL VA ISHLAMOQDA${NC}"
else
  echo -e "${RED}● wentric-userbot.service - KO'RSATMA: Telethon sessiyasi tasdiqlanmaguncha yoki .env dagi API ID kiritilmaguncha bu xizmat to'xtashi mumkin.${NC}"
  echo "Userbot birinchi marta faollashtirilganda sizdan telefon raqami va kod so'raydi."
  echo "Uni qo'lda ishga tushirish uchun quyidagi buyruqni bosing:"
  echo "cd /opt/wentric-bot && ./venv/bin/python userbot.py"
fi

echo -e "\n${GREEN}==================================================================${NC}"
echo -e "${GREEN} 🎉 WCEMS v1.0 MUVAFFAQIYATLI O'RNATILDI! 🎉${NC}"
echo -e " Loviha manzili: ${INSTALL_DIR}"
echo -e "\n Loglarni kuzatish uchun buyruqlar:"
echo -e "   Bot:     ${YELLOW}journalctl -u wentric-bot.service -f${NC}"
echo -e "   Userbot: ${YELLOW}journalctl -u wentric-userbot.service -f${NC}"
echo -e "\n Boshqaruv buyruqlari:"
echo -e "   Botni to'xtatish:   ${RED}systemctl stop wentric-bot${NC}"
echo -e "   Botni yangilash:    ${BLUE}systemctl restart wentric-bot${NC}"
echo -e "${GREEN}==================================================================${NC}"

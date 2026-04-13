#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Sirdaryo viloyati Ayollarni Reabilitatsiya qilish markazi
Telegram Bot
"""

import re
import logging
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

# ===================== SOZLAMALAR =====================
BOT_TOKEN = "7778478511:AAFi3Mqm_bBDT7I0Tkbirk50nIea_9GbS4k"
ADMIN_CHAT_ID = 6390105952

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ===================== BOSQICHLAR =====================
(
    MAIN_MENU,
    ARIZA_TURI,
    SHAXSIY_MALUMOT,
    ISM,
    TUGULGAN_SANA,
    MANZIL,
    TELEFON,
    MUAMMO_TURI,
    XIZMAT_TURI,
    QOSHIMCHA_MALUMOT,
    TASDIQ,
) = range(11)

# ===================== VALIDATSIYA FUNKSIYALARI =====================

def validate_ism(text: str):
    text = text.strip()
    if len(text) < 5:
        return False, (
            "❌ *Ism juda qisqa!*\n\n"
            "Iltimos, to'liq *ism va familiyangizni* kiriting.\n"
            "_Misol: Karimova Muazzam_"
        )
    if not re.match(r"^[a-zA-Z\u0400-\u04FF\u02BB\u02BC'\- ]+$", text):
        return False, (
            "❌ *Ismda noto\'g\'ri belgilar bor!*\n\n"
            "Iltimos, faqat *harflardan* foydalaning.\n"
            "Raqam yoki maxsus belgilar ishlatmang.\n"
            "_Misol: Karimova Muazzam Sobirovna_"
        )
    sozlar = [s for s in text.split() if len(s) >= 2]
    if len(sozlar) < 2:
        return False, (
            "❌ *Faqat ism yetarli emas!*\n\n"
            "Iltimos, *ism va familiyangizni* to'liq kiriting.\n"
            "_Misol: Karimova Muazzam_"
        )
    return True, text.title()


def validate_sana(text: str):
    text = text.strip()
    normalized = re.sub(r"[/\-]", ".", text)
    pattern = r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$"
    match = re.match(pattern, normalized)
    if not match:
        return False, (
            "❌ *Sana formati noto\'g\'ri!*\n\n"
            "Iltimos, sanani quyidagi formatda kiriting:\n"
            "📅 *KK.OO.YYYY*\n\n"
            "_Misol: 15.03.1990_\n"
            "_Misol: 05.11.1985_"
        )
    kun, oy, yil = int(match.group(1)), int(match.group(2)), int(match.group(3))
    if not (1 <= kun <= 31):
        return False, "❌ *Kun noto\'g\'ri!* 1 dan 31 gacha bo\'lishi kerak.\n\n_Misol: 15.03.1990_"
    if not (1 <= oy <= 12):
        return False, "❌ *Oy noto\'g\'ri!* 1 dan 12 gacha bo\'lishi kerak.\n\n_Misol: 15.03.1990_"
    if not (1920 <= yil <= 2015):
        return False, (
            "❌ *Yil noto\'g\'ri!*\n\n"
            "Yil 1920 dan 2015 gacha bo\'lishi kerak.\n"
            "_Misol: 15.03.1990_"
        )
    return True, f"{kun:02d}.{oy:02d}.{yil}"


def validate_telefon(text: str):
    text = text.strip()
    cleaned = re.sub(r"[\s\-\(\)]", "", text)
    if re.match(r"^\+998\d{9}$", cleaned):
        return True, cleaned
    if re.match(r"^998\d{9}$", cleaned):
        return True, "+" + cleaned
    if re.match(r"^0\d{9}$", cleaned):
        return True, "+998" + cleaned[1:]
    if re.match(r"^\d{9}$", cleaned):
        return True, "+998" + cleaned
    return False, (
        "❌ *Telefon raqami noto\'g\'ri!*\n\n"
        "Iltimos, raqamni to\'g\'ri formatda kiriting:\n"
        "📞 *+998 XX XXX XX XX*\n\n"
        "_Misol: +998901234567_\n"
        "_Misol: 901234567_"
    )


# ===================== YORDAMCHI FUNKSIYALAR =====================

def escape_markdown(text: str) -> str:
    if not text:
        return "—"
    return str(text).replace("_", "\\_").replace("*", "\\*").replace("`", "\\`").replace("[", "\\[")


def format_user_data(data: dict) -> str:
    lines = [
        "🏥 *YANGI ARIZA — Sirdaryo Reabilitatsiya Markazi*",
        "━━━━━━━━━━━━━━━━━━━━━━",
        f"📋 *Ariza turi:* {escape_markdown(data.get('ariza_turi'))}",
        f"👤 *Ism-familiya:* {escape_markdown(data.get('ism'))}",
        f"🎂 *Tug'ilgan sana:* {escape_markdown(data.get('tug_ilgan_sana'))}",
        f"📍 *Manzil (tuman/shahar):* {escape_markdown(data.get('manzil'))}",
        f"📞 *Telefon:* {escape_markdown(data.get('telefon'))}",
        f"⚠️ *Muammo turi:* {escape_markdown(data.get('muammo_turi'))}",
        f"🩺 *So'ralgan xizmat:* {escape_markdown(data.get('xizmat_turi'))}",
        f"📝 *Qo'shimcha ma'lumot:* {escape_markdown(data.get('qoshimcha'))}",
        "━━━━━━━━━━━━━━━━━━━━━━",
    ]
    return "\n".join(lines)


# ===================== /start =====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = [
        [InlineKeyboardButton("📝 Ariza topshirish", callback_data="ariza")],
        [InlineKeyboardButton("ℹ️ Markaz haqida", callback_data="haqida")],
        [InlineKeyboardButton("📞 Bog'lanish", callback_data="boglanish")],
        [InlineKeyboardButton("❓ Ko'p so'raladigan savollar", callback_data="faq")],
    ]
    await update.message.reply_text(
        "🌸 *Sirdaryo viloyati Ayollarni Reabilitatsiya qilish markazi*ga xush kelibsiz!\n\n"
        "Ushbu bot orqali siz:\n"
        "• Onlayn ariza topshirishingiz\n"
        "• Markaz xizmatlari haqida ma'lumot olishingiz\n"
        "• Mutaxassislar bilan bog'lanishingiz mumkin.\n\n"
        "⚠️ Eslatib o'tamiz bu bot faqat xotin-qizlar uchun! \n"
        "Quyidagi bo'limlardan birini tanlang:" ,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return MAIN_MENU


# ===================== ASOSIY MENYU CALLBACK =====================

async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "ariza":
        keyboard = [
            [InlineKeyboardButton("🙋 O'zim uchun ariza", callback_data="ariza_oz")],
            [InlineKeyboardButton("👨‍👩‍👧 Oila a'zom uchun ariza", callback_data="ariza_oila")],
            [InlineKeyboardButton("👥 Yaqinlarim uchun ariza", callback_data="ariza_tashkilot")],
            [InlineKeyboardButton("🔙 Orqaga", callback_data="menu_back")],
        ]
        await query.edit_message_text(
            "📋 *Ariza turini tanlang:*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return ARIZA_TURI

    elif data == "haqida":
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu_back")]]
        await query.edit_message_text(
            "🏥 *Sirdaryo viloyati Ayollarni Reabilitatsiya qilish markazi*\n\n"
            "📌 *Manzil:* Guliston sh., Taraqqiyot MFY, Xondamir ko'chasi 19-uy\n"
            "🕐 *Ish vaqti:* Du–Juma, 09:00–18:00\n\n"
            "🎯 *Markaz vazifalari:*\n"
            "• Zo'ravonlikka uchragan ayollarga yordam\n"
            "• Psixologik maslahat va reabilitatsiya\n"
            "• Huquqiy yordam ko'rsatish\n"
            "• Tibbiy ko'rik va yo'naltirish\n"
            "• Ijtimoiy qayta integratsiya dasturlari\n"
            "• Kasb-hunar o'rgatish kurslari\n\n"
            "📞 *Ishonch telefoni (24/7):* 1146\n"
            "☎️ *Markaz telefoni:* +998 (93) 546-24-26",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return MAIN_MENU

    elif data == "boglanish":
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu_back")]]
        await query.edit_message_text(
            "📞 *Bog'lanish ma'lumotlari*\n\n"
            "🆘 *Ishonch telefoni (24/7):* 1146\n"
            "☎️ *Markaz:* +998 (93) 546-24-26\n"
            "📍 *Manzil:* Guliston sh., Taraqqiyot MFY, Xondamir ko'chasi 19-uy\n\n"
            "🗺 *Qabul vaqti:* Dushanba–Juma, 09:00–18:00\n\n"
            "⚡️ *Favqulodda holatlarda* 1146 raqamiga qo'ng'iroq qiling — bepul va maxfiy.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return MAIN_MENU

    elif data == "faq":
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu_back")]]
        await query.edit_message_text(
            "❓ *Ko'p so'raladigan savollar*\n\n"
            "❔ *Xizmatlar pullikmi?*\n"
            "✅ Yo'q, barcha xizmatlar bepul.\n\n"
            "❔ *Ma'lumotlarim sir saqlanadimi?*\n"
            "✅ Ha, to'liq maxfiylik kafolatlanadi.\n\n"
            "❔ *Bolalarim bilan kelsakmi bo'ladimi?*\n"
            "✅ Ha, bolalar uchun ham alohida joy mavjud.\n\n"
            "❔ *Qaysi holatlarda murojaat qilish kerak?*\n"
            "✅ Oilaviy zo'ravonlik, ruhiy bosim, ijtimoiy muammolar, kasb masalasi va boshqa har qanday muammoda.\n\n"
            "❔ *Kechasi ham murojaat qilsa bo'ladimi?*\n"
            "✅ Ha, 1146 ishonch telefoni 24/7 ishlaydi.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return MAIN_MENU

    elif data == "menu_back":
        keyboard = [
            [InlineKeyboardButton("📝 Ariza topshirish", callback_data="ariza")],
            [InlineKeyboardButton("ℹ️ Markaz haqida", callback_data="haqida")],
            [InlineKeyboardButton("📞 Bog'lanish", callback_data="boglanish")],
            [InlineKeyboardButton("❓ Ko'p so'raladigan savollar", callback_data="faq")],
        ]
        await query.edit_message_text(
            "🌸 *Bosh menyu* — kerakli bo'limni tanlang:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return MAIN_MENU


# ===================== ARIZA BOSQICHLARI =====================

async def ariza_turi_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tur_map = {
        "ariza_oz": "O'zim uchun",
        "ariza_oila": "Oila a'zom uchun",
        "ariza_tashkilot": "Yaqinlar nomidan",
    }
    if query.data in tur_map:
        context.user_data["ariza_turi"] = tur_map[query.data]
        await query.edit_message_text(
            "👤 *Jabrlanuvchi ism-familiyasini kiriting:*\n\n"
            "_Misol: Karimova Muazzam Sobirovna_",
            parse_mode="Markdown",
        )
        return ISM
    elif query.data == "menu_back":
        return await start_from_callback(update, context)


async def start_from_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    keyboard = [
        [InlineKeyboardButton("📝 Ariza topshirish", callback_data="ariza")],
        [InlineKeyboardButton("ℹ️ Markaz haqida", callback_data="haqida")],
        [InlineKeyboardButton("📞 Bog'lanish", callback_data="boglanish")],
        [InlineKeyboardButton("❓ Ko'p so'raladigan savollar", callback_data="faq")],
    ]
    await query.edit_message_text(
        "🌸 *Bosh menyu* — kerakli bo'limni tanlang:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return MAIN_MENU


# --- Ism (validatsiya bilan) ---
async def get_ism(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    ok, result = validate_ism(text)
    if not ok:
        await update.message.reply_text(result, parse_mode="Markdown")
        return ISM
    context.user_data["ism"] = result
    await update.message.reply_text(
        f"✅ Qabul qilindi: *{escape_markdown(result)}*\n\n"
        "🎂 *Tug'ilgan sanangizni kiriting:*\n\n"
        "📅 Format: *KK.OO.YYYY*\n"
        "_Misol: 15.03.1990_",
        parse_mode="Markdown",
    )
    return TUGULGAN_SANA


# --- Tug'ilgan sana (validatsiya bilan) ---
async def get_tug_sana(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    ok, result = validate_sana(text)
    if not ok:
        await update.message.reply_text(result, parse_mode="Markdown")
        return TUGULGAN_SANA
    context.user_data["tug_ilgan_sana"] = result
    keyboard = [
        [InlineKeyboardButton("🏙 Guliston", callback_data="manzil_Guliston")],
        [InlineKeyboardButton("🏘 Boyovut", callback_data="manzil_Boyovut")],
        [InlineKeyboardButton("🏘 Sardoba", callback_data="manzil_Sardoba")],
        [InlineKeyboardButton("🏘 Sayxunobod", callback_data="manzil_Sayxunobod")],
        [InlineKeyboardButton("🏘 Mirzaobod", callback_data="manzil_Mirzaobod")],
        [InlineKeyboardButton("🏘 Xovos", callback_data="manzil_Xovos")],
        [InlineKeyboardButton("🏘 Oqoltin", callback_data="manzil_Oqoltin")],
        [InlineKeyboardButton("🏘 Sirdaryo", callback_data="manzil_Sirdaryo")],
        [InlineKeyboardButton("🏘 Baxto", callback_data="manzil_Baxto")],
        [InlineKeyboardButton("🏘 Yangiyer", callback_data="manzil_Yangiyer")],
        [InlineKeyboardButton("📍 Boshqa", callback_data="manzil_Boshqa")],
    ]
    await update.message.reply_text(
        f"✅ Qabul qilindi: *{result}*\n\n"
        "📍 *Yashash manzilingizni (tuman/shahar) tanlang:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return MANZIL


# --- Manzil ---
async def get_manzil(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    manzil = query.data.replace("manzil_", "")
    context.user_data["manzil"] = manzil
    keyboard = [
        [KeyboardButton("📱 Telefon raqamimni yuborish", request_contact=True)]
    ]
    await query.message.reply_text(
        "📞 *Telefon raqamingizni yuboring:*\n\n"
        "Quyidagi tugmani bosing yoki raqamni qo'lda kiriting:\n"
        "📌 Format: *+998901234567*",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True),
    )
    return TELEFON


# --- Telefon (validatsiya bilan) ---
async def get_telefon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from telegram import ReplyKeyboardRemove
    if update.message.contact:
        phone = update.message.contact.phone_number
        if not phone.startswith("+"):
            phone = "+" + phone
        context.user_data["telefon"] = phone
    else:
        text = update.message.text.strip()
        ok, result = validate_telefon(text)
        if not ok:
            await update.message.reply_text(result, parse_mode="Markdown")
            return TELEFON
        context.user_data["telefon"] = result

    keyboard = [
        [InlineKeyboardButton("💔 Oilaviy zo'ravonlik", callback_data="muammo_oilaviy_zoravonlik")],
        [InlineKeyboardButton("🧠 Ruhiy/Psixologik muammo", callback_data="muammo_psixologik")],
        [InlineKeyboardButton("⚖️ Huquqiy muammo", callback_data="muammo_huquqiy")],
        [InlineKeyboardButton("💰 Ijtimoiy-iqtisodiy muammo", callback_data="muammo_ijtimoiy")],
        [InlineKeyboardButton("👩‍💼 Ish/Kasb topish", callback_data="muammo_ish")],
        [InlineKeyboardButton("📋 Boshqa", callback_data="muammo_boshqa")],
    ]
    await update.message.reply_text(
        f"✅ Qabul qilindi: *{escape_markdown(context.user_data['telefon'])}*",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove(),
    )
    await update.message.reply_text(
        "⚠️ *Muammo turini tanlang:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return MUAMMO_TURI


# --- Muammo turi ---
async def get_muammo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    muammo_map = {
        "muammo_oilaviy_zoravonlik": "Oilaviy zo'ravonlik",
        "muammo_psixologik": "Ruhiy/Psixologik muammo",
        "muammo_huquqiy": "Huquqiy muammo",
        "muammo_ijtimoiy": "Ijtimoiy-iqtisodiy muammo",
        "muammo_ish": "Ish/Kasb topish",
        "muammo_boshqa": "Boshqa",
    }
    context.user_data["muammo_turi"] = muammo_map.get(query.data, "—")
    keyboard = [
        [InlineKeyboardButton("🧠 Psixolog maslahati", callback_data="xizmat_psixolog")],
        [InlineKeyboardButton("⚖️ Huquqiy yordam", callback_data="xizmat_yurist")],
        [InlineKeyboardButton("🏠 Boshpana", callback_data="xizmat_boshpana")],
        [InlineKeyboardButton("🔄 Hammasi", callback_data="xizmat_kompleks")],
    ]
    await query.edit_message_text(
        "🩺 *Qanday xizmat olishni xohlaysiz?*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return XIZMAT_TURI


# --- Xizmat turi ---
async def get_xizmat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    xizmat_map = {
        "xizmat_psixolog": "Psixolog maslahati",
        "xizmat_yurist": "Huquqiy yordam",
        "xizmat_boshpana": "Boshpana",
        "xizmat_kompleks": "Kompleks yordam",
    }
    context.user_data["xizmat_turi"] = xizmat_map.get(query.data, "—")
    await query.edit_message_text(
        "📝 *Qo'shimcha izoh (ixtiyoriy):*\n\n"
        "Holatingiz haqida qo'shimcha ma'lumot yozishingiz mumkin.\n"
        "Agar yo'q bo'lsa — *Yo'q* deb yuboring.",
        parse_mode="Markdown",
    )
    return QOSHIMCHA_MALUMOT


# --- Qo'shimcha ---
async def get_qoshimcha(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    context.user_data["qoshimcha"] = text if text.lower() not in ["yo'q", "yoq", "-", ""] else "Ko'rsatilmagan"
    data = context.user_data
    summary = (
        f"✅ *Arizangizni tekshiring:*\n\n"
        f"📋 Ariza turi: *{escape_markdown(data.get('ariza_turi'))}*\n"
        f"👤 Ism: *{escape_markdown(data.get('ism'))}*\n"
        f"🎂 Tug'ilgan sana: *{escape_markdown(data.get('tug_ilgan_sana'))}*\n"
        f"📍 Manzil: *{escape_markdown(data.get('manzil'))}*\n"
        f"📞 Telefon: *{escape_markdown(data.get('telefon'))}*\n"
        f"⚠️ Muammo: *{escape_markdown(data.get('muammo_turi'))}*\n"
        f"🩺 Xizmat: *{escape_markdown(data.get('xizmat_turi'))}*\n"
        f"📝 Izoh: *{escape_markdown(data.get('qoshimcha'))}*"
    )
    keyboard = [
        [InlineKeyboardButton("✅ Yuborish", callback_data="tasdiq_ha")],
        [InlineKeyboardButton("✏️ Qaytadan to'ldirish", callback_data="tasdiq_yoq")],
    ]
    await update.message.reply_text(
        summary,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return TASDIQ


# --- Tasdiq ---
async def tasdiq_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "tasdiq_ha":
        user = query.from_user
        data = context.user_data
        admin_msg = format_user_data(data)
        username = escape_markdown(user.username) if user.username else "—"
        admin_msg += (
            f"\n👤 *Telegram:* @{username} | ID: `{user.id}`\n"
            f"🔗 [Profil](tg://user?id={user.id})"
        )
        try:
            await context.bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=admin_msg,
                parse_mode="Markdown",
            )
            await query.edit_message_text(
                "🎉 *Arizangiz muvaffaqiyatli yuborildi!*\n\n"
                "Markaz xodimlari siz bilan tez orada bog'lanadi.\n\n"
                "📞 *Ishonch telefoni (24/7):* 1146",
                parse_mode="Markdown",
            )
        except Exception as e:
            logger.error(f"Xato: {e}")
            safe_error = escape_markdown(str(e))
            await query.edit_message_text(
                f"❌ Xato yuz berdi:\n\n`{safe_error}`",
                parse_mode="Markdown",
            )
        context.user_data.clear()
        return ConversationHandler.END
    else:
        await query.edit_message_text("🔄 Bekor qilindi. /start ni bosing.")
        context.user_data.clear()
        return ConversationHandler.END


# ===================== BEKOR QILISH =====================

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Ariza bekor qilindi.\n\nYana boshlash uchun /start ni bosing."
    )
    return ConversationHandler.END


# ===================== ASOSIY FUNKSIYA =====================

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU: [CallbackQueryHandler(main_menu_callback)],
            ARIZA_TURI: [CallbackQueryHandler(ariza_turi_callback)],
            ISM: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_ism)],
            TUGULGAN_SANA: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_tug_sana)],
            MANZIL: [CallbackQueryHandler(get_manzil, pattern="^manzil_")],
            TELEFON: [MessageHandler(filters.CONTACT | (filters.TEXT & ~filters.COMMAND), get_telefon)],
            MUAMMO_TURI: [CallbackQueryHandler(get_muammo, pattern="^muammo_")],
            XIZMAT_TURI: [CallbackQueryHandler(get_xizmat, pattern="^xizmat_")],
            QOSHIMCHA_MALUMOT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_qoshimcha)],
            TASDIQ: [CallbackQueryHandler(tasdiq_callback, pattern="^tasdiq_")],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    app.add_handler(conv)
    logger.info("Bot ishga tushdi...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
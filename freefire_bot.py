import logging
import os
from typing import Optional

import aiohttp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

# ======================== التهيئة ========================

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8058202335:AAGlSTVsULPcg7YHusGqoy2z13xIfQQG314")
API_KEY = os.environ.get("API_KEY", "ffc_mrdzut2q_fg4i3ck0enwfhvtn27pvot")
API_BASE = "https://developers.freefirecommunity.com/api/v1"

REGIONS = {
    "🇸🇬 Singapore (SG)": "sg",
    "🇮🇳 India (IND)": "ind",
    "🇧🇷 Brazil (BR)": "br",
    "🇷🇺 Russia (RU)": "ru",
    "🇮🇩 Indonesia (ID)": "id",
    "🇹🇼 Taiwan (TW)": "tw",
    "🇺🇸 USA (US)": "us",
    "🇻🇳 Vietnam (VN)": "vn",
    "🇹🇭 Thailand (TH)": "th",
    "🇲🇾 Malaysia (ME)": "me",
    "🇵🇰 Pakistan (PK)": "pk",
    "🇧🇩 Bangladesh (BD)": "bd",
}

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

user_regions: dict[int, str] = {}


# ======================== دوال API ========================

async def fetch_player_info(uid: str, region: str) -> Optional[dict]:
    url = f"{API_BASE}/info"
    headers = {"x-api-key": API_KEY}
    params = {"uid": uid, "region": region}
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, headers=headers, params=params, timeout=15) as resp:
                if resp.status == 200:
                    return await resp.json()
                elif resp.status == 404:
                    return None
                else:
                    logger.warning(f"API returned {resp.status}: {await resp.text()}")
                    return None
        except Exception as e:
            logger.error(f"API request failed: {e}")
            return None


async def fetch_player_stats(uid: str, region: str) -> Optional[dict]:
    url = f"{API_BASE}/stats"
    headers = {"x-api-key": API_KEY}
    params = {"uid": uid, "region": region}
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, headers=headers, params=params, timeout=15) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    return None
        except Exception as e:
            logger.error(f"Stats API failed: {e}")
            return None


# ======================== دوال التنسيق ========================

def format_player_info(data: dict, uid: str) -> str:
    basic = data.get("basicInfo", {})
    clan = data.get("clanBasicInfo", {})
    credit = data.get("creditScoreInfo", {})
    pet = data.get("petInfo", {})
    social = data.get("socialInfo", {})

    msg = f"🎮 **Free Fire — معلومات اللاعب**\n"
    msg += f"━━━━━━━━━━━━━━━━━━\n"
    msg += f"🆔 **UID:** `{basic.get('accountId', uid)}`\n"
    msg += f"👤 **الاسم:** `{basic.get('nickname', 'غير معروف')}`\n"
    msg += f"📊 **المستوى:** `{basic.get('level', 'غير معروف')}`\n"
    msg += f"🏆 **الرتبة:** `#{basic.get('rank', 'غير معروف')}`\n"
    msg += f"🌍 **المنطقة:** `{basic.get('region', 'غير معروف')}`\n"
    msg += f"📅 **الموسم:** `{basic.get('seasonId', 'غير معروف')}`\n"

    if clan:
        msg += f"\n👥 **العشيرة:** `{clan.get('clanName', 'بدون عشيرة')}`\n"
        msg += f"   المستوى: `{clan.get('clanLevel', 'N/A')}` | الأعضاء: `{clan.get('memberNum', 'N/A')}/{clan.get('capacity', 'N/A')}`\n"

    if credit:
        msg += f"\n💳 **نقاط الائتمان:** `{credit.get('creditScore', 'N/A')}`\n"

    if pet:
        msg += f"\n🐾 **الحيوان الأليف:** المستوى: `{pet.get('level', 'N/A')}`\n"

    if social:
        bio = social.get("signature", "")
        if bio:
            msg += f"\n📝 **التوقيع:** _{bio}_\n"

    msg += f"\n━━━━━━━━━━━━━━━━━━\n"
    msg += f"⚡ بيانات من Free Fire Community API"
    return msg


def format_stats(data: dict) -> str:
    msg = "📊 **إحصائيات اللاعب**\n"
    msg += "━━━━━━━━━━━━━━━━━━\n"
    for mode in ["solo", "duo", "squad"]:
        mode_data = data.get(mode, {})
        if mode_data:
            mode_name = {"solo": "فردي", "duo": "ثنائي", "squad": "فريق"}.get(mode, mode)
            msg += f"\n**{mode_name}:**\n"
            msg += f"🎯 لعب: `{mode_data.get('gamesPlayed', 0)}` | فوز: `{mode_data.get('wins', 0)}`\n"
            msg += f"💀 قتل: `{mode_data.get('kills', 0)}` | رأس: `{mode_data.get('headshots', 0)}`\n"
    return msg


# ======================== معالجات الأوامر ========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    msg = (
        f"🎯 **مرحباً {user.first_name}!**\n\n"
        f"أنا بوت Free Fire Info، أستطيع أن أريك المعلومات العامة لأي لاعب!\n\n"
        f"**الأوامر:**\n"
        f"• `/search <UID>` — ابحث عن لاعب برقم UID\n"
        f"• `/stats <UID>` — إحصائيات اللاعب\n"
        f"• `/region` — اختيار المنطقة\n"
        f"• `/help` — المساعدة\n\n"
        f"**مثال:** `/search 123456789`"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "🆘 **المساعدة**\n\n"
        "هذا البوت يستخدم **Free Fire Community API** الرسمية\n"
        "لجلب المعلومات العامة للحسابات.\n\n"
        "**المناطق المدعومة:** SG, IND, BR, RU, ID, TW, US, VN, TH, ME, PK, BD\n\n"
        "**ملاحظة:** البوت يعرض فقط المعلومات العامة (الاسم، المستوى، الرتبة، العشيرة، إلخ)\n"
        "لا يمكن الوصول إلى كلمات المرور أو البيانات الخاصة."
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


async def region_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    for name, code in REGIONS.items():
        keyboard.append([InlineKeyboardButton(name, callback_data=f"region_{code}")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🌍 **اختر المنطقة:**", reply_markup=reply_markup, parse_mode="Markdown"
    )


async def region_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    region_code = query.data.replace("region_", "")
    user_id = query.from_user.id
    user_regions[user_id] = region_code
    region_name = [k for k, v in REGIONS.items() if v == region_code][0]
    await query.edit_message_text(
        f"✅ **تم اختيار المنطقة:** {region_name}\n"
        f"يمكنك الآن البحث باستخدام `/search UID`",
        parse_mode="Markdown",
    )


async def search_player(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ **الاستخدام:** `/search <UID>`\nمثال: `/search 123456789`",
            parse_mode="Markdown",
        )
        return
    uid = context.args[0].strip()
    if not uid.isdigit() or not (5 <= len(uid) <= 15):
        await update.message.reply_text(
            "❌ **UID غير صالح!** يجب أن يكون رقمًا بين 5 و 15 خانة.",
            parse_mode="Markdown",
        )
        return
    region = user_regions.get(update.effective_user.id, "ind")
    waiting_msg = await update.message.reply_text(
        f"🔍 **جاري البحث عن اللاعب `{uid}` في المنطقة `{region.upper()}`...**",
        parse_mode="Markdown",
    )
    data = await fetch_player_info(uid, region)
    if data is None:
        await waiting_msg.edit_text(
            f"❌ **لم يتم العثور على اللاعب `{uid}`**\n"
            f"• تحقق من أن UID صحيح\n"
            f"• حاول تغيير المنطقة بـ `/region`\n"
            f"• قد يكون الحساب محظوراً",
            parse_mode="Markdown",
        )
        return
    msg = format_player_info(data, uid)
    await waiting_msg.edit_text(msg, parse_mode="Markdown")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ **الاستخدام:** `/stats <UID>`\nمثال: `/stats 123456789`",
            parse_mode="Markdown",
        )
        return
    uid = context.args[0].strip()
    if not uid.isdigit() or not (5 <= len(uid) <= 15):
        await update.message.reply_text("❌ **UID غير صالح!**", parse_mode="Markdown")
        return
    region = user_regions.get(update.effective_user.id, "ind")
    waiting_msg = await update.message.reply_text(
        f"📊 **جاري جلب إحصائيات `{uid}`...**", parse_mode="Markdown"
    )
    stats_data = await fetch_player_stats(uid, region)
    if stats_data is None:
        await waiting_msg.edit_text(
            f"❌ **لا توجد إحصائيات للاعب `{uid}`**", parse_mode="Markdown"
        )
        return
    msg = format_stats(stats_data)
    await waiting_msg.edit_text(msg, parse_mode="Markdown")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.isdigit() and 5 <= len(text) <= 15:
        uid = text
        region = user_regions.get(update.effective_user.id, "ind")
        waiting_msg = await update.message.reply_text(
            f"🔍 **جاري البحث عن `{uid}`...**", parse_mode="Markdown"
        )
        data = await fetch_player_info(uid, region)
        if data is None:
            await waiting_msg.edit_text(
                f"❌ **لم يتم العثور على اللاعب `{uid}`**", parse_mode="Markdown"
            )
            return
        msg = format_player_info(data, uid)
        await waiting_msg.edit_text(msg, parse_mode="Markdown")


# ======================== التشغيل الرئيسي ========================

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("region", region_command))
    app.add_handler(CommandHandler("search", search_player))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CallbackQueryHandler(region_callback, pattern="^region_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("🤖 البوت يعمل الآن... اضغط Ctrl+C للإيقاف")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
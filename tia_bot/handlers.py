from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
from . import db
from .config import (
    FOUNDER_ID,
    ADMIN_IDS,
    ORGANIZATION_NAME,
    PUBLIC_CHANNEL,
    ENABLE_PUBLIC_ALERTS,
)
from .keyboards import main_menu, cancel_keyboard, case_actions

REPORT_CATEGORY, REPORT_DETAILS, REPORT_EVIDENCE = range(3)
JOIN_REASON = 3

SUPPORTED_LANGUAGES = ("my", "en")
DEFAULT_LANG = "my"

DEPARTMENTS = [
    "Directorate",
    "Intelligence Division",
    "Cyber Investigation Division",
    "Cyber Security Division",
    "Threat Analysis Division",
    "Public Protection Division",
]

RANKS = [
    "Founder & Director General",
    "Deputy Director",
    "Chief Intelligence Officer",
    "Division Director",
    "Senior Officer",
    "Intelligence Officer",
    "Junior Officer",
    "Trainee Officer",
]

CATEGORIES = [
    {"key": "Scam / Fraud", "my": "လိမ်လည်မှု (Scam / Fraud)", "en": "Scam / Fraud"},
    {
        "key": "Fake Account / Impersonation",
        "my": "အကောင့်အတု / အယောင်ဆောင်မှု",
        "en": "Fake Account / Impersonation",
    },
    {"key": "Phishing Link", "my": "Phishing Link / ထောင်ချောက်လင့်ခ်", "en": "Phishing Link"},
    {
        "key": "Suspicious Bot / Channel",
        "my": "မသင်္ကာဖွယ် Bot / Channel",
        "en": "Suspicious Bot / Channel",
    },
    {"key": "Account Security", "my": "အကောင့်လုံခြုံရေး (Account Security)", "en": "Account Security"},
    {"key": "Other", "my": "အခြား (Other)", "en": "Other"},
]

MESSAGES = {
    "my": {
        "start": (
            "🛡️ *{org}*\n\n"
            "မင်္ဂလာပါ *{name}* 👋\n"
            "ကျွန်ုပ်သည် **TIA Bot** ဖြစ်ပါသည်။ အသိုင်းအဝိုင်းအတွင်း ဆိုက်ဘာလုံခြုံရေး ကာကွယ်မှုနှင့် "
            "တိုင်ကြားစာများ လက်ခံစီမံပေးသော Bot ဖြစ်ပါသည်။\n\n"
            "📌 *ဤ Bot ကို ဘာတွေအတွက် အသုံးပြုနိုင်သလဲ:*\n"
            "• 🚨 *တိုင်ကြားစာ ပေးပို့ရန်:* လိမ်လည်မှု (Scam)၊ အကောင့်အတု၊ Phishing link၊ "
            "မသင်္ကာဖွယ် Bot/Channel နှင့် အကောင့်လုံခြုံရေး ပြဿနာများကို တိုင်ကြားနိုင်ပါသည်။\n"
            "• 🔎 *Case အခြေအနေ ကြည့်ရန်:* မိမိတင်သွင်းထားသော တိုင်ကြားချက်များနှင့် Case status ကို စစ်ဆေးနိုင်ပါသည်။\n"
            "• 🛡️ *လုံခြုံရေး လမ်းညွှန်:* Telegram အကောင့် လုံခြုံစွာ ထားနည်း သတိပြုရန် အချက်များကို ဖတ်ရှုနိုင်ပါသည်။\n"
            "• 👤 *အဖွဲ့ဝင် လျှောက်ထားရန်:* TIA အဖွဲ့တွင် ပါဝင်ရန် လျှောက်လွှာ တင်နိုင်ပါသည်။\n\n"
            "🌐 ဘာသာစကား ပြောင်းရန် `/lang` သို့မဟုတ် အောက်ပါ ခလုတ်ကို နှိပ်ပါ။\n"
            "_T.I.A သည် လွတ်လပ်သော အဖွဲ့အစည်းဖြစ်ပြီး Telegram သို့မဟုတ် မည်သည့်အစိုးရအဖွဲ့အစည်းနှင့်မျှ သက်ဆိုင်မှု မရှိပါ။_"
        ),
        "lang_choose": "🌐 *ဘာသာစကား ရွေးချယ်ပါ (Choose Language)*:",
        "lang_updated": "✅ ဘာသာစကားကို *မြန်မာ (Myanmar)* သို့ ပြောင်းလဲပြီးပါပြီ။",
        "help": (
            "/start — ပင်မမီနူး ဖွင့်ရန်\n"
            "/lang — ဘာသာစကား ပြောင်းရန် (မြန်မာ / English)\n"
            "/report — တိုင်ကြားစာ ပေးပို့ရန် (လူတိုင်းသုံးနိုင်သည်)\n"
            "/mycases — မိမိပို့ထားသော တိုင်ကြားချက်များ\n"
            "/status CASE_ID — Case အခြေအနေ ကြည့်ရန်\n"
            "/profile — အဖွဲ့ဝင် ကိုယ်ရေးအချက်အလက်\n"
            "/dashboard — Staff / Admin ထိန်းချုပ်ခန်း\n"
            "/cases — လတ်တလော Case များ (Staff/Admin)\n"
            "/stats — အဖွဲ့အစည်း စာရင်းအင်းများ (Staff/Admin)\n"
            "/approve USER_ID DEPARTMENT — အဖွဲ့ဝင် ခွင့်ပြုရန် (Founder)\n"
            "/assign CASE_ID STAFF_ID — Case တာဝန်ပေးရန် (Founder)\n"
            "/alert SEVERITY message — သတိပေးချက် ထုတ်ပြန်ရန် (Founder)\n\n"
            "စကားဝှက်၊ Login code၊ Session string၊ Recovery code သို့မဟုတ် ကတ်အချက်အလက်များကို လုံးဝ မပို့ပါနှင့်။"
        ),
        "safety": (
            "🛡️ *Telegram လုံခြုံရေး လမ်းညွှန်*\n\n"
            "• Telegram login code၊ password သို့မဟုတ် session string များကို မည်သူ့ကိုမျှ မပေးပါနှင့်။\n"
            "• မသင်္ကာဖွယ် login သို့မဟုတ် ငွေပေးချေမှု link များကို မနှိပ်ပါနှင့်။\n"
            "• အရေးကြီး အတည်ပြုချက်များကို သီးခြား ယုံကြည်ရသော လမ်းကြောင်းမှ ထပ်မံ စစ်ဆေးပါ။\n"
            "• Two-Step Verification နှင့် Recovery Email ကို ဖွင့်ထားပါ။\n"
            "• သက်ဆိုင်ရာ မက်ဆေ့ချ်၊ username၊ public link နှင့် အချိန်များကို သိမ်းဆည်းထားပါ။\n"
            "• အလွဲသုံးစားလုပ်သော အကောင့်များကို Telegram ၏ တရားဝင် Report စနစ်ဖြင့် တိုင်ကြားပါ။\n\n"
            "T.I.A သည် ကိုယ်ပိုင်အကောင့်များကို ဝင်ရောက်နိုင်ခြင်း မရှိသလို ငွေကြေး/အကောင့် ပြန်ရမည်ဟု အာမမခံနိုင်ပါ။"
        ),
        "choose_cat": "📝 *တိုင်ကြားစာ ပေးပို့ရန်*\n\nတိုင်ကြားလိုသော အမျိုးအစားကို ရွေးချယ်ပါ:",
        "cat_selected": (
            "အမျိုးအစား: *{cat}*\n\n"
            "ဖြစ်စဉ် အသေးစိတ်ကို ရေးသားပါ။ သက်ဆိုင်ရာ public username/link နှင့် ခန့်မှန်းရက်စွဲ ပါဝင်နိုင်ပါသည်။\n\n"
            "Password၊ login code၊ session string၊ ကိုယ်ရေးလိပ်စာ သို့မဟုတ် မသက်ဆိုင်သော ကိုယ်ရေးအချက်အလက်များ မထည့်ပါနှင့်။"
        ),
        "details_short": "အကြောင်းအရာကို အနည်းဆုံး စာလုံး ၁၀ လုံး ဖြည့်စွက် ရေးသားပေးပါ။",
        "details_long": "အကြောင်းအရာကို စာလုံး ၃,၀၀၀ အတွင်း အကျဉ်းချုပ် ရေးသားပေးပါ။",
        "ask_evidence": (
            "သက်သေအဖြစ် ဓာတ်ပုံ (screenshot)၊ ဖိုင် သို့မဟုတ် public URL တစ်ခုခု ပေးပို့နိုင်ပါသည်။\n"
            "သက်သေ မရှိပါက `skip` ဟု ရိုက်ထည့်ပါ။ လျှို့ဝှက်အချက်အလက်များ မပို့ပါနှင့်။"
        ),
        "invalid_evidence": "Screenshot၊ Document၊ Public URL တစ်ခုခု ပို့ပါ သို့မဟုတ် `skip` ဟု ရိုက်ထည့်ပါ။",
        "report_done": (
            "✅ တိုင်ကြားစာ လက်ခံရရှိပါပြီ။\n\n"
            "Case ID: `{case_id}`\n"
            "အခြေအနေ (Status): *RECEIVED*\n\n"
            "Case အခြေအနေ ပြန်စစ်ရန် ဤ Case ID ကို သိမ်းဆည်းထားပါ။ တိုင်ကြားချက် လက်ခံရုံဖြင့် အတည်ပြုပြီးဟု မဆိုလိုပါ။"
        ),
        "cancelled": "ပယ်ဖျက်လိုက်ပါပြီ။ ပင်မမီနူးသို့ ပြန်သွားရန် `/start` ကို အသုံးပြုပါ။",
        "no_cases": "သင် တင်သွင်းထားသော တိုင်ကြားချက် မရှိသေးပါ။",
        "mycases_title": "*သင် တင်သွင်းထားသော တိုင်ကြားချက်များ*",
        "status_usage": "အသုံးပြုပုံ: `/status TIA-2026-0001`",
        "case_not_found_or_denied": "Case ကို ရှာမတွေ့ပါ သို့မဟုတ် ကြည့်ရှုခွင့် မရှိပါ။",
        "case_not_found": "Case ကို ရှာမတွေ့ပါ။",
        "access_denied": "⛔ ဤလုပ်ဆောင်ချက်ကို ခွင့်မပြုပါ။",
        "join_prompt": "👤 *အဖွဲ့ဝင် လျှောက်လွှာ*\n\nT.I.A သို့ အဘယ်ကြောင့် ဝင်ရောက်လိုကြောင်းနှင့် မည်သည့်ကျွမ်းကျင်မှု/အတွေ့အကြုံများ ဖြည့်ဆည်းပေးနိုင်ကြောင်း အကျဉ်းချုပ် ရေးသားပါ။",
        "join_done": "✅ သင့်အဖွဲ့ဝင် လျှောက်လွှာကို စစ်ဆေးရန် တင်သွင်းပြီးပါပြီ။",
        "not_member": "သင်သည် အတည်ပြုထားသော T.I.A အဖွဲ့ဝင် မဟုတ်သေးပါ (တိုင်ကြားစာများကိုမူ ပုံမှန် ပေးပို့နိုင်ပါသည်)။",
        "no_cases_staff": "Case မှတ်တမ်း မရှိသေးပါ။",
        "founder_only_approve": "⛔ Founder & Director General သာ အဖွဲ့ဝင်များကို အတည်ပြုနိုင်ပါသည်။",
        "approve_usage": "အသုံးပြုပုံ: `/approve USER_ID DEPARTMENT`\nဥပမာ: `/approve 123456789 Intelligence Division`",
        "invalid_uid": "USER_ID သည် ဂဏန်း (numeric Telegram ID) ဖြစ်ရပါမည်။",
        "invalid_dept": "Department မမှန်ပါ။ ရွေးချယ်ရန်: ",
        "member_not_found": "ထို User ID အတွက် အဖွဲ့ဝင် လျှောက်လွှာ မတွေ့ပါ။",
        "approved_notify": "✅ သင့် T.I.A အဖွဲ့ဝင် လျှောက်လွှာကို အတည်ပြုပြီးပါပြီ။\nဌာန (Department): {dept}\nရာထူး (Rank): Trainee Officer",
        "approved_done": "✅ {uid} ကို {dept} ဌာနအတွက် အတည်ပြုပြီးပါပြီ။",
        "founder_only_assign": "⛔ Founder & Director General သာ Case များကို တာဝန်ပေးအပ်နိုင်ပါသည်။",
        "assign_usage": "အသုံးပြုပုံ: `/assign CASE_ID STAFF_USER_ID`",
        "invalid_staff_id": "STAFF_USER_ID သည် ဂဏန်း ဖြစ်ရပါမည်။",
        "not_approved_member": "ထို User သည် အတည်ပြုထားသော အဖွဲ့ဝင် မဟုတ်ပါ။",
        "assigned_notify": "📂 Case တာဝန်ပေးအပ်ခြင်း: `{cid}`\nအခြေအနေ ကြည့်ရန် `/status {cid}` ကို အသုံးပြုပါ။",
        "assigned_done": "✅ `{cid}` ကို `{uid}` ထံ တာဝန်ပေးအပ်ပြီးပါပြီ။",
        "founder_only_alert": "⛔ Founder & Director General သာ Public Alert ထုတ်ပြန်နိုင်ပါသည်။",
        "alert_disabled": "Public alerts ပိတ်ထားပါသည်။ အရင်ဆုံး `PUBLIC_CHANNEL` နှင့် `ENABLE_PUBLIC_ALERTS=true` ကို သတ်မှတ်ပါ။",
        "alert_usage": "အသုံးပြုပုံ: `/alert SEVERITY message...`\nSeverity: `INFO`, `WARNING`, `HIGH`",
        "invalid_severity": "Severity သည် `INFO`, `WARNING` သို့မဟုတ် `HIGH` ဖြစ်ရပါမည်။",
        "alert_header": "🛡️ *T.I.A COMMUNITY SECURITY ALERT*\nအဆင့် (Severity): *{sev}*\n\n{body}\n\n_လွတ်လပ်သော အသိုင်းအဝိုင်း သတိပေးချက်ဖြစ်သည်။ အရေးယူခြင်းမပြုမီ သတင်းအချက်အလက်ကို ထပ်မံ စစ်ဆေးပါ။_",
    },
    "en": {
        "start": (
            "🛡️ *{org}*\n\n"
            "Hello *{name}* 👋\n"
            "I am **TIA Bot**, a community cyber-protection and incident reporting bot.\n\n"
            "📌 *What you can use this bot for:*\n"
            "• 🚨 *Submit a Report:* Report scams/fraud, fake accounts, phishing links, "
            "suspicious bots/channels, and account security issues.\n"
            "• 🔎 *Check Case Status:* View your submitted reports and track case status.\n"
            "• 🛡️ *Safety Guide:* Learn practical steps to keep your Telegram account safe.\n"
            "• 👤 *Apply for Membership:* Apply to join T.I.A.\n\n"
            "🌐 Use `/lang` or the button below to switch language.\n"
            "_T.I.A is independent and is not affiliated with Telegram or any government agency._"
        ),
        "lang_choose": "🌐 *Choose Language (ဘာသာစကား ရွေးပါ)*:",
        "lang_updated": "✅ Language updated to *English*.",
        "help": (
            "/start — Open main menu\n"
            "/lang — Switch language (Myanmar / English)\n"
            "/report — Submit a report (open to everyone)\n"
            "/mycases — Your submitted cases\n"
            "/status CASE_ID — Check case status\n"
            "/profile — Your member profile\n"
            "/dashboard — Staff / Admin dashboard\n"
            "/cases — Recent cases (Staff/Admin)\n"
            "/stats — Organization statistics (Staff/Admin)\n"
            "/approve USER_ID DEPARTMENT — Approve member (Founder)\n"
            "/assign CASE_ID STAFF_ID — Assign case (Founder)\n"
            "/alert SEVERITY message — Publish alert (Founder)\n\n"
            "Never send passwords, login codes, session strings, recovery codes, or payment-card details."
        ),
        "safety": (
            "🛡️ *Telegram Safety Guide*\n\n"
            "• Never share Telegram login codes, passwords, or session strings.\n"
            "• Do not open unexpected login or payment links.\n"
            "• Verify identities through a separate trusted channel.\n"
            "• Enable Two-Step Verification and a recovery email.\n"
            "• Preserve relevant messages, usernames, public links, and timestamps.\n"
            "• Report abusive accounts through Telegram's official reporting tools.\n\n"
            "T.I.A cannot access private accounts or guarantee recovery of funds/accounts."
        ),
        "choose_cat": "📝 *Submit a Report*\n\nChoose the report category:",
        "cat_selected": (
            "Category: *{cat}*\n\n"
            "Describe what happened. Include public usernames/links and approximate date if known.\n\n"
            "Do not include passwords, login codes, session strings, private addresses, or unrelated personal data."
        ),
        "details_short": "Please provide at least 10 characters describing the issue.",
        "details_long": "Please keep the description under 3,000 characters.",
        "ask_evidence": (
            "You may now send one supporting screenshot, document, or public URL as evidence.\n"
            "Or type `skip` if you have no evidence. Do not send sensitive credentials."
        ),
        "invalid_evidence": "Send a screenshot, document, public URL, or type skip.",
        "report_done": (
            "✅ Report received.\n\n"
            "Case ID: `{case_id}`\n"
            "Status: *RECEIVED*\n\n"
            "Keep this Case ID to check progress. Submission does not mean the allegation is verified."
        ),
        "cancelled": "Cancelled. Use /start to return to the menu.",
        "no_cases": "You have no submitted cases yet.",
        "mycases_title": "*Your recent cases*",
        "status_usage": "Usage: `/status TIA-2026-0001`",
        "case_not_found_or_denied": "Case not found or you do not have permission to view it.",
        "case_not_found": "Case not found.",
        "access_denied": "⛔ Access denied.",
        "join_prompt": "👤 *Membership Application*\n\nTell us briefly why you want to join T.I.A and what skills or experience you can contribute.",
        "join_done": "✅ Your membership application has been submitted for review.",
        "not_member": "You are not an approved T.I.A member (you can still submit reports normally).",
        "no_cases_staff": "No cases yet.",
        "founder_only_approve": "⛔ Only the Founder & Director General can approve members.",
        "approve_usage": "Usage: `/approve USER_ID DEPARTMENT`\nExample: `/approve 123456789 Intelligence Division`",
        "invalid_uid": "USER_ID must be a numeric Telegram ID.",
        "invalid_dept": "Invalid department. Choose one of: ",
        "member_not_found": "No membership application found for that user ID.",
        "approved_notify": "✅ Your T.I.A membership application was approved.\nDepartment: {dept}\nRank: Trainee Officer",
        "approved_done": "✅ Approved {uid} for {dept}.",
        "founder_only_assign": "⛔ Only the Founder & Director General can assign cases.",
        "assign_usage": "Usage: `/assign CASE_ID STAFF_USER_ID`",
        "invalid_staff_id": "STAFF_USER_ID must be numeric.",
        "not_approved_member": "That user is not an approved member.",
        "assigned_notify": "📂 Case assigned: `{cid}`\nUse `/status {cid}` to view permitted status.",
        "assigned_done": "✅ Assigned `{cid}` to `{uid}`.",
        "founder_only_alert": "⛔ Only the Founder & Director General can publish alerts.",
        "alert_disabled": "Public alerts are disabled. Configure PUBLIC_CHANNEL and ENABLE_PUBLIC_ALERTS=true first.",
        "alert_usage": "Usage: `/alert SEVERITY message...`\nSeverity: `INFO`, `WARNING`, `HIGH`",
        "invalid_severity": "Severity must be `INFO`, `WARNING`, or `HIGH`.",
        "alert_header": "🛡️ *T.I.A COMMUNITY SECURITY ALERT*\nSeverity: *{sev}*\n\n{body}\n\n_Independent community advisory. Verify information before acting._",
    },
}


def normalize_lang(lang: str | None) -> str:
    return lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANG


async def get_user_lang(user_id: int) -> str:
    try:
        doc = await db.db.users.find_one({"user_id": user_id}, {"lang": 1})
        return normalize_lang((doc or {}).get("lang"))
    except Exception:
        return DEFAULT_LANG


async def set_user_lang(user_id: int, lang: str) -> str:
    clean_lang = normalize_lang(lang)
    try:
        await db.db.users.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id, "lang": clean_lang, "last_seen": db.utcnow()}},
            upsert=True,
        )
    except Exception:
        pass
    return clean_lang


def msg(lang: str, key: str, **kwargs) -> str:
    lang_code = normalize_lang(lang)
    template = MESSAGES[lang_code][key]
    return template.format(**kwargs) if kwargs else template


def category_label(cat_item: dict, lang: str) -> str:
    lang_code = normalize_lang(lang)
    return cat_item.get(lang_code) or cat_item["key"]


def is_founder(user_id: int) -> bool:
    return user_id == FOUNDER_ID


async def member_record(user_id: int):
    try:
        return await db.get_member(user_id)
    except Exception:
        return None


async def is_staff(user_id: int) -> bool:
    if is_founder(user_id) or user_id in ADMIN_IDS:
        return True
    member = await member_record(user_id)
    return bool(member and member.get("approved") and member.get("role") in ("staff", "admin"))


async def is_approved_member(user_id: int) -> bool:
    if is_founder(user_id):
        return True
    member = await member_record(user_id)
    return bool((member or {}).get("approved"))


def user_label(user):
    return f"@{user.username}" if user.username else f"user_id:{user.id}"


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🇲🇲 မြန်မာ (Myanmar)", callback_data="setlang:my"),
                InlineKeyboardButton("🇬🇧 English", callback_data="setlang:en"),
            ]
        ]
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not update.effective_message:
        return
    lang = DEFAULT_LANG
    try:
        existing = await db.db.users.find_one({"user_id": user.id}, {"lang": 1})
        lang = normalize_lang((existing or {}).get("lang"))
        await db.db.users.update_one(
            {"user_id": user.id},
            {
                "$set": {
                    "user_id": user.id,
                    "username": user.username,
                    "first_name": user.first_name,
                    "lang": lang,
                    "last_seen": db.utcnow(),
                }
            },
            upsert=True,
        )
    except Exception:
        pass
    staff = await is_staff(user.id)
    member = await is_approved_member(user.id)
    display_name = user.first_name or user_label(user)
    await update.effective_message.reply_text(
        msg(lang, "start", org=ORGANIZATION_NAME, name=display_name),
        parse_mode="Markdown",
        reply_markup=main_menu(member, staff, lang),
    )


async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user or not update.effective_message:
        return
    if update.callback_query:
        await update.callback_query.answer()
    if context.args:
        choice = context.args[0].lower()
        if choice in ("my", "mm", "myanmar", "burmese"):
            lang = await set_user_lang(user.id, "my")
            await update.effective_message.reply_text(msg(lang, "lang_updated"), parse_mode="Markdown")
            return
        if choice in ("en", "eng", "english"):
            lang = await set_user_lang(user.id, "en")
            await update.effective_message.reply_text(msg(lang, "lang_updated"), parse_mode="Markdown")
            return
    lang = await get_user_lang(user.id)
    await update.effective_message.reply_text(
        msg(lang, "lang_choose"),
        parse_mode="Markdown",
        reply_markup=language_keyboard(),
    )


async def callback_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    chosen = q.data.split(":", 1)[1]
    lang = await set_user_lang(q.from_user.id, chosen)
    staff = await is_staff(q.from_user.id)
    member = await is_approved_member(q.from_user.id)
    display_name = q.from_user.first_name or user_label(q.from_user)
    await q.edit_message_text(
        f"{msg(lang, 'lang_updated')}\n\n{msg(lang, 'start', org=ORGANIZATION_NAME, name=display_name)}",
        parse_mode="Markdown",
        reply_markup=main_menu(member, staff, lang),
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    await update.effective_message.reply_text(msg(lang, "help"), parse_mode="Markdown")


async def safety(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    text = msg(lang, "safety")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown")
    else:
        await update.effective_message.reply_text(text, parse_mode="Markdown")


async def report_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    context.user_data.clear()
    context.user_data["lang"] = lang
    buttons = [
        [InlineKeyboardButton(category_label(c, lang), callback_data=f"cat:{i}")]
        for i, c in enumerate(CATEGORIES)
    ]
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            msg(lang, "choose_cat"),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
    else:
        await update.effective_message.reply_text(
            msg(lang, "choose_cat"),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )
    return REPORT_CATEGORY


async def report_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    lang = context.user_data.get("lang") or await get_user_lang(query.from_user.id)
    index = int(query.data.split(":")[1])
    cat_item = CATEGORIES[index]
    context.user_data["category"] = cat_item["key"]
    context.user_data["category_label"] = category_label(cat_item, lang)
    await query.edit_message_text(
        msg(lang, "cat_selected", cat=context.user_data["category_label"]),
        parse_mode="Markdown",
        reply_markup=cancel_keyboard(lang),
    )
    return REPORT_DETAILS


async def report_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang") or await get_user_lang(update.effective_user.id)
    details = (update.message.text or "").strip()
    if len(details) < 10:
        await update.message.reply_text(msg(lang, "details_short"))
        return REPORT_DETAILS
    if len(details) > 3000:
        await update.message.reply_text(msg(lang, "details_long"))
        return REPORT_DETAILS
    context.user_data["details"] = details
    await update.message.reply_text(
        msg(lang, "ask_evidence"),
        parse_mode="Markdown",
        reply_markup=cancel_keyboard(lang),
    )
    return REPORT_EVIDENCE


async def report_evidence(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang") or await get_user_lang(update.effective_user.id)
    evidence = None
    if update.message.text and update.message.text.strip().lower() == "skip":
        evidence = None
    elif update.message.photo:
        evidence = {"type": "photo", "file_id": update.message.photo[-1].file_id}
    elif update.message.document:
        evidence = {
            "type": "document",
            "file_id": update.message.document.file_id,
            "file_name": update.message.document.file_name,
        }
    elif update.message.text and update.message.text.startswith(("https://", "http://")):
        evidence = {"type": "url", "url": update.message.text[:1000]}
    else:
        await update.message.reply_text(msg(lang, "invalid_evidence"))
        return REPORT_EVIDENCE

    number = await db.next_case_number()
    case_id = f"TIA-{datetime.now(timezone.utc).year}-{number:04d}"
    user = update.effective_user
    doc = {
        "case_id": case_id,
        "reporter_id": user.id,
        "reporter_username": user.username,
        "category": context.user_data["category"],
        "details": context.user_data["details"],
        "evidence": evidence,
        "status": "RECEIVED",
        "priority": "UNASSESSED",
        "assigned_to": None,
        "created_at": db.utcnow(),
        "updated_at": db.utcnow(),
        "public_summary": None,
    }
    await db.create_case(doc)
    await db.audit(user.id, "CASE_SUBMITTED", {"case_id": case_id, "category": doc["category"]})
    await update.message.reply_text(
        msg(lang, "report_done", case_id=case_id),
        parse_mode="Markdown",
        reply_markup=main_menu(await is_approved_member(user.id), await is_staff(user.id), lang),
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = context.user_data.get("lang") or await get_user_lang(user_id)
    context.user_data.clear()
    text = msg(lang, "cancelled")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown")
    else:
        await update.effective_message.reply_text(text, parse_mode="Markdown")
    return ConversationHandler.END


async def mycases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    lang = await get_user_lang(update.effective_user.id)
    cursor = (
        db.db.cases.find({"reporter_id": update.effective_user.id})
        .sort("created_at", -1)
        .limit(10)
    )
    docs = await cursor.to_list(length=10)
    if not docs:
        await update.effective_message.reply_text(msg(lang, "no_cases"))
        return
    lines = [msg(lang, "mycases_title")]
    for c in docs:
        lines.append(f"• `{c['case_id']}` — *{c['status']}* ({c['category']})")
    await update.effective_message.reply_text("\n".join(lines), parse_mode="Markdown")


async def case_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    if not context.args:
        await update.effective_message.reply_text(msg(lang, "status_usage"), parse_mode="Markdown")
        return
    cid = context.args[0].upper()
    c = await db.safe_case(cid)
    staff = await is_staff(update.effective_user.id)
    if not c or (c["reporter_id"] != update.effective_user.id and not staff):
        await update.effective_message.reply_text(msg(lang, "case_not_found_or_denied"))
        return
    created = c["created_at"].strftime("%Y-%m-%d %H:%M UTC")
    if lang == "my":
        body = (
            f"*{c['case_id']}*\n"
            f"အမျိုးအစား: {c['category']}\n"
            f"အခြေအနေ (Status): *{c['status']}*\n"
            f"ဦးစားပေးအဆင့်: {c.get('priority', 'UNASSESSED')}\n"
            f"တင်သွင်းချိန်: {created}"
        )
    else:
        body = (
            f"*{c['case_id']}*\n"
            f"Category: {c['category']}\n"
            f"Status: *{c['status']}*\n"
            f"Priority: {c.get('priority', 'UNASSESSED')}\n"
            f"Created: {created}"
        )
    await update.effective_message.reply_text(
        body,
        parse_mode="Markdown",
        reply_markup=case_actions(cid, staff, lang),
    )


async def join_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = await get_user_lang(q.from_user.id)
    context.user_data["lang"] = lang
    await q.edit_message_text(
        msg(lang, "join_prompt"),
        parse_mode="Markdown",
        reply_markup=cancel_keyboard(lang),
    )
    return JOIN_REASON


async def join_submit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = context.user_data.get("lang") or await get_user_lang(update.effective_user.id)
    reason = (update.message.text or "").strip()[:1500]
    u = update.effective_user
    await db.db.members.update_one(
        {"user_id": u.id},
        {
            "$set": {
                "user_id": u.id,
                "username": u.username,
                "first_name": u.first_name,
                "application": reason,
                "approved": False,
                "application_status": "PENDING",
                "applied_at": db.utcnow(),
            }
        },
        upsert=True,
    )
    await db.audit(u.id, "MEMBERSHIP_APPLIED")
    await update.message.reply_text(msg(lang, "join_done"))
    context.user_data.clear()
    return ConversationHandler.END


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    lang = await get_user_lang(update.effective_user.id)
    m = await member_record(update.effective_user.id)
    if not m or not m.get("approved"):
        await update.effective_message.reply_text(msg(lang, "not_member"))
        return
    name = m.get("first_name", "Member")
    rank = m.get("rank", "Trainee Officer")
    dept = m.get("department", "Unassigned")
    if lang == "my":
        text = (
            "🪪 *အဖွဲ့ဝင် ကိုယ်ရေးအချက်အလက်*\n"
            f"အမည်: {name}\n"
            f"ရာထူး: {rank}\n"
            f"ဌာန: {dept}\n"
            "အခြေအနေ: ACTIVE"
        )
    else:
        text = (
            "🪪 *Member Profile*\n"
            f"Name: {name}\n"
            f"Rank: {rank}\n"
            f"Department: {dept}\n"
            "Status: ACTIVE"
        )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    lang = await get_user_lang(update.effective_user.id)
    if not await is_staff(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "access_denied"))
        return
    total = await db.db.cases.count_documents({})
    received = await db.db.cases.count_documents({"status": "RECEIVED"})
    review = await db.db.cases.count_documents({"status": "UNDER_REVIEW"})
    resolved = await db.db.cases.count_documents({"status": "RESOLVED"})
    pending_members = await db.db.members.count_documents({"approved": False})
    if lang == "my":
        text = (
            "⚙️ *T.I.A Staff / Admin ထိန်းချုပ်ခန်း*\n\n"
            f"စုစုပေါင်း Case များ: {total}\n"
            f"လက်ခံရရှိပြီး: {received}\n"
            f"စစ်ဆေးနေဆဲ: {review}\n"
            f"ဖြေရှင်းပြီး: {resolved}\n"
            f"စောင့်ဆိုင်းဆဲ အဖွဲ့ဝင်လျှောက်လွှာ: {pending_members}\n\n"
            "Case များ ကြည့်ရန် `/cases` ကို သုံးပါ။ Founder အနေဖြင့် `/approve`, `/assign`, `/alert` တို့ကို သုံးနိုင်ပါသည်။"
        )
    else:
        text = (
            "⚙️ *T.I.A Staff Dashboard*\n\n"
            f"Total cases: {total}\n"
            f"Received: {received}\n"
            f"Under review: {review}\n"
            f"Resolved: {resolved}\n"
            f"Pending membership applications: {pending_members}\n\n"
            "Use /cases to review recent cases. Founder can use /approve, /assign and /alert."
        )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def cases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    lang = await get_user_lang(update.effective_user.id)
    if not await is_staff(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "access_denied"))
        return
    docs = await db.db.cases.find({}).sort("created_at", -1).limit(10).to_list(length=10)
    if not docs:
        await update.effective_message.reply_text(msg(lang, "no_cases_staff"))
        return
    for c in docs:
        reporter = c.get("reporter_username") or c["reporter_id"]
        if lang == "my":
            text = (
                f"*{c['case_id']}*\n"
                f"အမျိုးအစား: {c['category']}\n"
                f"အခြေအနေ: {c['status']}\n"
                f"တိုင်ကြားသူ: {reporter}"
            )
        else:
            text = (
                f"*{c['case_id']}*\n"
                f"{c['category']}\n"
                f"Status: {c['status']}\n"
                f"Reporter: {reporter}"
            )
        await update.effective_message.reply_text(
            text,
            parse_mode="Markdown",
            reply_markup=case_actions(c["case_id"], True, lang),
        )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    lang = await get_user_lang(update.effective_user.id)
    if not await is_staff(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "access_denied"))
        return
    members = await db.db.members.count_documents({"approved": True})
    users = await db.db.users.count_documents({})
    cases_total = await db.db.cases.count_documents({})
    if lang == "my":
        text = (
            "📊 *အဖွဲ့အစည်း စာရင်းအင်းများ*\n"
            f"မှတ်ပုံတင်ထားသော အသုံးပြုသူများ: {users}\n"
            f"အတည်ပြုပြီး အဖွဲ့ဝင်များ: {members}\n"
            f"စုစုပေါင်း တိုင်ကြားချက်များ: {cases_total}"
        )
    else:
        text = (
            "📊 *Organization Statistics*\n"
            f"Registered users: {users}\n"
            f"Approved members: {members}\n"
            f"Total reports: {cases_total}"
        )
    await update.effective_message.reply_text(text, parse_mode="Markdown")


async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    if not is_founder(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "founder_only_approve"))
        return
    if not context.args or len(context.args) < 2:
        await update.effective_message.reply_text(msg(lang, "approve_usage"), parse_mode="Markdown")
        return
    try:
        uid = int(context.args[0])
    except ValueError:
        await update.effective_message.reply_text(msg(lang, "invalid_uid"))
        return
    department = " ".join(context.args[1:])
    if department not in DEPARTMENTS:
        await update.effective_message.reply_text(msg(lang, "invalid_dept") + "; ".join(DEPARTMENTS))
        return
    result = await db.db.members.update_one(
        {"user_id": uid},
        {
            "$set": {
                "approved": True,
                "application_status": "APPROVED",
                "department": department,
                "rank": "Trainee Officer",
                "role": "staff",
                "approved_by": update.effective_user.id,
                "approved_at": db.utcnow(),
            }
        },
    )
    if not result.matched_count:
        await update.effective_message.reply_text(msg(lang, "member_not_found"))
        return
    await db.audit(update.effective_user.id, "MEMBER_APPROVED", {"user_id": uid, "department": department})
    target_lang = await get_user_lang(uid)
    try:
        await context.bot.send_message(uid, msg(target_lang, "approved_notify", dept=department))
    except Exception:
        pass
    await update.effective_message.reply_text(msg(lang, "approved_done", uid=uid, dept=department))


async def assign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    if not is_founder(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "founder_only_assign"))
        return
    if len(context.args) < 2:
        await update.effective_message.reply_text(msg(lang, "assign_usage"), parse_mode="Markdown")
        return
    cid = context.args[0].upper()
    try:
        uid = int(context.args[1])
    except ValueError:
        await update.effective_message.reply_text(msg(lang, "invalid_staff_id"))
        return
    member = await member_record(uid)
    if not member or not member.get("approved"):
        await update.effective_message.reply_text(msg(lang, "not_approved_member"))
        return
    result = await db.db.cases.update_one(
        {"case_id": cid},
        {"$set": {"assigned_to": uid, "status": "UNDER_REVIEW", "updated_at": db.utcnow()}},
    )
    if not result.matched_count:
        await update.effective_message.reply_text(msg(lang, "case_not_found"))
        return
    await db.audit(update.effective_user.id, "CASE_ASSIGNED", {"case_id": cid, "assigned_to": uid})
    target_lang = await get_user_lang(uid)
    try:
        await context.bot.send_message(uid, msg(target_lang, "assigned_notify", cid=cid), parse_mode="Markdown")
    except Exception:
        pass
    await update.effective_message.reply_text(msg(lang, "assigned_done", cid=cid, uid=uid), parse_mode="Markdown")


async def alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang = await get_user_lang(update.effective_user.id)
    if not is_founder(update.effective_user.id):
        await update.effective_message.reply_text(msg(lang, "founder_only_alert"))
        return
    if not ENABLE_PUBLIC_ALERTS or not PUBLIC_CHANNEL:
        await update.effective_message.reply_text(msg(lang, "alert_disabled"), parse_mode="Markdown")
        return
    if len(context.args) < 2:
        await update.effective_message.reply_text(msg(lang, "alert_usage"), parse_mode="Markdown")
        return
    severity = context.args[0].upper()
    if severity not in ("INFO", "WARNING", "HIGH"):
        await update.effective_message.reply_text(msg(lang, "invalid_severity"), parse_mode="Markdown")
        return
    body = " ".join(context.args[1:])[:2500]
    text = msg(lang, "alert_header", sev=severity, body=body)
    await context.bot.send_message(PUBLIC_CHANNEL, text, parse_mode="Markdown")
    await db.db.alerts.insert_one(
        {
            "severity": severity,
            "body": body,
            "published_by": update.effective_user.id,
            "created_at": db.utcnow(),
        }
    )
    await db.audit(update.effective_user.id, "PUBLIC_ALERT_PUBLISHED", {"severity": severity})


async def callback_case(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = await get_user_lang(q.from_user.id)
    action, cid = q.data.split(":", 1)
    c = await db.safe_case(cid)
    if not c:
        await q.edit_message_text(msg(lang, "case_not_found"))
        return
    staff = await is_staff(q.from_user.id)
    if c["reporter_id"] != q.from_user.id and not staff:
        await q.edit_message_text(msg(lang, "access_denied"))
        return
    if action == "resolve":
        if not staff:
            await q.edit_message_text(msg(lang, "access_denied"))
            return
        await db.db.cases.update_one(
            {"case_id": cid},
            {"$set": {"status": "RESOLVED", "updated_at": db.utcnow()}},
        )
        await db.audit(q.from_user.id, "CASE_RESOLVED", {"case_id": cid})
        c["status"] = "RESOLVED"
    if lang == "my":
        summary = (
            f"*{c['case_id']}*\n"
            f"အမျိုးအစား: {c['category']}\n"
            f"အခြေအနေ (Status): *{c['status']}*\n"
            f"ဦးစားပေးအဆင့်: {c.get('priority', 'UNASSESSED')}"
        )
    else:
        summary = (
            f"*{c['case_id']}*\n"
            f"Category: {c['category']}\n"
            f"Status: *{c['status']}*\n"
            f"Priority: {c.get('priority', 'UNASSESSED')}"
        )
    await q.edit_message_text(
        summary,
        parse_mode="Markdown",
        reply_markup=case_actions(cid, staff, lang),
    )


async def review_case(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    lang = await get_user_lang(q.from_user.id)
    cid = q.data.split(":", 1)[1]
    if not await is_staff(q.from_user.id):
        await q.edit_message_text(msg(lang, "access_denied"))
        return
    c = await db.safe_case(cid)
    if not c:
        await q.edit_message_text(msg(lang, "case_not_found"))
        return
    if lang == "my":
        text = (
            f"*CASE စစ်ဆေးရန်: {cid}*\n"
            f"အမျိုးအစား: {c['category']}\n\n"
            f"အသေးစိတ်:\n{c['details']}\n\n"
            f"အခြေအနေ: {c['status']}\n"
            f"တိုင်ကြားသူ ID: {c['reporter_id']}\n\n"
            "တာဝန်ပေးရန် `/assign CASE_ID STAFF_USER_ID` ကို အသုံးပြုပါ။"
        )
    else:
        text = (
            f"*CASE REVIEW: {cid}*\n"
            f"Category: {c['category']}\n\n"
            f"Description:\n{c['details']}\n\n"
            f"Status: {c['status']}\n"
            f"Reporter ID: {c['reporter_id']}\n\n"
            "Use /assign CASE_ID STAFF_USER_ID to assign this case."
        )
    await q.edit_message_text(text, parse_mode="Markdown")


def register_handlers(app: Application):
    report_conv = ConversationHandler(
        entry_points=[
            CommandHandler("report", report_start),
            CallbackQueryHandler(report_start, pattern="^(report|report_new)$"),
        ],
        states={
            REPORT_CATEGORY: [CallbackQueryHandler(report_category, pattern="^cat:\\d+$")],
            REPORT_DETAILS: [MessageHandler(filters.TEXT & ~filters.COMMAND, report_details)],
            REPORT_EVIDENCE: [
                MessageHandler(
                    (filters.PHOTO | filters.Document.ALL | filters.TEXT) & ~filters.COMMAND,
                    report_evidence,
                )
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )
    join_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(join_start, pattern="^join$")],
        states={JOIN_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, join_submit)]},
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel, pattern="^cancel$"),
        ],
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("lang", lang_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("mycases", mycases))
    app.add_handler(CommandHandler("status", case_status))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("dashboard", dashboard))
    app.add_handler(CommandHandler("cases", cases))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("approve", approve))
    app.add_handler(CommandHandler("assign", assign))
    app.add_handler(CommandHandler("alert", alert))
    app.add_handler(report_conv)
    app.add_handler(join_conv)
    app.add_handler(CallbackQueryHandler(lang_command, pattern="^open_lang$"))
    app.add_handler(CallbackQueryHandler(callback_language, pattern="^setlang:(my|en)$"))
    app.add_handler(CallbackQueryHandler(safety, pattern="^safety$"))
    app.add_handler(CallbackQueryHandler(mycases, pattern="^mycases$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    app.add_handler(CallbackQueryHandler(dashboard, pattern="^dashboard$"))
    app.add_handler(CallbackQueryHandler(callback_case, pattern="^(case|resolve):"))
    app.add_handler(CallbackQueryHandler(review_case, pattern="^review:"))

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

SUPPORTED_LANGUAGES = ("my", "en")
DEFAULT_LANG = "my"

BUTTON_LABELS = {
    "my": {
        "report": "📝 တိုင်ကြားစာ ပေးပို့ရန်",
        "mycases": "🔎 Case အခြေအနေ ကြည့်ရန်",
        "safety": "🛡️ လုံခြုံရေး လမ်းညွှန်",
        "join": "👤 အဖွဲ့ဝင် လျှောက်ထားရန်",
        "profile": "🪪 ကျွန်ုပ်၏ Profile",
        "dashboard": "⚙️ Staff / Admin ထိန်းချုပ်ခန်း",
        "lang": "🌐 ဘာသာစကား / Language",
        "cancel": "❌ ပယ်ဖျက်ရန်",
        "refresh": "🔄 ပြန်လည်စစ်ဆေးရန်",
        "review": "👁 စစ်ဆေးရန်",
        "resolve": "✅ ဖြေရှင်းပြီး",
    },
    "en": {
        "report": "📝 Submit a Report",
        "mycases": "🔎 Check Case Status",
        "safety": "🛡️ Safety Guide",
        "join": "👤 Apply for Membership",
        "profile": "🪪 My Profile",
        "dashboard": "⚙️ Staff Dashboard",
        "lang": "🌐 Language / ဘာသာစကား",
        "cancel": "❌ Cancel",
        "refresh": "🔄 Refresh",
        "review": "👁 Review",
        "resolve": "✅ Resolve",
    },
}


def _normalize_lang(lang: str | None) -> str:
    return lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANG


def _label(lang: str | None, key: str) -> str:
    return BUTTON_LABELS[_normalize_lang(lang)][key]


def main_menu(is_member: bool = False, is_staff: bool = False, lang: str = DEFAULT_LANG) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(_label(lang, "report"), callback_data="report")],
        [InlineKeyboardButton(_label(lang, "mycases"), callback_data="mycases")],
        [InlineKeyboardButton(_label(lang, "safety"), callback_data="safety")],
    ]
    if not is_member:
        rows.append([InlineKeyboardButton(_label(lang, "join"), callback_data="join")])
    if is_member:
        rows.append([InlineKeyboardButton(_label(lang, "profile"), callback_data="profile")])
    if is_staff:
        rows.append([InlineKeyboardButton(_label(lang, "dashboard"), callback_data="dashboard")])
    rows.append([InlineKeyboardButton(_label(lang, "lang"), callback_data="open_lang")])
    return InlineKeyboardMarkup(rows)


def cancel_keyboard(lang: str = DEFAULT_LANG) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(_label(lang, "cancel"), callback_data="cancel")]]
    )


def case_actions(case_id: str, is_staff: bool, lang: str = DEFAULT_LANG) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(_label(lang, "refresh"), callback_data=f"case:{case_id}")]]
    if is_staff:
        rows.append(
            [
                InlineKeyboardButton(_label(lang, "review"), callback_data=f"review:{case_id}"),
                InlineKeyboardButton(_label(lang, "resolve"), callback_data=f"resolve:{case_id}"),
            ]
        )
    return InlineKeyboardMarkup(rows)

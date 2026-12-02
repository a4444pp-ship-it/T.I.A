from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def main_menu(is_member=False, is_staff=False):
    rows = [
        [InlineKeyboardButton("📝 Submit a Report", callback_data="report")],
        [InlineKeyboardButton("🔎 Check Case Status", callback_data="mycases")],
        [InlineKeyboardButton("🛡️ Safety Guide", callback_data="safety")],
    ]
    if not is_member:
        rows.append([InlineKeyboardButton("👤 Apply for Membership", callback_data="join")])
    if is_member:
        rows.append([InlineKeyboardButton("🪪 My Profile", callback_data="profile")])
    if is_staff:
        rows.append([InlineKeyboardButton("⚙️ Staff Dashboard", callback_data="dashboard")])
    return InlineKeyboardMarkup(rows)

def cancel_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data="cancel")]])

def case_actions(case_id: str, is_staff: bool):
    rows = [[InlineKeyboardButton("🔄 Refresh", callback_data=f"case:{case_id}")]]
    if is_staff:
        rows.append([
            InlineKeyboardButton("👁 Review", callback_data=f"review:{case_id}"),
            InlineKeyboardButton("✅ Resolve", callback_data=f"resolve:{case_id}")
        ])
    return InlineKeyboardMarkup(rows)

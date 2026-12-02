from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, MessageHandler,
    ConversationHandler, ContextTypes, filters
)
from . import db
from .config import FOUNDER_ID, ADMIN_IDS, ORGANIZATION_NAME, PUBLIC_CHANNEL, ENABLE_PUBLIC_ALERTS
from .keyboards import main_menu, cancel_keyboard, case_actions

REPORT_CATEGORY, REPORT_DETAILS, REPORT_EVIDENCE = range(3)
JOIN_REASON = 3

DEPARTMENTS = [
    "Directorate", "Intelligence Division", "Cyber Investigation Division",
    "Cyber Security Division", "Threat Analysis Division", "Public Protection Division"
]
RANKS = [
    "Founder & Director General", "Deputy Director", "Chief Intelligence Officer",
    "Division Director", "Senior Officer", "Intelligence Officer",
    "Junior Officer", "Trainee Officer"
]
CATEGORIES = ["Scam / Fraud", "Fake Account / Impersonation", "Phishing Link",
              "Suspicious Bot / Channel", "Account Security", "Other"]

def is_founder(user_id: int) -> bool:
    return user_id == FOUNDER_ID

async def member_record(user_id: int):
    return await db.get_member(user_id)

async def is_staff(user_id: int) -> bool:
    if is_founder(user_id) or user_id in ADMIN_IDS:
        return True
    member = await member_record(user_id)
    return bool(member and member.get("approved") and member.get("role") in ("staff", "admin"))

async def is_approved_member(user_id: int) -> bool:
    return is_founder(user_id) or bool((await member_record(user_id)) or {}).get("approved")

def user_label(user):
    return f"@{user.username}" if user.username else f"user_id:{user.id}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await db.db.users.update_one(
        {"user_id": user.id},
        {"$set": {"user_id": user.id, "username": user.username, "first_name": user.first_name,
                  "last_seen": db.utcnow()}},
        upsert=True
    )
    staff = await is_staff(user.id)
    member = await is_approved_member(user.id)
    await update.message.reply_text(
        f"🛡️ *{ORGANIZATION_NAME}*\n\n"
        "Independent community cyber-protection and reporting service.\n\n"
        "Use the menu below to submit a report, check a case, or learn how to stay safe.\n"
        "_T.I.A is independent and is not affiliated with Telegram or any government agency._",
        parse_mode="Markdown", reply_markup=main_menu(member, staff)
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start — Open main menu\n/report — Submit a report\n/mycases — Your submitted cases\n"
        "/profile — Your member profile\n/dashboard — Staff dashboard\n/cases — Recent cases (staff)\n"
        "/stats — Organization statistics (staff)\n\n"
        "Never send passwords, login codes, session strings, recovery codes, or payment-card details."
    )

async def safety(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🛡️ *Telegram Safety Guide*\n\n"
        "• Never share Telegram login codes, passwords, or session strings.\n"
        "• Do not open unexpected login or payment links.\n"
        "• Verify identities through a separate trusted channel.\n"
        "• Enable Two-Step Verification and a recovery email.\n"
        "• Preserve relevant messages, usernames, public links, and timestamps.\n"
        "• Report abusive accounts through Telegram's official reporting tools.\n\n"
        "T.I.A cannot access private accounts or guarantee recovery of funds/accounts."
    )
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, parse_mode="Markdown")

async def report_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    buttons = [[InlineKeyboardButton(c, callback_data=f"cat:{i}")] for i, c in enumerate(CATEGORIES)]
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("📝 *Submit a Report*\n\nChoose the report category:",
                                  parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons))
    return REPORT_CATEGORY

async def report_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    index = int(query.data.split(":")[1])
    context.user_data["category"] = CATEGORIES[index]
    await query.edit_message_text(
        f"Category: *{CATEGORIES[index]}*\n\nDescribe what happened. Include public usernames/links and approximate date if known.\n\n"
        "Do not include passwords, login codes, session strings, private addresses, or unrelated personal data.",
        parse_mode="Markdown", reply_markup=cancel_keyboard()
    )
    return REPORT_DETAILS

async def report_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    details = (update.message.text or "").strip()
    if len(details) < 10:
        await update.message.reply_text("Please provide at least 10 characters describing the issue.")
        return REPORT_DETAILS
    if len(details) > 3000:
        await update.message.reply_text("Please keep the description under 3,000 characters.")
        return REPORT_DETAILS
    context.user_data["details"] = details
    await update.message.reply_text(
        "You may now send one supporting screenshot, document, or public URL as evidence.\n"
        "Or type `skip` if you have no evidence. Do not send sensitive credentials.",
        parse_mode="Markdown", reply_markup=cancel_keyboard()
    )
    return REPORT_EVIDENCE

async def report_evidence(update: Update, context: ContextTypes.DEFAULT_TYPE):
    evidence = None
    if update.message.text and update.message.text.strip().lower() == "skip":
        evidence = None
    elif update.message.photo:
        evidence = {"type": "photo", "file_id": update.message.photo[-1].file_id}
    elif update.message.document:
        evidence = {"type": "document", "file_id": update.message.document.file_id,
                    "file_name": update.message.document.file_name}
    elif update.message.text and update.message.text.startswith(("https://", "http://")):
        evidence = {"type": "url", "url": update.message.text[:1000]}
    else:
        await update.message.reply_text("Send a screenshot, document, public URL, or type skip.")
        return REPORT_EVIDENCE

    number = await db.next_case_number()
    case_id = f"TIA-{datetime.now(timezone.utc).year}-{number:04d}"
    user = update.effective_user
    doc = {
        "case_id": case_id, "reporter_id": user.id,
        "reporter_username": user.username, "category": context.user_data["category"],
        "details": context.user_data["details"], "evidence": evidence,
        "status": "RECEIVED", "priority": "UNASSESSED", "assigned_to": None,
        "created_at": db.utcnow(), "updated_at": db.utcnow(),
        "public_summary": None
    }
    await db.create_case(doc)
    await db.audit(user.id, "CASE_SUBMITTED", {"case_id": case_id, "category": doc["category"]})
    await update.message.reply_text(
        f"✅ Report received.\n\nCase ID: `{case_id}`\nStatus: RECEIVED\n\n"
        "Keep this Case ID to check progress. Submission does not mean the allegation is verified.",
        parse_mode="Markdown", reply_markup=main_menu(await is_approved_member(user.id), await is_staff(user.id))
    )
    context.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Cancelled. Use /start to return to the menu.")
    else:
        await update.message.reply_text("Cancelled. Use /start to return to the menu.")
    return ConversationHandler.END

async def mycases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cursor = db.db.cases.find({"reporter_id": update.effective_user.id}).sort("created_at", -1).limit(10)
    docs = await cursor.to_list(length=10)
    if not docs:
        await update.effective_message.reply_text("You have no submitted cases yet.")
        return
    lines = ["*Your recent cases*"]
    for c in docs:
        lines.append(f"• `{c['case_id']}` — {c['status']} ({c['category']})")
    await update.effective_message.reply_text("\n".join(lines), parse_mode="Markdown")

async def case_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /status TIA-2026-0001")
        return
    cid = context.args[0].upper()
    c = await db.safe_case(cid)
    if not c or (c["reporter_id"] != update.effective_user.id and not await is_staff(update.effective_user.id)):
        await update.message.reply_text("Case not found or you do not have permission to view it.")
        return
    await update.message.reply_text(
        f"*{c['case_id']}*\nCategory: {c['category']}\nStatus: *{c['status']}*\n"
        f"Priority: {c.get('priority', 'UNASSESSED')}\nCreated: {c['created_at'].strftime('%Y-%m-%d %H:%M UTC')}",
        parse_mode="Markdown", reply_markup=case_actions(cid, await is_staff(update.effective_user.id))
    )

async def join_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(
        "👤 *Membership Application*\n\nTell us briefly why you want to join T.I.A and what skills or experience you can contribute.",
        parse_mode="Markdown", reply_markup=cancel_keyboard()
    )
    return JOIN_REASON

async def join_submit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reason = (update.message.text or "").strip()[:1500]
    u = update.effective_user
    await db.db.members.update_one(
        {"user_id": u.id},
        {"$set": {"user_id": u.id, "username": u.username, "first_name": u.first_name,
                  "application": reason, "approved": False, "application_status": "PENDING",
                  "applied_at": db.utcnow()}},
        upsert=True
    )
    await db.audit(u.id, "MEMBERSHIP_APPLIED")
    await update.message.reply_text("✅ Your membership application has been submitted for review.")
    return ConversationHandler.END

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    m = await member_record(update.effective_user.id)
    if not m or not m.get("approved"):
        await update.effective_message.reply_text("You are not an approved T.I.A member.")
        return
    await update.effective_message.reply_text(
        f"🪪 *Member Profile*\nName: {m.get('first_name', 'Member')}\n"
        f"Rank: {m.get('rank', 'Trainee Officer')}\nDepartment: {m.get('department', 'Unassigned')}\n"
        f"Status: ACTIVE",
        parse_mode="Markdown"
    )

async def dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_staff(update.effective_user.id):
        await update.effective_message.reply_text("Access denied.")
        return
    total = await db.db.cases.count_documents({})
    received = await db.db.cases.count_documents({"status": "RECEIVED"})
    review = await db.db.cases.count_documents({"status": "UNDER_REVIEW"})
    resolved = await db.db.cases.count_documents({"status": "RESOLVED"})
    pending_members = await db.db.members.count_documents({"approved": False})
    await update.effective_message.reply_text(
        f"⚙️ *T.I.A Staff Dashboard*\n\nTotal cases: {total}\nReceived: {received}\nUnder review: {review}\nResolved: {resolved}\nPending membership applications: {pending_members}\n\n"
        "Use /cases to review recent cases. Founder can use /approve, /assign and /alert.",
        parse_mode="Markdown"
    )

async def cases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_staff(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return
    docs = await db.db.cases.find({}).sort("created_at", -1).limit(10).to_list(length=10)
    if not docs:
        await update.message.reply_text("No cases yet.")
        return
    for c in docs:
        await update.message.reply_text(
            f"*{c['case_id']}*\n{c['category']}\nStatus: {c['status']}\n"
            f"Reporter: {c.get('reporter_username') or c['reporter_id']}",
            parse_mode="Markdown", reply_markup=case_actions(c["case_id"], True)
        )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_staff(update.effective_user.id):
        await update.message.reply_text("Access denied.")
        return
    members = await db.db.members.count_documents({"approved": True})
    users = await db.db.users.count_documents({})
    cases_total = await db.db.cases.count_documents({})
    await update.message.reply_text(
        f"📊 *Organization Statistics*\nRegistered users: {users}\nApproved members: {members}\nTotal reports: {cases_total}",
        parse_mode="Markdown"
    )

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_founder(update.effective_user.id):
        await update.message.reply_text("Only the Founder & Director General can approve members.")
        return
    if not context.args or len(context.args) < 2:
        await update.message.reply_text("Usage: /approve USER_ID DEPARTMENT\nExample: /approve 123456789 Intelligence")
        return
    try:
        uid = int(context.args[0])
    except ValueError:
        await update.message.reply_text("USER_ID must be a numeric Telegram ID.")
        return
    department = " ".join(context.args[1:])
    if department not in DEPARTMENTS:
        await update.message.reply_text("Invalid department. Choose one of: " + "; ".join(DEPARTMENTS))
        return
    result = await db.db.members.update_one(
        {"user_id": uid},
        {"$set": {"approved": True, "application_status": "APPROVED",
                  "department": department, "rank": "Trainee Officer", "role": "staff",
                  "approved_by": update.effective_user.id, "approved_at": db.utcnow()}}
    )
    if not result.matched_count:
        await update.message.reply_text("No membership application found for that user ID.")
        return
    await db.audit(update.effective_user.id, "MEMBER_APPROVED", {"user_id": uid, "department": department})
    try:
        await context.bot.send_message(uid, f"✅ Your T.I.A membership application was approved.\nDepartment: {department}\nRank: Trainee Officer")
    except Exception:
        pass
    await update.message.reply_text(f"Approved {uid} for {department}.")

async def assign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_founder(update.effective_user.id):
        await update.message.reply_text("Only the Founder & Director General can assign cases.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /assign CASE_ID STAFF_USER_ID")
        return
    cid = context.args[0].upper()
    try:
        uid = int(context.args[1])
    except ValueError:
        await update.message.reply_text("STAFF_USER_ID must be numeric.")
        return
    member = await member_record(uid)
    if not member or not member.get("approved"):
        await update.message.reply_text("That user is not an approved member.")
        return
    result = await db.db.cases.update_one(
        {"case_id": cid},
        {"$set": {"assigned_to": uid, "status": "UNDER_REVIEW", "updated_at": db.utcnow()}}
    )
    if not result.matched_count:
        await update.message.reply_text("Case not found.")
        return
    await db.audit(update.effective_user.id, "CASE_ASSIGNED", {"case_id": cid, "assigned_to": uid})
    try:
        await context.bot.send_message(uid, f"📂 Case assigned: {cid}\nUse /status {cid} to view permitted status.")
    except Exception:
        pass
    await update.message.reply_text(f"Assigned {cid} to {uid}.")

async def alert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_founder(update.effective_user.id):
        await update.message.reply_text("Only the Founder & Director General can publish alerts.")
        return
    if not ENABLE_PUBLIC_ALERTS or not PUBLIC_CHANNEL:
        await update.message.reply_text("Public alerts are disabled. Configure PUBLIC_CHANNEL and ENABLE_PUBLIC_ALERTS=true first.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /alert SEVERITY message...\nSeverity: INFO, WARNING, HIGH")
        return
    severity = context.args[0].upper()
    if severity not in ("INFO", "WARNING", "HIGH"):
        await update.message.reply_text("Severity must be INFO, WARNING, or HIGH.")
        return
    body = " ".join(context.args[1:])[:2500]
    text = f"🛡️ *T.I.A COMMUNITY SECURITY ALERT*\nSeverity: *{severity}*\n\n{body}\n\n_Independent community advisory. Verify information before acting._"
    await context.bot.send_message(PUBLIC_CHANNEL, text, parse_mode="Markdown")
    await db.db.alerts.insert_one({"severity": severity, "body": body, "published_by": update.effective_user.id, "created_at": db.utcnow()})
    await db.audit(update.effective_user.id, "PUBLIC_ALERT_PUBLISHED", {"severity": severity})

async def callback_case(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    action, cid = q.data.split(":", 1)
    c = await db.safe_case(cid)
    if not c:
        await q.edit_message_text("Case not found.")
        return
    staff = await is_staff(q.from_user.id)
    if c["reporter_id"] != q.from_user.id and not staff:
        await q.edit_message_text("Access denied.")
        return
    if action == "resolve":
        if not staff:
            await q.edit_message_text("Access denied.")
            return
        await db.db.cases.update_one({"case_id": cid}, {"$set": {"status": "RESOLVED", "updated_at": db.utcnow()}})
        await db.audit(q.from_user.id, "CASE_RESOLVED", {"case_id": cid})
        c["status"] = "RESOLVED"
    await q.edit_message_text(
        f"*{c['case_id']}*\nCategory: {c['category']}\nStatus: *{c['status']}*\n"
        f"Priority: {c.get('priority', 'UNASSESSED')}",
        parse_mode="Markdown", reply_markup=case_actions(cid, staff)
    )

async def review_case(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    cid = q.data.split(":", 1)[1]
    if not await is_staff(q.from_user.id):
        await q.edit_message_text("Access denied.")
        return
    c = await db.safe_case(cid)
    if not c:
        await q.edit_message_text("Case not found.")
        return
    await q.edit_message_text(
        f"*CASE REVIEW: {cid}*\nCategory: {c['category']}\n\n"
        f"Description:\n{c['details']}\n\nStatus: {c['status']}\nReporter ID: {c['reporter_id']}\n\n"
        "Use /assign CASE_ID STAFF_USER_ID to assign this case.",
        parse_mode="Markdown"
    )

def register_handlers(app: Application):
    report_conv = ConversationHandler(
        entry_points=[CommandHandler("report", report_start), CallbackQueryHandler(report_start, pattern="^report$")],
        states={
            REPORT_CATEGORY: [CallbackQueryHandler(report_category, pattern="^cat:\\d+$")],
            REPORT_DETAILS: [MessageHandler(filters.TEXT & ~filters.COMMAND, report_details)],
            REPORT_EVIDENCE: [MessageHandler((filters.PHOTO | filters.Document.ALL | filters.TEXT) & ~filters.COMMAND, report_evidence)],
        },
        fallbacks=[CommandHandler("cancel", cancel), CallbackQueryHandler(cancel, pattern="^cancel$")],
        allow_reentry=True
    )
    join_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(join_start, pattern="^join$")],
        states={JOIN_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, join_submit)]},
        fallbacks=[CommandHandler("cancel", cancel), CallbackQueryHandler(cancel, pattern="^cancel$")]
    )
    app.add_handler(CommandHandler("start", start))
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
    app.add_handler(CallbackQueryHandler(safety, pattern="^safety$"))
    app.add_handler(CallbackQueryHandler(mycases, pattern="^mycases$"))
    app.add_handler(CallbackQueryHandler(profile, pattern="^profile$"))
    app.add_handler(CallbackQueryHandler(dashboard, pattern="^dashboard$"))
    app.add_handler(CallbackQueryHandler(callback_case, pattern="^(case|resolve):"))
    app.add_handler(CallbackQueryHandler(review_case, pattern="^review:"))

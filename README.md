# T.I.A – Telegram Intelligence Agency Bot (v1.0)

Independent community cyber-protection and report-management bot.

## Included features
- Public report intake with category, description, optional screenshot/document/public URL
- Unique Case IDs (`TIA-YYYY-0001`)
- User case history and status lookup
- Membership applications and Founder approval
- Department assignment and basic staff roles
- Staff dashboard, case review, assignment and resolution
- Organization statistics and audit logs
- Optional public security alerts
- Safety guide and credential-sharing warnings

## Important limits
This bot only processes information users voluntarily submit. It cannot inspect private Telegram accounts, identify anonymous users, hack accounts, verify allegations automatically, recover funds, or act as Telegram staff/law enforcement. Treat reports as unverified until reviewed. Do not request passwords, login codes, session strings, recovery codes, payment-card data, or unnecessary personal information.

## 1. Create Telegram bot
1. Open `@BotFather` in Telegram.
2. Send `/newbot` and follow the prompts.
3. Copy the bot token. Keep it private; never post it in a chat or commit it to GitHub.

## 2. Create MongoDB database
1. Create a MongoDB Atlas project and cluster.
2. Create a database user with a strong password.
3. In Network Access, allow the hosting provider's outbound IPs. If your host has changing outbound IPs and Atlas requires broad access, use the narrowest practical temporary rule and review it regularly.
4. Copy the connection string and replace username/password. URL-encode special characters in the password.
5. The bot creates its collections and indexes automatically.

## 3. Configure environment variables
Copy `.env.example` to `.env` for local testing, then set:
- `BOT_TOKEN`: BotFather token
- `MONGODB_URI`: Atlas URI
- `DATABASE_NAME`: database name
- `FOUNDER_ID`: your numeric Telegram user ID
- `ADMIN_IDS`: optional comma-separated numeric IDs
- `PUBLIC_CHANNEL`: optional channel username
- `ENABLE_PUBLIC_ALERTS`: keep `false` until carefully tested

Do not share `.env`, tokens, database passwords, or session secrets.

## 4. Run locally
Python 3.11+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your own values
python main.py
```

On Windows, activate with `.venv\\Scripts\\activate`.

## 5. Deploy to a Python hosting service
Use a persistent worker/background service (not a short-lived web request service).

- Build/install command: `pip install -r requirements.txt`
- Start command: `python main.py`
- Runtime: Python 3.11 or newer
- Add all variables from `.env.example` in the host's Environment Variables / Secrets page.
- Do not upload `.env` to the repository.
- Keep only one running instance for this polling bot. Multiple polling instances using the same token can conflict.
- Enable automatic restart on failure.

For a MALL-style host, select a Python runtime/buildpack, install `requirements.txt`, set the start command to `python main.py`, and add the environment variables in the service settings. Exact menu names depend on the host.

## 6. Founder commands
- `/dashboard` – dashboard
- `/cases` – latest cases
- `/stats` – counts
- `/approve USER_ID DEPARTMENT` – approve an applicant
- `/assign CASE_ID STAFF_USER_ID` – assign a case
- `/alert INFO|WARNING|HIGH message...` – publish an alert (only when explicitly enabled)

Allowed department names:
- `Directorate`
- `Intelligence Division`
- `Cyber Investigation Division`
- `Cyber Security Division`
- `Threat Analysis Division`
- `Public Protection Division`

## 7. First-run checklist
1. Start the bot and send `/start`.
2. Submit a test report from a second Telegram account.
3. Check `/cases` and `/dashboard` from the Founder account.
4. Approve a test member and assign a test case.
5. Confirm a normal user cannot access staff commands.
6. Keep public alerts disabled until the channel, wording and approval process are tested.
7. Back up MongoDB and restrict database access.

## Known v1.0 limitations
- Staff can review/resolve cases, but case assignment is currently Founder-only.
- Evidence is retained as Telegram file IDs; staff review flow does not yet forward evidence files.
- Member department/rank editing, appeals, export, pagination, and advanced audit review are planned for a later release.
- Public alerts are opt-in and Founder-only.

## License / status
Initial private project starter. Review and test before production use. T.I.A is an independent community project, not an official Telegram service.

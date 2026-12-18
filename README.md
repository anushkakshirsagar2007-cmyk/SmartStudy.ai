# SmartStudy.ai – Your AI-Powered Study Partner 🧠

A comprehensive, full-stack AI-driven educational web platform designed to help students learn faster, master complex concepts, test their knowledge with interactive quizzes, and organize study sessions.

---

## 🌟 Key Features

### 1. ⚡ AI Study Workspace
- **Multi-Format Document Upload**: Support for PDF, TXT, DOCX, and Markdown files.
- PDFs are extracted page by page. Sparse/image-only pages in mixed or scanned PDFs are sent to OpenRouter vision in order, where visible text, equations, tables, and diagrams are analyzed. The page ceiling is configurable; incomplete processing is reported rather than silently treated as complete.
- **AI Summary & Structured Notes**: Generates concise takeaways and revision notes automatically.
- **YouTube Study Notes**: Paste a video link to save its caption transcript, summary, and organized Markdown notes in your workspace. Videos need captions, and AI generation requires an OpenRouter API key.
- **AI Quiz Generation**: Generates multiple-choice questions with answers and detailed explanations.
- **AI Flashcards**: Creates smart spaced-repetition decks ready for active recall study.

### 2. 🎴 3D Interactive Flashcards
- Realistic 3D flip card animation with keyboard shortcuts (`Space` to flip, `←`/`→` to navigate).
- Spaced repetition tracking: mark cards as mastered with real-time deck progress.
- One-click shuffle to test memory retention.

### 3. 🎯 Practice Quizzes & Knowledge Checks
- Timed practice exams with real-time question progress tracker.
- Instant score calculation, motivational performance banner, and detailed question breakdowns with explanations.
- Full quiz attempt history and analytics.

### 4. 📅 Study Planner & Kanban Board
- Interactive task management columns: **To Do**, **In Progress**, and **Completed**.
- Priority badges (High, Medium, Low), deadlines, and subject categorization.
- Real-time task status transitions and quick creation modal.

### 5. 🤖 24/7 AI Study Tutor Chat
- Contextual grounding: Chat directly with your uploaded documents or ask general academic questions.
- Quick prompt chips: *Explain Simply*, *Key Takeaways*, *Quiz Me*, *Real-World Analogy*.
- Clear error messages when the AI key is missing, invalid or rate-limited.

### 6. 📊 Analytics & Progress Tracking
- 7-day study activity visual charts.
- Subject concentration breakdown and task completion rates.
- Quiz score trends over time.

### 7. 🛡️ Role-Based Access & Admin Panel
- **Student Dashboard**: Personalized KPIs, recent notes, tasks, and quick actions.
- **Admin Dashboard**: System-wide statistics, active student management, content moderation, and platform analytics.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.14)
- Pip package manager

### 2. Open Project Folder
The complete project files are located at:
```text
SmartStudy.ai
```

### 3. Run the Application
In your terminal, navigate to the folder and run:
```bash
# Set UTF-8 encoding (Windows Powershell)
$env:PYTHONIOENCODING="utf-8"

# Start the Flask development server
python app.py
```

The application will start at:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔑 Admin account
Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`, then run `python init_db.py`. If you leave the password empty, a random one is generated and printed once. There are no default or demo accounts.

## 📁 Project Architecture

```text
smartstudy/
├── app.py                  # Application entry point
├── extensions.py           # Flask app factory, SQLAlchemy & LoginManager
├── models.py               # Database schemas (User, Note, Quiz, Flashcard, Task, etc.)
├── init_db.py              # Database seeding script with sample materials
├── requirements.txt        # Python dependency manifest
├── .env                    # Environment configuration
├── routes/
│   ├── main.py             # Landing page route
│   ├── auth.py             # Login, register, logout, authentication
│   ├── student.py          # Dashboard, notes, quizzes, flashcards, planner, chat
│   ├── admin.py            # Admin dashboard, student directory, content moderation
│   └── api.py              # AI generation APIs, chat endpoint, task updates
├── static/
│   ├── css/style.css       # Custom modern purple & white theme design system
│   └── js/main.js          # Core frontend interactivity, modals, toast alerts
├── templates/
│   ├── base.html           # Main layout with responsive sidebar and topbar
│   ├── index.html          # High-converting landing page
│   ├── auth/               # Login & Register views
│   ├── student/            # Dashboard, Workspace, Notes, Quizzes, Flashcards, Planner, Chat
│   └── admin/              # Admin analytics, students directory, moderation
└── uploads/                # Secure local storage for student study documents
```


## 💳 Payments
- **Manual UPI only:** set `UPI_ID` to the UPI account that receives payments. Students pay the displayed amount and submit the 12-digit UTR. A plan remains inactive until an admin verifies receipt and approves it in **Admin → Payments**. No payment gateway or automatic renewal is used.
- If `UPI_ID` is unset, checkout is disabled and displays a configuration error rather than showing a placeholder payment destination.
- Set `BUSINESS_NAME`, `CONTACT_EMAIL`, and `REFUND_WINDOW` to customize the business identity and refund-policy wording. Configure the `SMTP_*` settings and `MAIL_FROM` to deliver password-reset and payment-receipt emails. If `SMTP_HOST` is empty, messages are printed to the server console for development.

## 🤖 AI provider setup
- Set `OPENROUTER_API_KEY` in the server environment. AI requests, including image analysis, use OpenRouter; the app does not switch to Gemini or OpenAI.
- The default `OPENROUTER_MODEL=openrouter/free` uses OpenRouter's free-model router, which routes to free models supporting the request capabilities, including vision when available. Free model availability and rate limits can change. Set `OPENROUTER_MODEL` to another model listed in the [OpenRouter catalog](https://openrouter.ai/models) if needed; paid models may incur charges.
- Never expose the API key in client-side code or commit it. For Vercel, add `OPENROUTER_API_KEY` under **Project → Settings → Environment Variables**, then redeploy. The app displays provider/configuration errors instead of returning demo or fabricated AI content.

## ✉️ Account email and database updates
- Registration requires consent to the Terms and Privacy Policy and records its timestamp.
- Email verification is disabled; account registration does not send verification emails. Password recovery and payment receipts can still send email when SMTP is configured.
- Password recovery uses a generic response, a hashed single-use token, and a 30-minute expiry. Do not share reset links or console output.
- Existing databases are updated without deleting data when you run `python init_db.py`; new tables are added and the nullable account metadata columns are added only when missing.
- Scanned/image-heavy PDF processing is capped by `SCANNED_PDF_PAGE_LIMIT` (default 20, maximum 50). Summaries and study notes are generated from the full extracted content in bounded chunks; large documents may require multiple provider requests and can hit OpenRouter rate limits.

## 🔒 Security notes
CSRF protection on all forms and fetch calls, HttpOnly/SameSite cookies, `SECRET_KEY` required, debug off by default. Without Supabase Storage, the local multipart fallback is limited to 3 MB per file and 4 MB per request. Never commit `.env`, `instance/` or `uploads/`.

## 🚀 Deploying on Vercel with PostgreSQL
The default local database is SQLite (`instance/smartstudy.db`). Do not use that file as production storage on Vercel: serverless instances can be replaced or scaled independently, so SQLite data is not reliably persistent or shared between instances.

1. Create a managed PostgreSQL database (for example, Neon or Supabase). If the provider offers a pooled/serverless connection string, use that for the Vercel app. Keep the connection string private.
2. Import this repository into Vercel with the repository root as the **Root Directory**. Vercel detects the Flask application exported as `app` from `app.py`; `vercel.json` configures the function duration, and static assets are served from `public/static/`.
3. In Vercel, open **Project → Settings → Environment Variables** and add `DATABASE_URL` with the provider's connection string. Also configure the required app secrets, including `SECRET_KEY`. Add variables to the environments you actually deploy (Production, Preview, and/or Development), then redeploy.
4. Install the project requirements locally. To initialize the hosted schema and create the first admin, set `DATABASE_URL`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` in your local shell to the hosted database connection and a strong admin credential, then run `python init_db.py` from the project directory. This script creates missing tables and adds supported legacy columns without deleting existing data. Do not run it against a database containing data you do not intend this app to use.
5. Open the database provider's console/table editor to view and manage records. Vercel's project dashboard does not display SQL table rows.

On Windows PowerShell, environment variables for a one-time initialization can be set for the current terminal like this (replace the placeholders locally; do not paste credentials into source control or chat):

```powershell
$env:DATABASE_URL = "<private PostgreSQL connection string>"
$env:ADMIN_EMAIL = "you@example.com"
$env:ADMIN_PASSWORD = "<strong unique password>"
python init_db.py
```

The application automatically uses PostgreSQL when `DATABASE_URL` is a `postgres://` or `postgresql://` URL, and uses SQLite locally when `DATABASE_URL` is unset. `psycopg` is included in `requirements.txt` as the PostgreSQL driver.

**Vercel document storage:** configure Supabase Storage for persistent uploads and previews. Without it, uploads use the local fallback, which is limited to 3 MB per file and is not durable on Vercel.

### Supabase Storage for document uploads
1. Create a Supabase project and a **private** Storage bucket (the default bucket name used by the app is `study-documents`).
2. In Vercel, add `SUPABASE_URL` (the project URL), `SUPABASE_SERVICE_ROLE_KEY` (the server-only service role key), and `SUPABASE_STORAGE_BUCKET` (the bucket name) under **Project → Settings → Environment Variables**. Add the values to each environment you deploy and redeploy.
3. Keep the service role key secret. The browser only receives a short-lived signed upload URL; it never receives the service role key. The bucket's configured file-size limit, project storage quota, and billing plan still apply. Adjust the bucket limit in Supabase if appropriate for your project.
4. For an existing hosted database, redeploy and run `python init_db.py` against that database to apply supported schema updates. Then upload a test PDF and confirm that it appears in the workspace and that preview and delete work. Existing local uploads are not migrated automatically.

With Supabase configured, the browser sends document bytes directly to Storage, bypassing Vercel's request-body limit and the app's local 3 MB multipart limit. The current direct-upload method uses a signed standard upload; Supabase recommends resumable TUS uploads for files over 6 MB for greater reliability. This removes the app's free-account document-count quota, not Supabase's storage limits.

Upload size is not the only processing constraint: the app downloads each file to a Vercel function for extraction and AI analysis. This project configures a 60-second function timeout, so very large files can still exceed function time, memory, or temporary-disk limits. Scanned/image-heavy PDF vision processing is capped by `SCANNED_PDF_PAGE_LIMIT` (default 20, maximum 50), and model output can be imperfect. No image or PDF analysis is guaranteed perfect.


## 🛡️ Login limits, backups, SEO
- 5 failed logins per email+IP locks login for 5 minutes. Logout is a POST (CSRF-safe).
- **Forgot password?** Use the password-recovery link on the sign-in page. Reset requests are rate-limited.
- **Backups:** `python backup.py` creates `backups/backup-<time>.zip` (database + uploads, last 14 kept). Schedule it daily.
- **Search engines:** set `SITE_URL` in `.env`; `/robots.txt` and `/sitemap.xml` are generated. Submit the sitemap in Google Search Console.
- **Legal pages** (`/terms`, `/privacy`, `/refund`) are plain templates: review and edit them for your situation before accepting real payments.
- **Tests:** install `requirements.txt`, then run `pytest -q`. Install the browser once with `python -m playwright install chromium` to run the real-browser E2E test. The live OpenRouter integration test is skipped unless `OPENROUTER_API_KEY` is set; it sends real requests using the configured model.

## Google AdSense
- `/ads.txt` publishes the existing AdSense publisher ID. Confirm it matches your AdSense account after deployment.
- The site association meta tag is present. The AdSense loader appears only on study-resource articles, not on the homepage, resource directory, pricing, legal, sign-in, payment, or authenticated app screens.
- Study-resource articles are drafts. Review and edit them before requesting another site review; if you have not reviewed them, keep Auto ads disabled in AdSense.
- Request a new site review only after the public guides provide useful, original content. Approval and ad serving are Google's decision.
- Configure a Google-certified consent management platform in AdSense for regions where consent is required, and keep the Privacy Policy aligned with your actual settings.

## ✅ Launch checklist
Complete and verify these items before accepting real users or payments:

- Set `UPI_ID` to the correct receiving account, confirm the account is authorized to receive business payments, and test student UTR submission and admin approval end to end.
- Confirm with a qualified tax professional which GST registration, tax collection, and invoice requirements apply to the business and the specific services; implement the required invoicing and records.
- Have the Terms, Privacy Policy, and refund wording reviewed by a lawyer for the operating jurisdiction and actual product practices.
- Confirm SMTP delivery for account recovery and payment receipts, backups, HTTPS, and production cookie settings.

This checklist is operational guidance only; completing it does not establish or guarantee legal, tax, or regulatory compliance.

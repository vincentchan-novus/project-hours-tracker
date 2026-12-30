# Project Hours Tracker — 24/7 Free Cloud Deployment Guide (Google Cloud Run)

Host **Project Hours Tracker** online 24/7 with a **permanent HTTPS URL** — works even when your laptop is closed, sleeping, or turned off, with **no Chrome security warning**.

## Architecture (All Free Tier)
- **Web App / API:** **Google Cloud Run** (scales to zero when idle; Always Free allowance: 2M requests/mo)
- **PostgreSQL Database:** **Neon** (free tier managed PostgreSQL) or **Supabase** (free tier)
- **Redis Cache (Optional):** **Upstash Redis** (free tier) — *Project Hours Tracker also works cleanly without Redis using its built-in in-memory fallback.*

---

## Step 1: Create a Free PostgreSQL Database (5 min)
1. Go to [https://neon.tech](https://neon.tech) and sign in with Google/GitHub.
2. Create a new project (e.g., `project-hours-tracker`), choose region **Singapore (`ap-southeast-1`)** (closest to Hong Kong).
3. Copy your **Connection String** (looks like `postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require`).
4. Replace the prefix `postgresql://` with **`postgresql+psycopg://`** so SQLAlchemy uses `psycopg` v3:
   ```text
   postgresql+psycopg://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require
   ```

*(Optional)* For Redis, create a free database at [https://upstash.com](https://upstash.com) and copy its `rediss://...` URL.

---

## Step 2: Set Up Google Cloud Project (5 min)
1. Go to [https://console.cloud.google.com](https://console.cloud.google.com).
2. Create a new project named **`project-hours-tracker`**.
3. Ensure **Billing** is linked *(required even for Always Free tier)*.
4. **Safety Step:** Go to **Billing → Budgets & alerts** and create a **\$1 or \$5 monthly budget alert** so you get emailed if usage ever exceeds the free tier.
5. Enable the **Cloud Run API** and **Cloud Build API**.

---

## Step 3: Deploy from PowerShell (One Command)
1. Install the Google Cloud CLI (`gcloud`):
   ```powershell
   winget install Google.CloudSDK
   ```
   *(Restart PowerShell after installing.)*
2. Sign in and select your project:
   ```powershell
   gcloud auth login
   gcloud config set project project-hours-tracker
   ```
3. Generate a strong secret key (save it somewhere safe) and deploy directly from `backend/`:
   ```powershell
   cd c:\Users\User\Documents\Antigravity\Novus\ProjectBill\backend

   gcloud run deploy project-hours-tracker `
     --source . `
     --region us-central1 `
     --allow-unauthenticated `
     --memory 512Mi `
     --min-instances 0 `
     --max-instances 2 `
     --set-env-vars "DATABASE_URL=postgresql+psycopg://YOUR_NEON_CONNECTION_STRING,APP_SECRET_KEY=CHANGE_TO_A_LONG_RANDOM_STRING,AUTO_SEED=true,APP_NAME=Project Hours Tracker"
   ```
   *(Optional: add `,REDIS_CACHE_URL=rediss://...,REDIS_CORE_URL=rediss://...` if using Upstash Redis.)*

4. After ~2 minutes, Cloud Run prints your **permanent 24/7 HTTPS URL**, e.g.:
   ```text
   Service URL: https://project-hours-tracker-xxxxxxxx-uc.a.run.app
   ```

---

## Step 4: Post-Deployment Security Checklist
- [ ] Log in as Admin (`admin@novus-hk.com` / `Admin@2026`) and **change the Admin password immediately** under **成員管理 → 編輯**.
- [ ] Remove the clickable demo-account buttons from `backend/static/index.html` before sharing with real team data, then re-run `gcloud run deploy`.
- [ ] Stop the old temporary laptop tunnel anytime:
  ```powershell
  docker rm -f projectbill-tunnel
  ```

---

## Step 5: Updating Your App Later
Whenever you make changes to the code, just re-run the same command inside `backend/`:
```powershell
gcloud run deploy project-hours-tracker --source . --region us-central1
```
Your **URL and PostgreSQL data stay unchanged**.

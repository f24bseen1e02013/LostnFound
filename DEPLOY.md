# Deploying the Lost & Found Portal (free)

Frontend -> GitHub Pages. Backend + database -> Render. Do the steps in this order.
Replace `YOURUSER` with the GitHub account that owns the repo (`f24bseen1e02013`) and `LostnFound` if the repo name differs.

## 1. Backend on Render
1. Create a free account at https://render.com and connect your GitHub.
2. **New > Blueprint**, pick this repository. Render reads `render.yaml` and proposes the API (`lostfound-api`) and a PostgreSQL database (`lostfound-db`).
3. When asked, fill the three secrets:
   - `CORS_ORIGINS` = `https://f24bseen1e02013.github.io` (no path, no trailing slash)
   - `ADMIN_EMAIL` = the admin login email
   - `ADMIN_PASSWORD` = a long password (8+ characters)
4. Click **Apply**. After the build, open `https://lostfound-api.onrender.com/health` (your service URL is shown in the dashboard). It should answer `{"status":"ok"}`.
   Tables and the admin account are created automatically on first start.

## 2. Frontend on GitHub Pages
1. Repo **Settings > Pages > Source: GitHub Actions**.
2. Repo **Settings > Secrets and variables > Actions > Variables > New repository variable**:
   `API_URL` = your Render URL, for example `https://lostfound-api.onrender.com` (no trailing slash).
3. Merge to `main`, or run **Actions > Deploy frontend to GitHub Pages > Run workflow**.
4. The site appears at `https://YOURUSER.github.io/LostnFound/`. Share that link.

## Free-tier limits (tell your teacher)
- The API sleeps after ~15 minutes idle; the first request afterwards takes about a minute.
- Uploaded photos are stored on the API's disk, which the free plan wipes on every redeploy or restart. Fine for a demo; for real use move photos to cloud storage.
- Free Render PostgreSQL databases expire after about 30 days; recreate it (or upgrade) to keep data.

## Alternative with no card: API on Vercel + database on Neon
Use this if Render asks for payment (Hugging Face Docker is paid too).
1. Database: create a free project at https://neon.tech and copy its connection string (remove `&channel_binding=require`).
2. Go to https://vercel.com, sign up with GitHub (Hobby plan is free), then **Add New > Project** and import `LostnFound`.
3. Set **Root Directory** to `backend`. Vercel detects FastAPI from `app/main.py` and installs `requirements.txt`.
4. Add environment variables: `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS` (`https://YOURUSER.github.io`), `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `UPLOAD_DIR` = `/tmp/uploads`.
5. Deploy. Open `https://YOUR-PROJECT.vercel.app/health`. Use that address as the `API_URL` variable for the frontend (step 2 above).

Limits: Vercel's disk is temporary, so uploaded photos can disappear at any time (the rest of the data lives safely in Neon). Fine for a demo; for real use store photos in cloud storage.

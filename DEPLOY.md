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

## Alternative: API on Hugging Face Spaces (free, no card needed)
Use this if Render asks for payment. Database: free Neon (neon.tech).
1. Create a Space at https://huggingface.co/new-space: SDK **Docker**, hardware **CPU basic (free)**, name `lostfound-api`.
2. Space **Settings > Variables and secrets** add secrets: `DATABASE_URL` (Neon string), `SECRET_KEY`, `CORS_ORIGINS` (`https://YOURUSER.github.io`), `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
3. Create an access token with **write** permission at https://huggingface.co/settings/tokens.
4. GitHub repo **Settings > Secrets and variables > Actions**: secret `HF_TOKEN` = that token; variable `HF_SPACE` = `yourhfname/lostfound-api`.
5. Run **Actions > Deploy API to Hugging Face Space**. The API address is `https://yourhfname-lostfound-api.hf.space`; use it as the `API_URL` variable for the frontend.

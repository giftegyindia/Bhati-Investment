# Bhati Investment – Markets, IPOs and stocks

## 1. Computer pe chalana
    cd market-site
    pip install -r requirements.txt
    uvicorn main:app --reload
Browser: http://127.0.0.1:8000

**Sabse pehle http://127.0.0.1:8000/api/health kholein.** Ye batata hai ki kaun sa data source chal raha hai (OK) aur kaun sa fail (FAIL). Jo FAIL ho uska message mujhe bhej dein.

## 2. Login + IPO tracking + watchlist (Supabase, free)
1. supabase.com pe project banayein, SQL Editor me `schema.sql` poora run karein.
2. Authentication > Providers > Google ON (Google Cloud Console se Client ID/Secret).
3. Authentication > URL Configuration me Site URL daalein.
4. `static/app.js` ke upar `SUPA_URL`, `SUPA_KEY` aur `WA` (WhatsApp number) bharein.

## 3. Online (Render, free)
GitHub pe upload karke Render > New Web Service:
- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`

## Files
- `main.py` backend (Yahoo Finance, NSE, RSS, mfapi). `static/pages.js` main pages, `static/tools.js` calculators/funds/events/watchlist, `static/style.css` design.

## Dhyan rakhein
- NSE ke endpoints unofficial hai aur kabhi cloud servers (Render) ko block kar dete hai. Aisa ho to /api/health me ipos / ipo_past / fii FAIL dikhega.
- Allotment/refund/listing dates SEBI T+3 rule se nikalti hai (expected), official feed nahi.
- Data delayed hai. Commercial use ke liye licensed data provider lena behtar hai.

## Admin dashboard (#/admin)
1. Supabase SQL Editor me `schema.sql` ka naya hissa run karein (admin, leads, manual_ipos, announcements, settings).
2. Apna Google email admin banayein: `insert into admins values ('aapka-email@gmail.com');`
3. Render > Environment me ye daalein:
   - `SUPABASE_URL` = project URL
   - `SUPABASE_SERVICE_KEY` = **service_role** key (SECRET: sirf Render me, `app.js` ya GitHub me kabhi nahi)
   - `ADMIN_KEY` = apna koi lamba password (cache clear button ke liye)
4. Site pe Admin (footer) kholein, Google se login karein.

Admin me: Data health (kaun sa source chal raha hai), Leads, manual IPOs (NSE data override), site banner, RBI rates, users ka summary.
Backend ke ye naye endpoints (option chain, research, FII history) ka page UI abhi baaki hai.

## Google login (agar na chale)
1. `static/app.js` ke upar `SUPA_URL` aur `SUPA_KEY` (anon/publishable key) bhare hone chahiye, aur GitHub pe update kiye hue.
2. Google Cloud Console > APIs & Services > Credentials > OAuth client ID (Web application):
   - Authorized redirect URI: `https://<project-ref>.supabase.co/auth/v1/callback`
   - Authorized JavaScript origins: aapki site ka URL (Render link).
3. Supabase > Authentication > Providers > Google: ON, Client ID aur Client Secret paste karein.
4. Supabase > Authentication > URL Configuration: Site URL = aapki site ka URL; Redirect URLs me `https://aapki-site.onrender.com/**` aur `http://127.0.0.1:8000/**` jodein.
Error message: "provider is not enabled" = step 3; "redirect_uri_mismatch" = step 2; login ke baad localhost pe jaye = step 4.

## Naye pages
- Option chain (#/options): OI analysis (PCR, max pain, support/resistance, ATM straddle) aur Strategy builder (#/options/strategy): payoff chart, breakeven, Greeks.
- Disclaimer page (#/disclaimer) aur footer me poora disclaimer.

## Version 4 (screener, FII/DII page, Trendlyne, IPO analysis PDFs, company pages)
1. Supabase SQL Editor me poori `schema.sql` dobara run karein (safe hai). Isme naya: leads.interest, FII admin policy, ipo_reports table, `ipo-analysis` storage bucket aur uski policies.
2. Admin > Site settings me AP code, phone, email, address, WhatsApp number bharein (footer, About, Contact, Privacy, Terms, WhatsApp button me apne aap dikhta hai).
3. Admin > IPO reports: PDF upload. Users IPO > IPO analysis me dekh/download kar sakte hai.
4. Admin > FII/DII: purane din manually bhar sakte ho. Roz ki history `/api/cron` se jama hoti hai (uptimerobot).
5. Trendlyne widgets: `static/market.js` ke upar `TL_BASE`, `TL_JS`, `TL_W` me widget URLs hai. Agar koi widget na dikhe, trendlyne.com/web-widget/showcase se us widget ka "embed code" copy karke URL pattern wahi rakhein.
6. `/api/health` me ab `screener` bhi dikhta hai.
7. About, Privacy, Terms ka text ek general draft hai. Kisi vakil se review karwa lein.

## Version 5
- Schema: `schema.sql` dobara run karein (manual_ipos ke naye columns, corp_actions table).
- Screener ab Yahoo Finance prices + NSE ki company lists se server ke andar banta hai (har 15 minute). Server start ke baad pehli baar 1-2 minute lagte hai.
- Mutual funds: AMFI ki official NAV file + mfapi.in se. Category kholne par pehli baar 10-20 second lag sakte hai (phir 12 ghante cache).
- Admin > IPOs: add, edit, delete, hide. Admin > Corporate actions: NSE CSV upload.
- Option chain: OI bars par hover/tap karke us strike ka data.
- Mobile layout: `style.css` ke end me.

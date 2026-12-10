# NEXORA WEB — dynamic website

A complete multi-page, database-driven website with its own admin panel.
Built with **Python (Flask) + SQLite**. No domain, no hosting and no database server needed — it runs on your own computer.

## 1. Run it (Windows)

1. Unzip this folder anywhere (for example `Desktop\nexora-web`).
2. Double-click **`run.bat`**.
   - The first time it creates a private environment and installs Flask (needs internet, about a minute).
   - Your browser opens automatically at **http://127.0.0.1:5000**
3. To stop the site, click the black window and press **Ctrl + C**.

Prefer PowerShell?

```powershell
cd path\to\nexora-web
py -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\python app.py
```

macOS / Linux: `bash run.sh`

> Python 3.9 or newer is required (python.org/downloads, tick "Add python.exe to PATH").
> If port 5000 is busy, change `PORT` in `config.py` and open that port instead.

## 2. Put your private contact details

Open **`config.py`** in any text editor (Notepad, VS Code) and replace the example values in the `CONTACT` block:
e-mail, phone, WhatsApp number (digits only with country code, e.g. `919876543210`), address, working hours,
and your Instagram / Facebook / X / LinkedIn / GitHub / YouTube links.
Save the file and restart the site. Empty value = hidden on the website.

**Or, easier:** run the site, go to **http://127.0.0.1:5000/admin → Settings & contact**, type everything there and press Save.
It updates the website instantly, no restart. (Values saved in the admin panel win over `config.py`;
the "Reset" button there goes back to `config.py`.)

These details automatically appear in: top menu, contact page, footer, social icons, the floating WhatsApp button,
"Begin your story" banner and the search-engine tags.

## 3. Admin panel

**http://127.0.0.1:5000/admin** — initial password is supplied securely through the `ADMIN_PASSWORD` environment variable. Change it in
**Admin → Password** straight away.

| Section | What you can do |
|---|---|
| Dashboard | Unread messages, visits (last 7 days), top pages, reminders |
| Messages | Read enquiries from the contact form, reply by e-mail/WhatsApp, export CSV |
| Feedback | Review ratings and notes visitors send from the floating helper |
| Projects | Add/edit/delete portfolio work with cover image upload |
| Services | Edit what you offer (shown on Home, Services, footer, contact form) |
| Journal | Write blog posts (good for Google traffic) |
| Clients | Client names or logos for the gradient "Clients" band |
| Settings & contact | Contact details, social links, home page headline, banner title |
| Download backup | Saves a copy of your whole database |

**Important:** the starter projects and posts are *samples* so you can see the design. Sample work is labeled as concept work; add client projects only when you have real ones. Replace sample posts with your own writing, or remove samples from the dashboard.

The floating robot gives guided answers to common project questions and can save a short quote request to Messages.
It runs in the visitor's browser and does not use an AI service. Voice input and spoken replies depend on browser
support. Feedback submissions are stored in the admin panel under **Feedback**. Add a Calendly or Cal.com URL in
**Settings & contact → Booking link** to show the free 15-minute booking button on the home and contact pages.

Text boxes understand a tiny format: `## Heading`, `- bullet`, `**bold**`, `[link text](https://...)`.

## 4. Optional: get messages by e-mail too

Messages always land in the admin inbox. To also receive an e-mail, set `EMAIL_NOTIFY` in `config.py`
(`enabled=True` plus your Gmail address and a Google **App password**).

## 5. Where your logo is used

Favicon, Apple/Android home-screen icons and the social-share card (OG image) · intro animation on first visit ·
navigation bar and mobile menu · hero badge and floating gold N · scrolling ticker · About page 3D tilt card ·
gradient N watermark in the footer · back-to-top button with progress ring · animated seal after sending the contact
form · 404 page · admin login and sidebar. Files are in `static/img/logo/`.

## 6. Folder map

```
nexora-web/
├─ run.bat / run.sh      start the site
├─ app.py                all pages + admin logic
├─ config.py             YOUR details + password   <- edit this
├─ database.py           tables + sample content
├─ templates/            HTML pages (admin/ = admin panel)
├─ static/css, js        design and behaviour
├─ static/img            logo variants, blobs, sample project images
├─ static/uploads/       images you upload in the admin panel
└─ instance/             database (nexora.db) and secret key — created automatically
```

## 7. Later: putting it online

When you buy a domain you can host this on PythonAnywhere, Render, Railway or any VPS.
Run it with a production server (`pip install waitress` then `waitress-serve --port=8000 app:app`),
set a strong admin password first, and keep `instance/` safe (it holds your data).

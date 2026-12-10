"""
NEXORA WEB — dynamic multi-page website (Flask + SQLite)

Run:   python app.py        then open  http://127.0.0.1:5000
Admin: http://127.0.0.1:5000/admin
"""
import csv
import hmac
import io
import json
import os
import re
import secrets
import smtplib
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from email.message import EmailMessage
from functools import wraps
from urllib.parse import quote

from flask import (Flask, Response, abort, flash, g, jsonify, redirect, render_template, request,
                   send_file, session, url_for)
from markupsafe import Markup, escape
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import config
import database as db
import campaign_engine as ce
import nexora_ai as nai
from database import execute, query
from icons_data import ICONS


def _load_local_env():
    """Load key=value pairs from instance/.env into os.environ if not already set."""
    env_path = os.path.join(db.BASE_DIR, "instance", ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_local_env()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=config.MAX_UPLOAD_MB * 1024 * 1024,
    # Keep Python routes and Jinja templates on the same app version when
    # DEBUG is off. Auto-reloading templates alone can call endpoints that a
    # still-running server process has not loaded yet, causing every page to 500.
    TEMPLATES_AUTO_RELOAD=config.DEBUG,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)

# A private key for login cookies, created once and stored in /instance
os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)
_key_file = os.path.join(BASE_DIR, "instance", "secret.key")
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    if os.path.exists(_key_file):
        with open(_key_file, encoding="utf-8") as fh:
            app.secret_key = fh.read().strip()
    else:
        app.secret_key = secrets.token_hex(32)
        if not os.environ.get("VERCEL"):
            with open(_key_file, "w", encoding="utf-8") as fh:
                fh.write(app.secret_key)
        else:
            raise RuntimeError("SECRET_KEY must be configured in Vercel environment variables.")

db.init_db(app)
app.teardown_appcontext(db.close_db)

# Bootstrap a secure server-side password hash for a first-time installation.
# Existing installations keep their existing hash.
with app.app_context():
    migrated = query("SELECT 1 FROM settings WHERE key='admin_initial_password_migrated'", one=True)
    if migrated is None:
        if not config.ADMIN_PASSWORD:
            raise RuntimeError("Set ADMIN_PASSWORD before starting a fresh installation.")
        execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_password_hash', ?)",
                (generate_password_hash(config.ADMIN_PASSWORD),))
        execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('s:must_change_password', '1')")
        execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_initial_password_migrated', '1')")

# ---------------------------------------------------------------------------
# Settings (config.py defaults  +  anything saved in Admin → Settings)
# ---------------------------------------------------------------------------
DEFAULT_TEXT = {
    "hero_title": "Beyond Digital. Into What's Next.",
    "hero_description": "We design and develop modern digital experiences that help businesses grow, connect and stand out.",
    "tagline": "Beyond Digital. Into What's Next.",
    "about_text": ("NEXORA WEB is an independent studio that designs and builds websites, brands and growth "
                   "systems for ambitious businesses. We keep things simple, honest and beautifully made."),
    "vision": "A digital future where every ambitious business has a clear, capable and memorable web presence.",
    "mission": "To design and develop focused websites through thoughtful strategy, precise execution and honest collaboration.",
    "why_nexora": "A focused website studio that combines strategy, design and development under one roof.",
    "footer_text": "Beyond Digital. Into What's Next.",
    "cta_title": "Begin Your Story Here",
    "seo_description": ("NEXORA WEB — we build digital future. Websites, branding and growth for businesses "
                       "that want to stand out online."),
}

HERO_QUOTES = (
    "Your next big idea deserves a brilliant place online.",
    "Digital experiences made to move your business forward.",
    "Turn bold ideas into beautiful, useful websites.",
    "Strategy, design, and technology—working as one.",
    "Make your first impression impossible to forget.",
    "From a fresh idea to a future-ready website.",
    "Thoughtful websites for businesses going places.",
    "Your ambition deserves more than an ordinary website.",
    "Build trust online before the first hello.",
    "Make every click move your brand forward.",
    "A clearer digital presence starts here.",
    "Design that feels like you. Technology that works for you.",
    "Give your business a home on the internet to grow into.",
    "Better experiences begin with a better website.",
    "Let's turn your vision into something people can explore.",
)

# (key, label, group, help)
SETTING_FIELDS = [
    ("owner_name", "Your name", "Contact", ""),
    ("email", "Business e-mail", "Contact", "Shown on the site. Visitors can click to write to you."),
    ("phone", "Phone number", "Contact", "Example: +91 98765 43210"),
    ("whatsapp", "WhatsApp number", "Contact", "Digits only with country code, e.g. 919876543210"),
    ("address", "Address / city", "Contact", ""),
    ("hours", "Working hours", "Contact", ""),
    ("map_embed", "Google Maps embed link", "Contact", "Maps → Share → Embed a map → copy the URL inside src=\"...\""),
    ("booking_link", "Booking link (Calendly etc.)", "Contact", "Optional — adds a 'Book a call' button"),
    ("founded_year", "Founded year", "Contact", "Shows as “Est. 2026”"),
    ("instagram", "Instagram link", "Social", ""),
    ("facebook", "Facebook link", "Social", ""),
    ("twitter", "X / Twitter link", "Social", ""),
    ("linkedin", "LinkedIn link", "Social", ""),
    ("github", "GitHub link", "Social", ""),
    ("youtube", "YouTube link", "Social", ""),
    ("hero_title", "Home page headline", "Website text", ""),
    ("hero_description", "Home page description", "Website text", ""),
    ("tagline", "Brand tagline", "Website text", ""),
    ("about_text", "Short about text (home page)", "Website text", ""),
    ("vision", "Our vision", "Website text", ""),
    ("mission", "Our mission", "Website text", ""),
    ("why_nexora", "Why choose NEXORA", "Website text", ""),
    ("footer_text", "Footer text", "Website text", ""),
    ("cta_title", "Contact banner title", "Website text", ""),
    ("seo_description", "Search-engine description", "Website text", "One or two sentences Google may show under your link"),
]
LONG_FIELDS = {"about_text", "seo_description"}


def get_settings():
    if "settings" not in g:
        s = dict(DEFAULT_TEXT)
        s.update({k: str(v) for k, v in config.CONTACT.items()})
        for row in query("SELECT key, value FROM settings WHERE key LIKE 's:%'"):
            s[row["key"][2:]] = row["value"] or ""
        g.settings = s
    return g.settings


def wa_link(text=""):
    num = re.sub(r"\D", "", get_settings().get("whatsapp", ""))
    if not num or len(num) < 8 or "00000" in num:      # empty or still the example number
        return ""
    return f"https://wa.me/{num}" + (f"?text={quote(text)}" if text else "")


def icon(name, cls="ico"):
    inner = ICONS.get(name, "")
    return Markup(f'<svg class="{cls}" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true" focusable="false">{inner}</svg>')


SOCIALS = [("instagram", "Instagram", "instagram"), ("facebook", "Facebook", "facebook"),
           ("twitter", "X (Twitter)", "twitter-x"), ("linkedin", "LinkedIn", "linkedin"),
           ("github", "GitHub", "github"), ("youtube", "YouTube", "youtube")]


@app.context_processor
def inject_globals():
    s = get_settings()
    cb = get_chatbot_cfg()
    is_admin_req = request.path.startswith("/admin")
    if is_admin_req:
        active_camp, camp_theme, camp_offers = None, {}, []
    else:
        preview_slug = request.args.get("preview_campaign", "").strip()
        active_camp, camp_theme, camp_offers = ce.get_active_campaign(preview_slug or None)
    return dict(
        site=s, SITE_NAME=config.SITE_NAME, TAGLINE=config.TAGLINE, year=datetime.now().year,
        hero_quotes=[s.get("hero_title") or DEFAULT_TEXT["hero_title"], *HERO_QUOTES],
        csrf_token=csrf_token, icon=icon, wa_link=wa_link, wa=wa_link(), lead_budgets=config.BUDGET_OPTIONS,
        socials=[(lbl, s[k], ic) for k, lbl, ic in SOCIALS if s.get(k)],
        footer_services=query("SELECT title, slug FROM services ORDER BY sort, id"),
        is_admin=session.get("admin", False),
        unread_count=lambda: query("SELECT COUNT(*) c FROM messages WHERE is_read=0", one=True)["c"],
        chatbot_cfg=cb,
        active_campaign=active_camp,
        campaign_theme=camp_theme,
        campaign_offers=camp_offers,
    )


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------
@app.template_filter("img")
def img_url(path):
    return url_for("static", filename=path) if path else ""


@app.template_filter("body")
def render_body(text):
    """Tiny, safe formatter: ## headings, - bullets, 1. lists, **bold**, *italic*, [text](https://link)."""
    if not text:
        return Markup("")

    def inline(s):
        s = str(escape(s))
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", s)
        s = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:|/)[^\s)]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
        return s

    html, para, items, kind = [], [], [], None

    def flush():
        nonlocal para, items, kind
        if para:
            html.append("<p>" + " ".join(para) + "</p>")
        if items:
            html.append(f"<{kind}>" + "".join(f"<li>{i}</li>" for i in items) + f"</{kind}>")
        para, items, kind = [], [], None

    for line in str(text).replace("\r", "").split("\n"):
        t = line.strip()
        if not t:
            flush()
        elif t.startswith("### "):
            flush(); html.append(f"<h3>{inline(t[4:])}</h3>")
        elif t.startswith("## "):
            flush(); html.append(f"<h2>{inline(t[3:])}</h2>")
        elif re.match(r"^[-*] ", t):
            if kind != "ul":
                flush(); kind = "ul"
            items.append(inline(t[2:]))
        elif re.match(r"^\d+[.)] ", t):
            if kind != "ol":
                flush(); kind = "ol"
            items.append(inline(re.sub(r"^\d+[.)] ", "", t)))
        else:
            if items:
                flush()
            para.append(inline(t))
    flush()
    return Markup("".join(html))


@app.template_filter("pretty_date")
def pretty_date(value):
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return value or ""


@app.template_filter("lines")
def lines_filter(text):
    return [l.strip() for l in (text or "").splitlines() if l.strip()]


# ---------------------------------------------------------------------------
# Security basics: CSRF token on every POST, small rate limiter, safe headers
# ---------------------------------------------------------------------------
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


@app.before_request
def csrf_protect():
    if request.method == "POST":
        sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token") or ""
        if not hmac.compare_digest(sent, session.get("_csrf", "-")):
            abort(400, "This form has expired. Please go back, refresh the page and try again.")


_hits = {}


def rate_limited(bucket, limit, seconds):
    now_ = time.time()
    key = (bucket, request.remote_addr)
    _hits[key] = [t for t in _hits.get(key, []) if now_ - t < seconds]
    if len(_hits[key]) >= limit:
        return True
    _hits[key].append(now_)
    return False


@app.after_request
def after(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # tiny privacy-friendly page-view counter for the admin dashboard
    p = request.path
    if (request.method == "GET" and resp.status_code == 200 and resp.mimetype == "text/html"
            and not p.startswith(("/admin", "/static")) and not session.get("admin")):
        try:
            day = datetime.now().strftime("%Y-%m-%d")
            con = db.get_db()
            con.execute("INSERT OR IGNORE INTO stats (day, path, hits) VALUES (?,?,0)", (day, p))
            con.execute("UPDATE stats SET hits = hits + 1 WHERE day=? AND path=?", (day, p))
            con.commit()
        except Exception:
            pass
    if request.endpoint in ("static",) or p.startswith("/static"):
        resp.headers.setdefault("Cache-Control", "public, max-age=3600")
    return resp


# ---------------------------------------------------------------------------
# PUBLIC PAGES
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    projects = query("SELECT * FROM projects WHERE featured=1 AND published=1 ORDER BY sort, id")
    n = len(projects)
    ctx = dict(
        showcase=projects[:2], tall=projects[2:5],
        case=(projects[5] if n > 5 else (projects[-1] if n else None)),
        band=(projects[6] if n > 6 else (projects[0] if n else None)),
        services=query("SELECT * FROM services WHERE active=1 ORDER BY sort, id"),
        team=query("SELECT * FROM team WHERE active=1 ORDER BY sort, id"),
        clients=query("SELECT * FROM clients ORDER BY sort, id"),
    )
    return render_template("index.html", **ctx)


@app.route("/about")
def about():
    return render_template("about.html", clients=query("SELECT * FROM clients ORDER BY sort, id"))


@app.route("/team")
def team():
    return render_template("team.html", team=query("SELECT * FROM team WHERE active=1 ORDER BY sort, id"))


@app.route("/pricing")
def pricing():
    plans = query("SELECT * FROM pricing WHERE active=1 ORDER BY sort, id")
    faqs = query("SELECT * FROM faqs WHERE active=1 ORDER BY sort, id LIMIT 4")
    return render_template("pricing.html", plans=plans, faqs=faqs)


@app.route("/faq")
def faq():
    faqs = query("SELECT * FROM faqs WHERE active=1 ORDER BY sort, id")
    return render_template("faq.html", faqs=faqs)


@app.route("/terms-and-conditions")
def terms_and_conditions():
    return render_template("terms.html")


@app.route("/services")
def services():
    return render_template("services.html", services=query("SELECT * FROM services WHERE active=1 ORDER BY sort, id"))


@app.route("/services/<slug>")
def service_detail(slug):
    s = query("SELECT * FROM services WHERE slug=? AND active=1", (slug,), one=True) or abort(404)
    others = query("SELECT title, slug FROM services WHERE id!=? AND active=1 ORDER BY sort, id", (s["id"],))
    related = query("SELECT * FROM projects WHERE published=1 ORDER BY sort, id LIMIT 3")
    return render_template("service_detail.html", s=s, others=others, related=related)


@app.route("/work")
def work():
    cat = request.args.get("cat", "").strip()
    cats = [r["category"] for r in query("SELECT DISTINCT category FROM projects WHERE published=1 AND category != '' ORDER BY category")]
    if cat in cats:
        rows = query("SELECT * FROM projects WHERE published=1 AND category=? ORDER BY sort, id", (cat,))
    else:
        cat, rows = "", query("SELECT * FROM projects WHERE published=1 ORDER BY sort, id")
    return render_template("work.html", projects=rows, cats=cats, active=cat)


@app.route("/work/<slug>")
def project_detail(slug):
    p = query("SELECT * FROM projects WHERE slug=? AND published=1", (slug,), one=True) or abort(404)
    nxt = query("SELECT * FROM projects WHERE (sort > ? OR (sort = ? AND id > ?)) ORDER BY sort, id LIMIT 1",
                (p["sort"], p["sort"], p["id"]), one=True) or query("SELECT * FROM projects ORDER BY sort, id LIMIT 1", one=True)
    return render_template("project_detail.html", p=p, nxt=nxt)


@app.route("/journal")
def journal():
    return render_template("journal.html", posts=query("SELECT * FROM posts WHERE published=1 ORDER BY created_at DESC, id DESC"))


@app.route("/journal/<slug>")
def post_detail(slug):
    p = query("SELECT * FROM posts WHERE slug=? AND published=1", (slug,), one=True) or abort(404)
    more = query("SELECT * FROM posts WHERE published=1 AND id!=? ORDER BY created_at DESC LIMIT 2", (p["id"],))
    return render_template("post_detail.html", p=p, more=more)


@app.route("/contact")
def contact():
    return render_template("contact.html", services=query("SELECT title FROM services WHERE active=1 ORDER BY sort, id"),
                           budgets=config.BUDGET_OPTIONS, ts=int(time.time()),
                           pre_service=request.args.get("service", ""))


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def notify_email(m):
    cfg = config.EMAIL_NOTIFY
    if not cfg.get("enabled"):
        return

    def send():
        try:
            msg = EmailMessage()
            msg["Subject"] = f"New enquiry from {m['name']} — {config.SITE_NAME}"
            msg["From"] = cfg["username"]
            msg["To"] = cfg["send_to"]
            msg["Reply-To"] = m["email"]
            msg.set_content(f"Name: {m['name']}\nEmail: {m['email']}\nPhone: {m['phone']}\n"
                            f"Service: {m['service']}\nBudget: {m['budget']}\n\n{m['message']}\n")
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as smtp:
                smtp.starttls()
                smtp.login(cfg["username"], cfg["password"])
                smtp.send_message(msg)
        except Exception as exc:  # never break the website because mail failed
            print("[e-mail notify failed]", exc)
    threading.Thread(target=send, daemon=True).start()


@app.route("/contact", methods=["POST"])
def contact_post():
    f = request.form
    wants_json = "application/json" in request.headers.get("Accept", "")
    m = {k: f.get(k, "").strip() for k in ("name", "business_name", "email", "phone", "service", "budget", "message")}
    m["name"], m["email"], m["phone"] = m["name"][:80], m["email"][:120], m["phone"][:30]
    m["service"], m["budget"], m["message"] = m["service"][:80], m["budget"][:60], m["message"][:3000]

    def reply(ok, text, code=200):
        if wants_json:
            return jsonify(ok=ok, message=text, whatsapp=wa_link(f"Hi, I'm {m['name']}. I just sent an enquiry on your website.") if ok else ""), code
        flash(text, "ok" if ok else "error")
        return redirect(url_for("contact") + "#form")

    if f.get("website"):                                   # honeypot: bots fill this in
        return reply(True, "Thank you!")
    if len(m["name"]) < 2:
        return reply(False, "Please tell us your name.", 400)
    if not EMAIL_RE.match(m["email"]):
        return reply(False, "That e-mail address doesn't look right.", 400)
    if len(m["message"]) < 10:
        return reply(False, "Please write a few words about your project (at least 10 characters).", 400)
    try:
        if time.time() - int(f.get("ts", "0")) < 3:        # submitted impossibly fast = bot
            return reply(True, "Thank you!")
    except ValueError:
        pass
    if rate_limited("contact", 5, 3600):
        return reply(False, "You've sent several messages already. Please try again a little later.", 429)

    offer_slug = (f.get("offer_slug") or "").strip()[:100]
    campaign_slug = (f.get("campaign_slug") or "").strip()[:100]
    msg_body = m["message"]
    if offer_slug or campaign_slug:
        msg_body += f"\n\n[Campaign: {campaign_slug or 'N/A'} | Offer: {offer_slug or 'N/A'}]"

    execute("INSERT INTO messages (name,business_name,email,phone,service,budget,message,ip,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (m["name"], m["business_name"], m["email"], m["phone"], m["service"], m["budget"], msg_body, request.remote_addr, db.now()))
    notify_email(m)
    return reply(True, f"Thank you, {m['name'].split()[0]} — your message is in. We'll reply soon.")


@app.route("/feedback")
def feedback_page():
    return render_template("feedback.html")


@app.route("/feedback", methods=["POST"])
def feedback_post():
    f = request.form
    rating = f.get("rating", type=int)
    category = f.get("category", "").strip()[:40]
    message = f.get("message", "").strip()[:1200]
    wants_json = "application/json" in request.headers.get("Accept", "")

    def reply(ok, text, code=200):
        if wants_json:
            return jsonify(ok=ok, message=text), code
        return redirect(url_for("feedback_page", status="sent" if ok else "error"))

    if f.get("website"):
        return reply(True, "Thanks for the feedback!")
    if rating not in range(1, 6) or category not in ("Site feedback", "Project question", "Other") or len(message) < 4:
        return reply(False, "Choose a rating and write at least four characters.", 400)
    if rate_limited("feedback", 5, 3600):
        return reply(False, "Please try again a little later.", 429)
    execute("INSERT INTO feedback (rating,category,message,ip,created_at) VALUES (?,?,?,?,?)",
            (rating, category, message, request.remote_addr, db.now()))
    return reply(True, "Thanks! Your feedback has been sent to Nexora.")


@app.route("/chat-lead", methods=["POST"])
def chat_lead_post():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()[:80]
    service = str(data.get("service", "")).strip()[:80]
    budget = str(data.get("budget", "")).strip()[:60]
    language = str(data.get("language", "en")).strip().lower()
    if language not in ("en", "hi", "mr"):
        language = "en"
    allowed_services = {"Business website", "Online store", "Learning platform", "Something else"}
    if len(name) < 2 or service not in allowed_services or budget not in config.BUDGET_OPTIONS:
        return jsonify(ok=False, message="Please fill in your name, project type, and budget."), 400
    if rate_limited("chat-lead", 5, 3600):
        return jsonify(ok=False, message="Please try again a little later."), 429
    language_name = {"en": "English", "hi": "Hindi", "mr": "Marathi"}[language]
    message = f"Captured by Nexora helper. Visitor language: {language_name}. The visitor shared their name, project type, and budget. Email and phone were not provided."
    execute("INSERT INTO messages (name,email,phone,service,budget,message,ip,created_at) VALUES (?,?,?,?,?,?,?,?)",
            (name, "", "", service, budget, message, request.remote_addr, db.now()))
    translated_service = {
        "hi": {"Business website": "बिज़नेस वेबसाइट", "Online store": "ऑनलाइन स्टोर", "Learning platform": "लर्निंग प्लेटफ़ॉर्म", "Something else": "कुछ और"},
        "mr": {"Business website": "व्यवसायाची वेबसाइट", "Online store": "ऑनलाइन दुकान", "Learning platform": "शिक्षण प्लॅटफॉर्म", "Something else": "काहीतरी वेगळे"},
    }
    service_label = translated_service.get(language, {}).get(service, service.lower())
    handoff = {
        "en": f"Hi Nexora, I’m {name}. I’m interested in a {service.lower()}. My budget range is {budget}. Can we discuss next steps?",
        "hi": f"नमस्ते Nexora, मेरा नाम {name} है। मुझे {service_label} में रुचि है। मेरा बजट {budget} है। क्या हम आगे की बात कर सकते हैं?",
        "mr": f"नमस्कार Nexora, माझे नाव {name} आहे. मला {service_label} हवी आहे. माझे बजेट {budget} आहे. पुढील माहितीबद्दल बोलूया का?",
    }[language]
    return jsonify(ok=True, message=f"Thanks, {name.split()[0]} — your project details are with Nexora.",
                   whatsapp=wa_link(handoff), contact=url_for("contact", service=service))


CHATBOT_DEFAULTS = {
    "enabled": "1",
    "name": "Nexora AI",
    "welcome": "Hi! I'm Nexora AI. Ask me about our websites, packages, projects, or getting a quote.",
    "system": (
        "You are Nexora AI, the friendly studio assistant for NEXORA WEB. "
        "Keep every reply SHORT and concise: 1 to 3 short sentences (under 55 words) or up to 3 brief bullet points. "
        "Never write long paragraphs. Be helpful, natural, and direct."
    ),
    "knowledge": "",
    "suggestions": "What packages do you offer?\nHow long does a website take?\nShow me your recent projects\nHow do I get a quote?",
    "provider": "gemini",
    "model": "gemini-3.5-flash-lite",
    "max_history": "10",
    "max_tokens": "220",
}


def get_chatbot_cfg():
    """Return public chatbot settings (never includes API keys)."""
    cfg = dict(CHATBOT_DEFAULTS)
    try:
        for row in query("SELECT key, value FROM settings WHERE key LIKE 'cb:%'"):
            k = row["key"][3:]
            if k in cfg and row["value"] is not None:
                cfg[k] = row["value"]
    except Exception:
        pass
    cfg["enabled_bool"] = cfg["enabled"] == "1"
    cfg["suggestions_list"] = [s.strip() for s in cfg["suggestions"].splitlines() if s.strip()][:6]
    return cfg


def build_nexora_context(cfg):
    """Build grounded factual context from SQLite for the AI assistant."""
    s = get_settings()
    lines = [
        f"AGENCY: {config.SITE_NAME} — {config.TAGLINE}",
        f"About: {s.get('about_text', '')}",
        f"Contact: Email={s.get('email','')}, Phone={s.get('phone','')}, Address={s.get('address','')}, Hours={s.get('hours','')}",
    ]
    services = query("SELECT title, tagline, summary FROM services WHERE active=1 ORDER BY sort, id")
    if services:
        lines.append("SERVICES: " + "; ".join(f"{r['title']} ({r['tagline']})" for r in services))
    plans = query("SELECT name, price, audience, pages, delivery, features FROM pricing WHERE active=1 ORDER BY sort, id")
    if plans:
        lines.append("PRICING PACKAGES:")
        for p in plans:
            feats = ", ".join(x.strip() for x in (p["features"] or "").splitlines() if x.strip())[:180]
            lines.append(f"- {p['name']}: Price={p['price']}, Audience={p['audience']}, Pages={p['pages']}, Delivery={p['delivery']}, Features={feats}")
    projects = query("SELECT title, category, year, summary FROM projects WHERE published=1 ORDER BY featured DESC, sort, id LIMIT 6")
    if projects:
        lines.append("PORTFOLIO PROJECTS: " + "; ".join(f"{r['title']} [{r['category']}, {r['year']}]: {r['summary']}" for r in projects))
    team_rows = query("SELECT name, position, short_intro FROM team WHERE active=1 ORDER BY sort, id")
    if team_rows:
        lines.append("TEAM: " + "; ".join(f"{r['name']} ({r['position']})" for r in team_rows))
    faqs = query("SELECT question, answer FROM faqs WHERE active=1 ORDER BY sort, id LIMIT 8")
    if faqs:
        lines.append("FAQS:")
        for f in faqs:
            lines.append(f"Q: {f['question']} | A: {f['answer']}")
    if cfg.get("knowledge"):
        lines.append("EXTRA KNOWLEDGE:\n" + cfg["knowledge"])
    lines.append(
        "STRICT RULES:\n"
        "1. Keep replies SHORT (1-3 short sentences, max ~55 words) unless asked for a list.\n"
        "2. Only state facts, prices, projects, and details present above. NEVER invent prices, results, testimonials, or unverified claims.\n"
        "3. If information is unavailable above, honestly say you don't have that detail and offer to connect them via the 'Get a quote' button or Contact page.\n"
        "4. Recommend relevant Nexora services/packages when helpful, and guide visitors toward sharing their project requirements."
    )
    return "\n".join(lines)


def _call_ai_provider(provider, model, system_prompt, history, user_msg, max_tokens):
    """Call the configured AI provider using server-side env credentials."""
    provider = (provider or "gemini").lower()
    if provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            return None, "AI assistant is not configured yet (missing GEMINI_API_KEY).", 503
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model)}:generateContent?key={quote(api_key)}"
        contents = []
        for h in history:
            role = "model" if h["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": h["text"]}]})
        contents.append({"role": "user", "parts": [{"text": user_msg}]})
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.55},
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        reply = "".join(p.get("text", "") for p in parts).strip()
        return (reply or "I couldn't generate a reply right now. Please try again."), None, 200

    # OpenAI or Groq chat completions
    env_name = "GROQ_API_KEY" if provider == "groq" else "OPENAI_API_KEY"
    endpoint = "https://api.groq.com/openai/v1/chat/completions" if provider == "groq" else "https://api.openai.com/v1/chat/completions"
    api_key = os.environ.get(env_name, "").strip()
    if not api_key:
        return None, f"AI assistant is not configured yet (missing {env_name}).", 503
    messages = [{"role": "system", "content": system_prompt}]
    for h in history:
        messages.append({"role": "assistant" if h["role"] == "assistant" else "user", "content": h["text"]})
    messages.append({"role": "user", "content": user_msg})
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.55}
    req = urllib.request.Request(
        endpoint, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    reply = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
    return (reply or "I couldn't generate a reply right now."), None, 200


@app.route("/api/chat", methods=["POST"])
def api_chat():
    cfg = get_chatbot_cfg()
    if not cfg["enabled_bool"]:
        return jsonify(ok=False, message="The AI assistant is currently offline. Please use the Contact page."), 503
    if rate_limited("api-chat", 20, 60):
        return jsonify(ok=False, message="Too many messages right now. Please wait a moment and try again."), 429
    data = request.get_json(silent=True) or {}
    msg = str(data.get("message", "")).strip()[:600]
    if not msg:
        return jsonify(ok=False, message="Please enter a message."), 400
    lang = str(data.get("language", "auto")).strip().lower()
    lang_hint = {"en": "Reply in English.", "hi": "Reply in Hindi (Devanagari).", "mr": "Reply in Marathi (Devanagari)."}.get(
        lang, "Reply in the same language as the user's message (English, Hindi, or Marathi)."
    )
    try:
        max_hist = max(2, min(20, int(cfg.get("max_history", 10))))
    except ValueError:
        max_hist = 10
    try:
        max_tok = max(80, min(800, int(cfg.get("max_tokens", 220))))
    except ValueError:
        max_tok = 220

    raw_hist = data.get("history") if isinstance(data.get("history"), list) else []
    history = []
    for item in raw_hist[-max_hist:]:
        if isinstance(item, dict) and item.get("text"):
            role = "assistant" if item.get("role") == "assistant" else "user"
            history.append({"role": role, "text": str(item["text"])[:600]})

    system_prompt = f"{cfg['system']}\n{lang_hint}\n\n{build_nexora_context(cfg)}"
    try:
        reply, err, code = _call_ai_provider(cfg["provider"], cfg["model"], system_prompt, history, msg, max_tok)
        if err:
            return jsonify(ok=False, message=err), code
        return jsonify(ok=True, reply=reply)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return jsonify(ok=False, message="AI usage limit reached for the moment. Please try again shortly."), 429
        if exc.code in (401, 403):
            return jsonify(ok=False, message="AI service authentication failed. Please contact the site admin."), 502
        return jsonify(ok=False, message="AI service returned an error. Please try again."), 502
    except Exception:
        return jsonify(ok=False, message="Could not reach the AI assistant right now. Please try again."), 502


@app.route("/sitemap.xml")
def sitemap():
    base = request.url_root.rstrip("/")
    urls = [url_for("home"), url_for("about"), url_for("team"), url_for("services"), url_for("work"),
            url_for("pricing"), url_for("faq"), url_for("contact"), url_for("feedback_page"),
            url_for("terms_and_conditions")]
    urls += [url_for("service_detail", slug=r["slug"]) for r in query("SELECT slug FROM services WHERE active=1")]
    urls += [url_for("project_detail", slug=r["slug"]) for r in query("SELECT slug FROM projects WHERE published=1")]
    urls += [url_for("post_detail", slug=r["slug"]) for r in query("SELECT slug FROM posts WHERE published=1")]
    xml = "".join(f"<url><loc>{base}{u}</loc></url>" for u in urls)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>',
                    mimetype="application/xml")


@app.route("/robots.txt")
def robots():
    return Response(f"User-agent: *\nDisallow: /admin\nSitemap: {request.url_root}sitemap.xml\n", mimetype="text/plain")


@app.route("/manifest.webmanifest")
def manifest():
    return jsonify(name=config.SITE_NAME, short_name="Nexora", start_url="/", display="standalone",
                   background_color="#000000", theme_color="#000000",
                   icons=[{"src": url_for("static", filename="img/logo/icon-192.png"), "sizes": "192x192", "type": "image/png"},
                          {"src": url_for("static", filename="img/logo/icon-512.png"), "sizes": "512x512", "type": "image/png"}])


@app.route("/favicon.ico")
def favicon():
    return redirect(url_for("static", filename="img/logo/favicon.ico"))


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, title="This page wandered off.",
                           text="The page you're looking for doesn't exist or has moved."), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, title="Something didn't go through.",
                           text=getattr(e, "description", "Bad request.")), 400


@app.errorhandler(413)
def too_big(_):
    return render_template("error.html", code=413, title="That file is too large.",
                           text=f"Please upload a file smaller than {config.MAX_UPLOAD_MB} MB."), 413


@app.errorhandler(500)
def server_error(_):
    return render_template("error.html", code=500, title="Something broke on our side.",
                           text="We've logged it. Please try again in a moment."), 500


# ---------------------------------------------------------------------------
# ADMIN PANEL
# ---------------------------------------------------------------------------
def F(name, label, typ="text", **kw):
    return dict(name=name, label=label, type=typ, **kw)


CATEGORIES = ["Websites", "Branding", "Growth", "Web Apps", "Other"]

ENTITIES = {
    "projects": dict(
        table="projects", label="Projects", one="Project", order="sort, id", cols=["title", "category", "year", "featured", "published"],
        public=lambda r: url_for("project_detail", slug=r["slug"]),
        fields=[F("title", "Project title", req=True), F("slug", "URL name", help="Leave empty to create from the title."),
                F("client", "Client name"), F("category", "Category", "select", choices=CATEGORIES),
                F("year", "Year"), F("summary", "One-line summary", "textarea", rows=2),
                F("body", "Case study text", "textarea", rows=12, help="Use ## for headings, - for bullet points, **bold**."),
                F("cover", "Cover image", "image", help="JPG / PNG / WEBP. Landscape 4:3 (e.g. 1200×900) looks best."),
                F("desktop_image", "Desktop preview", "image"), F("mobile_image", "Mobile preview", "image"),
                F("technologies", "Technologies (comma separated)"), F("link", "Live website link"),
                F("featured", "Show on the home page", "check"), F("published", "Publish project", "check"),
                F("sort", "Order (small number = first)", "number")]),
    "services": dict(
        table="services", label="Services", one="Service", order="sort, id", cols=["title", "tagline", "active"],
        public=lambda r: url_for("service_detail", slug=r["slug"]),
        fields=[F("title", "Service name", req=True), F("slug", "URL name"), F("tagline", "Short tagline"),
                F("summary", "Summary (shown in lists)", "textarea", rows=2),
                F("body", "Full description", "textarea", rows=10), F("features", "What's included (one per line)", "textarea", rows=7),
                F("image", "Service image", "image"), F("availability", "Availability status"),
                F("active", "Active / available", "check"),
                F("sort", "Order (small number = first)", "number")]),
    "team": dict(
        table="team", label="Team", one="Team member", order="sort, id", cols=["name", "position", "active"], public=None,
        fields=[F("name", "Full name", req=True), F("slug", "URL name"), F("position", "Position"),
                F("short_intro", "Short introduction", "textarea", rows=2),
                F("biography", "Detailed biography", "textarea", rows=8),
                F("photo", "Profile photograph", "image"), F("skills", "Skills (comma separated)"),
                F("instagram", "Instagram URL"), F("linkedin", "LinkedIn URL"),
                F("github", "GitHub URL"), F("portfolio", "Portfolio URL"),
                F("other_social", "Other social URL"), F("active", "Active / visible", "check"),
                F("sort", "Order (small number = first)", "number")]),
    "pricing": dict(
        table="pricing", label="Pricing", one="Pricing package", order="sort, id", cols=["name", "price", "popular", "active"], public=None,
        fields=[F("name", "Package name", req=True), F("slug", "URL name"),
                F("description", "Description", "textarea", rows=3), F("audience", "Target audience"),
                F("price", "Showcase Price (e.g. ₹14,999, $299, or Custom Quote)", req=True, help="Shown prominently on the Pricing page card & comparison table."), F("features", "Features (one per line)", "textarea", rows=8),
                F("pages", "Number of pages"), F("delivery", "Delivery timeline"),
                F("included", "Included services", "textarea", rows=4), F("additional_charges", "Additional charges", "textarea", rows=4),
                F("popular", "Popular package", "check"), F("active", "Active / visible", "check"),
                F("sort", "Order (small number = first)", "number")]),
    "faqs": dict(
        table="faqs", label="FAQ", one="FAQ", order="sort, id", cols=["question", "active"], public=None,
        fields=[F("question", "Question", req=True), F("answer", "Answer", "textarea", rows=5, req=True),
                F("active", "Active / visible", "check"), F("sort", "Order (small number = first)", "number")]),
    "posts": dict(
        table="posts", label="Journal posts", one="Post", order="created_at DESC, id DESC", cols=["title", "tag", "published"],
        public=lambda r: url_for("post_detail", slug=r["slug"]),
        fields=[F("title", "Title", req=True), F("slug", "URL name"), F("tag", "Topic tag"),
                F("excerpt", "Short intro", "textarea", rows=2), F("body", "Article text", "textarea", rows=14),
                F("cover", "Cover image (optional)", "image"), F("published", "Published (visible on the site)", "check")]),
    "clients": dict(
        table="clients", label="Clients", one="Client", order="sort, id", cols=["name", "url"], public=None,
        fields=[F("name", "Client name", req=True), F("logo", "Logo (optional, white/transparent PNG works best)", "image"),
                F("url", "Website link"), F("sort", "Order (small number = first)", "number")]),
}


def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("admin_login", next=request.path))
        if get_settings().get("must_change_password") == "1" and request.endpoint not in ("admin_security", "admin_logout"):
            return redirect(url_for("admin_security"))
        return fn(*a, **kw)
    return wrapper


def check_password(pw):
    row = query("SELECT value FROM settings WHERE key='admin_password_hash'", one=True)
    if row:
        return check_password_hash(row["value"], pw)
    return hmac.compare_digest(pw.encode(), config.ADMIN_PASSWORD.encode())


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if rate_limited("login", 6, 600):
            flash("Too many attempts. Please wait 10 minutes.", "error")
        elif check_password(request.form.get("password", "")):
            session.clear()
            session["admin"] = True
            session.permanent = True
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/admin") else url_for("admin_dashboard"))
        else:
            flash("Wrong password.", "error")
    return render_template("admin/login.html")


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    s = get_settings()
    placeholder = any(x in (s.get("email", "") + s.get("phone", "") + s.get("instagram", "")) for x in ("example.com", "00000", "yourhandle"))
    default_pw = query("SELECT 1 FROM settings WHERE key='admin_password_hash'", one=True) is None
    samples = sum(query(f"SELECT COUNT(*) c FROM {t} WHERE sample=1", one=True)["c"] for t in ("projects", "clients", "posts"))
    days = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
    views = {r["day"]: r["total"] for r in query("SELECT day, SUM(hits) total FROM stats WHERE day >= ? GROUP BY day", (days[0],))}
    series = [(d[5:], views.get(d, 0)) for d in days]
    return render_template(
        "admin/dashboard.html", placeholder=placeholder, default_pw=default_pw, samples=samples, series=series,
        peak=max([v for _, v in series] + [1]),
        counts={k: query(f"SELECT COUNT(*) c FROM {e['table']}", one=True)["c"] for k, e in ENTITIES.items()},
        unread=query("SELECT COUNT(*) c FROM messages WHERE is_read=0", one=True)["c"],
        query_feedback=query("SELECT COUNT(*) c FROM feedback", one=True)["c"],
        total_messages=query("SELECT COUNT(*) c FROM messages", one=True)["c"],
        recent=query("SELECT * FROM messages ORDER BY id DESC LIMIT 5"),
        top=query("SELECT path, SUM(hits) h FROM stats GROUP BY path ORDER BY h DESC LIMIT 6"),
        dash_campaign=query("SELECT * FROM campaigns WHERE is_active=1 LIMIT 1", one=True),
        dash_active_offers=query("SELECT COUNT(*) c FROM offers WHERE active=1", one=True)["c"],
        recent_ai_dash=query("SELECT user_prompt, status, created_at FROM ai_action_history ORDER BY id DESC LIMIT 5"))


# ---- messages inbox -------------------------------------------------------
@app.route("/admin/messages")
@admin_required
def admin_messages():
    return render_template("admin/messages.html", rows=query("SELECT * FROM messages ORDER BY id DESC"))


@app.route("/admin/messages/<int:mid>")
@admin_required
def admin_message(mid):
    m = query("SELECT * FROM messages WHERE id=?", (mid,), one=True) or abort(404)
    execute("UPDATE messages SET is_read=1 WHERE id=?", (mid,))
    return render_template("admin/message.html", m=m)


@app.route("/admin/messages/<int:mid>/delete", methods=["POST"])
@admin_required
def admin_message_delete(mid):
    execute("DELETE FROM messages WHERE id=?", (mid,))
    flash("Message deleted.", "ok")
    return redirect(url_for("admin_messages"))


@app.route("/admin/messages/export.csv")
@admin_required
def admin_messages_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "date", "name", "business_name", "email", "phone", "service", "budget", "message"])
    for r in query("SELECT * FROM messages ORDER BY id"):
        w.writerow([r["id"], r["created_at"], r["name"], r["business_name"] if "business_name" in r.keys() else "", r["email"], r["phone"], r["service"], r["budget"], r["message"]])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=nexora-messages.csv"})


@app.route("/admin/feedback")
@admin_required
def admin_feedback():
    rows = query("SELECT * FROM feedback ORDER BY id DESC")
    execute("UPDATE feedback SET is_read=1 WHERE is_read=0")
    return render_template("admin/feedback.html", rows=rows)


@app.route("/admin/media", methods=["GET", "POST"])
@admin_required
def admin_media():
    if request.method == "POST":
        up = request.files.get("file")
        if up and up.filename:
            try:
                path = save_upload(up)
                execute("INSERT INTO media (filename,path,alt_text,size,mime_type,created_at) VALUES (?,?,?,?,?,?)",
                        (secure_filename(up.filename), path, request.form.get("alt_text", "").strip(),
                         up.content_length or 0, up.mimetype or "", db.now()))
                flash("Media uploaded.", "ok")
            except ValueError as exc:
                flash(str(exc), "error")
        return redirect(url_for("admin_media"))
    return render_template("admin/media.html", rows=query("SELECT * FROM media ORDER BY id DESC"))


@app.route("/admin/media/<int:mid>/delete", methods=["POST"])
@admin_required
def admin_media_delete(mid):
    row = query("SELECT * FROM media WHERE id=?", (mid,), one=True) or abort(404)
    drop_file(row["path"])
    execute("DELETE FROM media WHERE id=?", (mid,))
    flash("Media deleted.", "ok")
    return redirect(url_for("admin_media"))


# ---- generic CRUD for projects / services / posts / clients ---------------
SIGS = (b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF")


@app.route("/static/uploads/<path:filename>")
def uploaded_media(filename):
    if not os.environ.get("DATABASE_URL"):
        return send_file(os.path.join(UPLOAD_DIR, filename))
    row = query("SELECT content, mime_type FROM uploaded_files WHERE filename=?", (filename,), one=True)
    if not row: abort(404)
    return Response(row["content"], mimetype=row["mime_type"] or "application/octet-stream", headers={"Cache-Control": "public, max-age=31536000, immutable"})

def save_upload(file):
    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    head = file.stream.read(12)
    file.stream.seek(0)
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif") or not head.startswith(SIGS):
        raise ValueError("Please upload a real JPG, PNG, WEBP or GIF image.")
    name = f"{secrets.token_hex(8)}{ext}"
    if os.environ.get("DATABASE_URL"):
        data = file.read()
        execute("INSERT INTO uploaded_files (filename, content, mime_type) VALUES (?, ?, ?) ON CONFLICT (filename) DO UPDATE SET content=EXCLUDED.content, mime_type=EXCLUDED.mime_type", (name, data, file.mimetype or "application/octet-stream"))
    else:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        file.save(os.path.join(UPLOAD_DIR, name))
    return f"uploads/{name}"


def drop_file(path):
    if path and path.startswith("uploads/") and os.environ.get("DATABASE_URL"):
        execute("DELETE FROM uploaded_files WHERE filename=?", (path.split("/", 1)[1],))
    elif path and path.startswith("uploads/"):
        try:
            os.remove(os.path.join(BASE_DIR, "static", path))
        except OSError:
            pass


def get_ent(key):
    return ENTITIES.get(key) or abort(404)


@app.route("/admin/<key>")
@admin_required
def admin_list(key):
    ent = get_ent(key)
    return render_template("admin/list.html", key=key, ent=ent, rows=query(f"SELECT * FROM {ent['table']} ORDER BY {ent['order']}"))


@app.route("/admin/<key>/new", methods=["GET", "POST"])
@app.route("/admin/<key>/<int:rid>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit(key, rid=None):
    ent = get_ent(key)
    row = query(f"SELECT * FROM {ent['table']} WHERE id=?", (rid,), one=True) if rid else None
    if rid and not row:
        abort(404)
    row = dict(row) if row else None
    if request.method == "POST":
        data, errors = {}, []
        for f in ent["fields"]:
            n, t = f["name"], f["type"]
            if t == "image":
                old = row[n] if row else ""
                data[n] = old
                up = request.files.get(n)
                try:
                    if up and up.filename:
                        data[n] = save_upload(up)
                        drop_file(old)
                    elif request.form.get(n + "_remove"):
                        data[n] = ""
                        drop_file(old)
                except ValueError as exc:
                    errors.append(str(exc))
            elif t == "check":
                data[n] = 1 if request.form.get(n) else 0
            elif t == "number":
                try:
                    data[n] = int(request.form.get(n, "100") or 100)
                except ValueError:
                    data[n] = 100
            else:
                data[n] = request.form.get(n, "").strip()
            if f.get("req") and not data[n]:
                errors.append(f"“{f['label']}” is required.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("admin/form.html", key=key, ent=ent, row=data | ({"id": rid} if rid else {}))
        if "slug" in data:
            data["slug"] = db.unique_slug(ent["table"], data["slug"] or data["title"], rid)
        if ent["table"] in ("projects", "services", "posts", "clients"):
            data["sample"] = 0                              # once you save it, it's no longer "sample"
        cols = list(data)
        if rid:
            execute(f"UPDATE {ent['table']} SET " + ",".join(f"{c}=?" for c in cols) + " WHERE id=?", [data[c] for c in cols] + [rid])
        else:
            execute(f"INSERT INTO {ent['table']} (" + ",".join(cols) + ") VALUES (" + ",".join("?" * len(cols)) + ")", [data[c] for c in cols])
        flash(f"{ent['one']} saved.", "ok")
        return redirect(url_for("admin_list", key=key))
    return render_template("admin/form.html", key=key, ent=ent, row=row)


@app.route("/admin/<key>/<int:rid>/delete", methods=["POST"])
@admin_required
def admin_delete(key, rid):
    ent = get_ent(key)
    row = query(f"SELECT * FROM {ent['table']} WHERE id=?", (rid,), one=True) or abort(404)
    for f in ent["fields"]:
        if f["type"] == "image":
            drop_file(row[f["name"]])
    execute(f"DELETE FROM {ent['table']} WHERE id=?", (rid,))
    flash(f"{ent['one']} deleted.", "ok")
    return redirect(url_for("admin_list", key=key))


@app.route("/admin/pricing/<int:rid>/quick-price", methods=["POST"])
@admin_required
def admin_quick_price(rid):
    """Update a pricing package's showcase price inline from the admin list."""
    price = (request.form.get("price") or "").strip()[:80]
    if not price:
        flash("Please enter a price or label to showcase.", "error")
        return redirect(url_for("admin_list", key="pricing"))
    execute("UPDATE pricing SET price=? WHERE id=?", (price, rid))
    flash("Pricing showcase updated.", "ok")
    return redirect(url_for("admin_list", key="pricing"))


@app.route("/admin/clear-samples", methods=["POST"])
@admin_required
def admin_clear_samples():
    for t in ("projects", "clients", "posts"):
        execute(f"DELETE FROM {t} WHERE sample=1")
    flash("Sample projects, clients and posts removed. Add your own real work from the menu.", "ok")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/chatbot", methods=["GET", "POST"])
@admin_required
def admin_chatbot():
    if request.method == "POST":
        if request.form.get("reset"):
            execute("DELETE FROM settings WHERE key LIKE 'cb:%'")
            flash("Chatbot settings reset to defaults.", "ok")
        else:
            execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    ("cb:enabled", "1" if request.form.get("enabled") else "0"))
            for k in ("name", "welcome", "system", "knowledge", "suggestions", "provider", "model", "max_history", "max_tokens"):
                execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                        ("cb:" + k, (request.form.get(k) or "").strip()))
            flash("AI Chatbot settings saved.", "ok")
        return redirect(url_for("admin_chatbot"))
    cfg = get_chatbot_cfg()
    key_status = {
        "gemini": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
        "openai": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
        "groq": bool(os.environ.get("GROQ_API_KEY", "").strip()),
    }
    return render_template("admin/chatbot.html", cfg=cfg, key_status=key_status)


# ---- settings, security, backup --------------------------------------------
@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def admin_settings():
    if request.method == "POST":
        if request.form.get("reset"):
            execute("DELETE FROM settings WHERE key LIKE 's:%'")
            flash("Settings reset to the values in config.py.", "ok")
        else:
            for key, *_ in SETTING_FIELDS:
                execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("s:" + key, request.form.get(key, "").strip()))
            flash("Settings saved — your site is updated.", "ok")
        return redirect(url_for("admin_settings"))
    groups = {}
    for key, label, group, help_ in SETTING_FIELDS:
        groups.setdefault(group, []).append(dict(key=key, label=label, help=help_, long=key in LONG_FIELDS))
    return render_template("admin/settings.html", groups=groups, values=get_settings())


@app.route("/admin/security", methods=["GET", "POST"])
@admin_required
def admin_security():
    if request.method == "POST":
        old, new, again = (request.form.get(k, "") for k in ("old", "new", "again"))
        if not check_password(old):
            flash("Current password is wrong.", "error")
        elif len(new) < 8:
            flash("New password must be at least 8 characters.", "error")
        elif new != again:
            flash("The two new passwords don't match.", "error")
        else:
            execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_password_hash', ?)", (generate_password_hash(new),))
            execute("DELETE FROM settings WHERE key='s:must_change_password'")
            flash("Password changed.", "ok")
            return redirect(url_for("admin_security"))
    return render_template("admin/security.html")


@app.route("/admin/backup")
@admin_required
def admin_backup():
    return send_file(db.DB_PATH, as_attachment=True, download_name=f"nexora-backup-{datetime.now():%Y%m%d-%H%M}.db")


# ---------------------------------------------------------------------------
# PUBLIC OFFER PAGES & SAFE PAGE BUILDER RENDERER
# ---------------------------------------------------------------------------
def _load_page_sections(page_id):
    rows = query("SELECT * FROM offer_page_sections WHERE page_id=? AND is_visible=1 ORDER BY sort_order ASC, id ASC", (page_id,))
    out = []
    for r in rows:
        d = dict(r)
        d["data"] = ce.safe_json_loads(d.get("data_json"), {})
        out.append(d)
    return out


@app.route("/offers/<slug>")
def offer_detail(slug):
    row = query("SELECT * FROM offers WHERE slug=?", (slug,), one=True) or abort(404)
    if not row["active"] and not session.get("admin"):
        abort(404)
    if not row["enable_page"] and not session.get("admin"):
        abort(404)
    camp = query("SELECT * FROM campaigns WHERE id=?", (row["campaign_id"],), one=True)
    offer = ce.enrich_offer(dict(row), dict(camp) if camp else None)
    page = query("SELECT * FROM offer_pages WHERE offer_id=? AND status='published' ORDER BY id DESC LIMIT 1", (row["id"],), one=True)
    sections = _load_page_sections(page["id"]) if page else []
    return render_template("offer_detail.html", offer=offer, campaign=camp, builder_sections=sections, has_countdown=True)


@app.route("/p/<slug>")
def offer_page_view(slug):
    page = query("SELECT * FROM offer_pages WHERE slug=?", (slug,), one=True) or abort(404)
    is_preview = request.args.get("preview") == "1" and session.get("admin")
    if page["status"] != "published" and not is_preview:
        abort(404)
    camp = query("SELECT * FROM campaigns WHERE id=?", (page["campaign_id"],), one=True) if page["campaign_id"] else None
    sections = _load_page_sections(page["id"])
    return render_template("offer_page.html", page=page, campaign=camp, sections=sections, has_countdown=True)


# ---------------------------------------------------------------------------
# ADMIN: CAMPAIGN STUDIO & THEME ENGINE
# ---------------------------------------------------------------------------
@app.route("/admin/campaigns")
@admin_required
def admin_campaigns():
    rows = query(
        "SELECT c.*, t.primary_color, t.secondary_color,"
        " (SELECT COUNT(*) FROM offers o WHERE o.campaign_id=c.id) AS offer_count"
        " FROM campaigns c LEFT JOIN campaign_theme_settings t ON t.campaign_id=c.id ORDER BY c.id"
    )
    active_camp = next((r for r in rows if r["is_active"]), None)
    return render_template("admin/campaigns.html", campaigns=rows, active_camp=active_camp)


@app.route("/admin/campaigns/normal", methods=["POST"])
@admin_required
def admin_campaigns_normal():
    ce.deactivate_all_campaigns()
    flash("Restored Normal NEXORA appearance (all seasonal campaigns turned OFF).", "ok")
    return redirect(url_for("admin_campaigns"))


@app.route("/admin/campaigns/<int:cid>/activate", methods=["POST"])
@admin_required
def admin_campaign_activate(cid):
    query("SELECT id FROM campaigns WHERE id=?", (cid,), one=True) or abort(404)
    ce.activate_campaign(cid)
    flash("Campaign activated.", "ok")
    return redirect(url_for("admin_campaigns"))


@app.route("/admin/campaigns/<int:cid>/update", methods=["POST"])
@admin_required
def admin_campaign_update(cid):
    camp = query("SELECT * FROM campaigns WHERE id=?", (cid,), one=True) or abort(404)
    before = dict(camp)
    f = request.form
    execute(
        "UPDATE campaigns SET headline=?, banner_text=?, badge_text=?, cta_text=?, cta_url=?, countdown_end=?,"
        " show_banner=?, show_countdown=?, show_decorations=?, updated_at=? WHERE id=?",
        (
            (f.get("headline") or "").strip()[:160],
            (f.get("banner_text") or "").strip()[:220],
            (f.get("badge_text") or "").strip()[:50],
            (f.get("cta_text") or "").strip()[:60],
            (f.get("cta_url") or "/pricing").strip()[:200],
            (f.get("countdown_end") or "").strip()[:40],
            1 if f.get("show_banner") else 0,
            1 if f.get("show_countdown") else 0,
            1 if f.get("show_decorations") else 0,
            db.now(),
            cid,
        ),
    )
    after = dict(query("SELECT * FROM campaigns WHERE id=?", (cid,), one=True))
    ce.log_revision("campaign", cid, "update", f"Updated {camp['name']} copy/settings", before, after)
    flash(f"{camp['name']} settings saved.", "ok")
    return redirect(url_for("admin_campaigns"))


@app.route("/admin/campaigns/<int:cid>/theme", methods=["GET", "POST"])
@admin_required
def admin_campaign_theme(cid):
    camp = query("SELECT * FROM campaigns WHERE id=?", (cid,), one=True) or abort(404)
    if request.method == "POST":
        mode = request.form.get("mode", "publish")
        if mode == "reset":
            ce.reset_campaign_theme(cid)
            flash(f"{camp['name']} theme reset to defaults.", "ok")
            return redirect(url_for("admin_campaign_theme", cid=cid))
        f = request.form
        fields = {
            "primary_color": (f.get("primary_color") or "#e8c56b")[:20],
            "secondary_color": (f.get("secondary_color") or "#7020cb")[:20],
            "bg_accent": (f.get("bg_accent") or "#140b24")[:20],
            "banner_bg": (f.get("banner_bg") or "#1a102b")[:20],
            "banner_text_color": (f.get("banner_text_color") or "#ffffff")[:20],
            "button_bg": (f.get("button_bg") or "#e8c56b")[:20],
            "button_text": (f.get("button_text") or "#090910")[:20],
            "badge_bg": (f.get("badge_bg") or "#e8c56b")[:20],
            "badge_text_color": (f.get("badge_text_color") or "#090910")[:20],
            "border_color": (f.get("border_color") or "#e8c56b")[:20],
            "glow_intensity": max(0, min(100, int(f.get("glow_intensity") or 55))),
            "decoration_intensity": max(0, min(100, int(f.get("decoration_intensity") or 50))),
            "deco_preset": f.get("deco_preset") if f.get("deco_preset") in ("minimal", "balanced", "rich") else "balanced",
            "animation_speed": f.get("animation_speed") if f.get("animation_speed") in ("slow", "normal", "fast") else "normal",
            "animations_enabled": 1 if f.get("animations_enabled") else 0,
            "typo_accent": f.get("typo_accent") if f.get("typo_accent") in ("Fraunces NX", "Mulish NX") else "Fraunces NX",
            "bg_effects": 1 if f.get("bg_effects") else 0,
            "header_effects": 1 if f.get("header_effects") else 0,
            "hero_effects": 1 if f.get("hero_effects") else 0,
            "card_effects": 1 if f.get("card_effects") else 0,
            "footer_effects": 1 if f.get("footer_effects") else 0,
            "banner_position": f.get("banner_position") if f.get("banner_position") in ("top", "bottom") else "top",
        }
        before = dict(query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (cid,), one=True) or {})
        if mode == "draft":
            execute("UPDATE campaign_theme_settings SET draft_json=?, updated_at=? WHERE campaign_id=?", (json.dumps(fields), db.now(), cid))
            flash("Theme draft saved. Click Live Preview to inspect it.", "ok")
        else:
            sets = ", ".join(f"{k}=?" for k in fields)
            execute(f"UPDATE campaign_theme_settings SET {sets}, draft_json='', updated_at=? WHERE campaign_id=?", list(fields.values()) + [db.now(), cid])
            after = dict(query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (cid,), one=True) or {})
            ce.log_revision("campaign_theme", cid, "update", f"Published {camp['name']} theme", before, after)
            flash(f"{camp['name']} theme published.", "ok")
        return redirect(url_for("admin_campaign_theme", cid=cid))
    theme = ce.get_campaign_theme(cid, use_draft=True)
    return render_template("admin/campaign_theme.html", camp=camp, theme=theme)


# ---------------------------------------------------------------------------
# ADMIN: OFFER MANAGEMENT SYSTEM
# ---------------------------------------------------------------------------
@app.route("/admin/offers")
@admin_required
def admin_offers():
    filter_cid = request.args.get("campaign_id", type=int)
    campaigns = query("SELECT id, name FROM campaigns ORDER BY id")
    sql = "SELECT o.*, c.name AS campaign_name FROM offers o JOIN campaigns c ON c.id=o.campaign_id"
    args = ()
    if filter_cid:
        sql += " WHERE o.campaign_id=?"
        args = (filter_cid,)
    sql += " ORDER BY o.priority ASC, o.id DESC"
    offers = [ce.enrich_offer(dict(r)) for r in query(sql, args)]
    return render_template("admin/offers.html", offers=offers, campaigns=campaigns, filter_cid=filter_cid)


@app.route("/admin/offers/new", methods=["GET", "POST"])
@app.route("/admin/offers/<int:oid>/edit", methods=["GET", "POST"])
@admin_required
def admin_offer_edit(oid=None):
    offer = query("SELECT * FROM offers WHERE id=?", (oid,), one=True) if oid else None
    if oid and not offer:
        abort(404)
    campaigns = query("SELECT id, name FROM campaigns ORDER BY id")
    if request.method == "POST":
        f = request.form
        cid = int(f.get("campaign_id") or campaigns[0]["id"])
        title = (f.get("title") or "").strip()[:140]
        if not title:
            flash("Offer title is required.", "error")
            return render_template("admin/offer_form.html", offer=offer, campaigns=campaigns)
        slug = db.unique_slug("offers", (f.get("slug") or title), exclude_id=oid)
        is_cq = 1 if f.get("is_custom_quote") else 0
        dtype = f.get("discount_type") if f.get("discount_type") in ("percentage", "fixed", "none") else "none"
        orig, final_p, _ = ce.compute_offer_pricing(f.get("original_price"), dtype, f.get("discount_value"), f.get("discounted_price"), is_cq)
        f_promo = request.files.get("promo_image")
        f_banner = request.files.get("banner_image")
        promo_img = (save_upload(f_promo) if f_promo and f_promo.filename else None) or (offer["promo_image"] if offer else "")
        banner_img = (save_upload(f_banner) if f_banner and f_banner.filename else None) or (offer["banner_image"] if offer else "")
        vals = (
            cid, title, slug, f.get("offer_type") or "discount", (f.get("description") or "").strip(),
            promo_img, banner_img, dtype, float(f.get("discount_value") or 0), orig, final_p, is_cq,
            (f.get("bonus_services") or "").strip(), (f.get("benefits") or "").strip(), (f.get("terms") or "").strip(),
            (f.get("cta_text") or "Claim This Offer").strip()[:60], "grad",
            1 if f.get("enable_whatsapp") else 0, 1 if f.get("enable_contact") else 0, 1 if f.get("enable_page") else 0,
            int(f.get("priority") or 100), 1 if f.get("active") else 0, db.now(),
        )
        if oid:
            before = dict(offer)
            execute(
                "UPDATE offers SET campaign_id=?, title=?, slug=?, offer_type=?, description=?, promo_image=?, banner_image=?,"
                " discount_type=?, discount_value=?, original_price=?, discounted_price=?, is_custom_quote=?,"
                " bonus_services=?, benefits=?, terms=?, cta_text=?, cta_style=?, enable_whatsapp=?, enable_contact=?,"
                " enable_page=?, priority=?, active=?, updated_at=? WHERE id=?",
                vals + (oid,),
            )
            after = dict(query("SELECT * FROM offers WHERE id=?", (oid,), one=True))
            ce.log_revision("offer", oid, "update", f"Updated offer: {title}", before, after)
            flash("Offer updated.", "ok")
        else:
            new_id = execute(
                "INSERT INTO offers (campaign_id, title, slug, offer_type, description, promo_image, banner_image,"
                " discount_type, discount_value, original_price, discounted_price, is_custom_quote,"
                " bonus_services, benefits, terms, cta_text, cta_style, enable_whatsapp, enable_contact,"
                " enable_page, priority, active, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                vals,
            )
            after = dict(query("SELECT * FROM offers WHERE id=?", (new_id,), one=True))
            ce.log_revision("offer", new_id, "create", f"Created offer: {title}", {}, after)
            flash("Offer created.", "ok")
        return redirect(url_for("admin_offers"))
    return render_template("admin/offer_form.html", offer=offer, campaigns=campaigns)


@app.route("/admin/offers/<int:oid>/duplicate", methods=["POST"])
@admin_required
def admin_offer_duplicate(oid):
    o = query("SELECT * FROM offers WHERE id=?", (oid,), one=True) or abort(404)
    new_title = f"{o['title']} (Copy)"
    slug = db.unique_slug("offers", new_title)
    new_id = execute(
        "INSERT INTO offers (campaign_id, title, slug, offer_type, description, promo_image, banner_image,"
        " discount_type, discount_value, original_price, discounted_price, is_custom_quote,"
        " bonus_services, benefits, terms, cta_text, cta_style, enable_whatsapp, enable_contact,"
        " enable_page, priority, active, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            o["campaign_id"], new_title, slug, o["offer_type"], o["description"], o["promo_image"], o["banner_image"],
            o["discount_type"], o["discount_value"], o["original_price"], o["discounted_price"], o["is_custom_quote"],
            o["bonus_services"], o["benefits"], o["terms"], o["cta_text"], o["cta_style"], o["enable_whatsapp"],
            o["enable_contact"], o["enable_page"], o["priority"], 0, db.now(),
        ),
    )
    ce.log_revision("offer", new_id, "create", f"Duplicated offer: {new_title}", {}, {"id": new_id})
    flash("Offer duplicated (saved as disabled).", "ok")
    return redirect(url_for("admin_offers"))


@app.route("/admin/offers/<int:oid>/delete", methods=["POST"])
@admin_required
def admin_offer_delete(oid):
    o = query("SELECT * FROM offers WHERE id=?", (oid,), one=True) or abort(404)
    before = dict(o)
    execute("DELETE FROM offers WHERE id=?", (oid,))
    ce.log_revision("offer", oid, "delete", f"Deleted offer: {o['title']}", before, {})
    flash("Offer deleted.", "ok")
    return redirect(url_for("admin_offers"))


# ---------------------------------------------------------------------------
# ADMIN: VISUAL OFFER PAGE BUILDER
# ---------------------------------------------------------------------------
@app.route("/admin/page-builder")
@admin_required
def admin_page_builder():
    pages = query("SELECT * FROM offer_pages ORDER BY id DESC")
    offers = query("SELECT id, title FROM offers ORDER BY id DESC")
    pid = request.args.get("page_id", type=int) or (pages[0]["id"] if pages else None)
    current = query("SELECT * FROM offer_pages WHERE id=?", (pid,), one=True) if pid else None
    sections = []
    if current:
        for r in query("SELECT * FROM offer_page_sections WHERE page_id=? ORDER BY sort_order ASC, id ASC", (current["id"],)):
            d = dict(r)
            d["data"] = ce.safe_json_loads(d.get("data_json"), {})
            sections.append(d)
    return render_template("admin/page_builder.html", pages=pages, offers=offers, current_page=current, sections=sections, block_types=ce.ALLOWED_BLOCK_TYPES)


@app.route("/admin/page-builder/create", methods=["POST"])
@admin_required
def admin_page_create():
    title = (request.form.get("title") or "").strip()[:120]
    if not title:
        flash("Page title is required.", "error")
        return redirect(url_for("admin_page_builder"))
    offer_id = request.form.get("offer_id", type=int)
    slug = db.unique_slug("offer_pages", title)
    pid = execute("INSERT INTO offer_pages (offer_id, title, slug, status, updated_at) VALUES (?,?,?,'draft',?)", (offer_id, title, slug, db.now()))
    flash("Offer page created.", "ok")
    return redirect(url_for("admin_page_builder", page_id=pid))


@app.route("/admin/page-builder/<int:page_id>/status", methods=["POST"])
@admin_required
def admin_page_status(page_id):
    st = "published" if request.form.get("status") == "published" else "draft"
    execute("UPDATE offer_pages SET status=?, updated_at=? WHERE id=?", (st, db.now(), page_id))
    flash(f"Page marked as {st}.", "ok")
    return redirect(url_for("admin_page_builder", page_id=page_id))


@app.route("/admin/page-builder/<int:page_id>/add-section", methods=["POST"])
@admin_required
def admin_page_add_section(page_id):
    f = request.form
    btype = f.get("block_type") if f.get("block_type") in ce.ALLOWED_BLOCK_SET else "text"
    bg = f.get("bg_style") if f.get("bg_style") in ("dark", "accent", "card") else "dark"
    sp = f.get("spacing") if f.get("spacing") in ("compact", "normal", "spacious") else "normal"
    url_val = (f.get("cta_url") or "").strip()
    data = {"heading": (f.get("heading") or "").strip(), "body": (f.get("body") or "").strip(), "items": (f.get("body") or "").strip(),
            "cta_text": (f.get("cta_text") or "").strip(), "cta_url": url_val, "target_date": url_val, "image_url": url_val, "video_url": url_val}
    max_sort = query("SELECT COALESCE(MAX(sort_order), 0) m FROM offer_page_sections WHERE page_id=?", (page_id,), one=True)["m"]
    execute(
        "INSERT INTO offer_page_sections (page_id, block_type, sort_order, bg_style, spacing, data_json, is_visible, updated_at)"
        " VALUES (?,?,?,?,?,?,1,?)",
        (page_id, btype, max_sort + 10, bg, sp, json.dumps(data, ensure_ascii=False), db.now()),
    )
    flash("Section added.", "ok")
    return redirect(url_for("admin_page_builder", page_id=page_id))


@app.route("/admin/page-builder/section/<int:sec_id>/edit", methods=["POST"])
@admin_required
def admin_page_section_edit(sec_id):
    sec = query("SELECT * FROM offer_page_sections WHERE id=?", (sec_id,), one=True) or abort(404)
    f = request.form
    bg = f.get("bg_style") if f.get("bg_style") in ("dark", "accent", "card") else "dark"
    url_val = (f.get("cta_url") or "").strip()
    data = ce.safe_json_loads(sec["data_json"], {})
    data.update({"heading": (f.get("heading") or "").strip(), "body": (f.get("body") or "").strip(), "items": (f.get("body") or "").strip(),
                 "cta_text": (f.get("cta_text") or "").strip(), "cta_url": url_val, "target_date": url_val, "image_url": url_val, "video_url": url_val})
    execute("UPDATE offer_page_sections SET bg_style=?, data_json=?, updated_at=? WHERE id=?", (bg, json.dumps(data, ensure_ascii=False), db.now(), sec_id))
    flash("Section updated.", "ok")
    return redirect(url_for("admin_page_builder", page_id=sec["page_id"]))


@app.route("/admin/page-builder/section/<int:sec_id>/action", methods=["POST"])
@admin_required
def admin_page_section_action(sec_id):
    sec = query("SELECT * FROM offer_page_sections WHERE id=?", (sec_id,), one=True) or abort(404)
    act = request.form.get("act")
    pid = sec["page_id"]
    if act == "del":
        execute("DELETE FROM offer_page_sections WHERE id=?", (sec_id,))
    elif act == "dup":
        execute(
            "INSERT INTO offer_page_sections (page_id, block_type, sort_order, bg_style, spacing, data_json, is_visible, updated_at)"
            " VALUES (?,?,?,?,?,?,1,?)",
            (pid, sec["block_type"], sec["sort_order"] + 5, sec["bg_style"], sec["spacing"], sec["data_json"], db.now()),
        )
    elif act in ("up", "down"):
        op = "<" if act == "up" else ">"
        order = "DESC" if act == "up" else "ASC"
        other = query(f"SELECT * FROM offer_page_sections WHERE page_id=? AND sort_order {op} ? ORDER BY sort_order {order} LIMIT 1", (pid, sec["sort_order"]), one=True)
        if other:
            execute("UPDATE offer_page_sections SET sort_order=? WHERE id=?", (other["sort_order"], sec["id"]))
            execute("UPDATE offer_page_sections SET sort_order=? WHERE id=?", (sec["sort_order"], other["id"]))
    return redirect(url_for("admin_page_builder", page_id=pid))


# ---------------------------------------------------------------------------
# ADMIN: NEXORA AI WEBSITE MANAGER & CHANGE HISTORY / UNDO
# ---------------------------------------------------------------------------
@app.route("/admin/ai")
@admin_required
def admin_nexora_ai():
    recent_ai = query("SELECT * FROM ai_action_history ORDER BY id DESC LIMIT 12")
    pending = []
    for r in query("SELECT * FROM ai_action_history WHERE status='pending' ORDER BY id DESC LIMIT 6"):
        d = dict(r)
        d["actions"] = ce.safe_json_loads(d.get("proposed_actions_json"), [])
        pending.append(d)
    return render_template("admin/nexora_ai.html", ai_status=nai.get_ai_provider_status(), recent_ai=recent_ai, pending_ai=pending)


@app.route("/admin/ai/propose", methods=["POST"])
@admin_required
def admin_ai_propose():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt") or "").strip()
    mode = str(data.get("mode") or "chat").strip()[:30]
    if not prompt:
        return jsonify(ok=False, message="Please enter an instruction."), 400
    res, err = nai.propose_ai_actions(prompt, mode=mode)
    if err:
        return jsonify(ok=False, message=err), 502
    return jsonify(ok=True, proposal=res)


@app.route("/admin/ai/approve/<int:hid>", methods=["POST"])
@admin_required
def admin_ai_approve(hid):
    ok, msg = nai.approve_ai_proposal(hid)
    flash(msg, "ok" if ok else "error")
    return redirect(url_for("admin_nexora_ai"))


@app.route("/admin/ai/reject/<int:hid>", methods=["POST"])
@admin_required
def admin_ai_reject(hid):
    nai.reject_ai_proposal(hid)
    flash("AI proposal rejected. No changes were applied.", "ok")
    return redirect(url_for("admin_nexora_ai"))


@app.route("/admin/history")
@admin_required
def admin_history():
    revisions = query("SELECT * FROM content_revisions ORDER BY id DESC LIMIT 100")
    return render_template("admin/history.html", revisions=revisions)


@app.route("/admin/history/undo/<int:rid>", methods=["POST"])
@admin_required
def admin_history_undo(rid):
    ok, msg = ce.undo_revision(rid)
    flash(msg, "ok" if ok else "error")
    return redirect(url_for("admin_history"))


if __name__ == "__main__":
    print(f"\n  {config.SITE_NAME} is running  ->  http://{config.HOST}:{config.PORT}")
    print(f"  Admin panel                ->  http://{config.HOST}:{config.PORT}/admin\n  (press Ctrl+C to stop)\n")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)

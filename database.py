"""SQLite layer for NEXORA WEB — schema, tiny helpers, starter (sample) content."""
import json
import os
import re
import sqlite3
import re

try:
    import psycopg
except ImportError:
    psycopg = None
from datetime import datetime

from flask import g

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "instance", "nexora.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS projects (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
  client TEXT, category TEXT, year TEXT, summary TEXT, body TEXT, cover TEXT, link TEXT,
  featured INTEGER DEFAULT 1, sort INTEGER DEFAULT 100, sample INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS services (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
  tagline TEXT, summary TEXT, body TEXT, features TEXT, sort INTEGER DEFAULT 100, sample INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
  tag TEXT, excerpt TEXT, body TEXT, cover TEXT, published INTEGER DEFAULT 1, sample INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS clients (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, logo TEXT, url TEXT,
  sort INTEGER DEFAULT 100, sample INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, phone TEXT, service TEXT,
  budget TEXT, message TEXT, ip TEXT, is_read INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT, rating INTEGER NOT NULL,
  category TEXT NOT NULL, message TEXT NOT NULL, ip TEXT,
  is_read INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS stats (day TEXT, path TEXT, hits INTEGER DEFAULT 0, PRIMARY KEY (day, path));
CREATE TABLE IF NOT EXISTS team (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
  position TEXT, short_intro TEXT, biography TEXT, photo TEXT, skills TEXT,
  instagram TEXT, linkedin TEXT, github TEXT, portfolio TEXT, other_social TEXT,
  active INTEGER DEFAULT 1, sort INTEGER DEFAULT 100, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS pricing (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, slug TEXT UNIQUE NOT NULL,
  description TEXT, audience TEXT, price TEXT DEFAULT 'Custom Quote', features TEXT,
  pages TEXT, delivery TEXT, included TEXT, additional_charges TEXT,
  popular INTEGER DEFAULT 0, active INTEGER DEFAULT 1, sort INTEGER DEFAULT 100,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS faqs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT NOT NULL, answer TEXT NOT NULL,
  active INTEGER DEFAULT 1, sort INTEGER DEFAULT 100, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS media (
  id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL, path TEXT NOT NULL,
  alt_text TEXT, size INTEGER DEFAULT 0, mime_type TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS uploaded_files (filename TEXT PRIMARY KEY, content BYTEA NOT NULL, mime_type TEXT DEFAULT 'application/octet-stream');
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  edition TEXT NOT NULL,
  is_active INTEGER DEFAULT 0,
  status TEXT DEFAULT 'published',
  headline TEXT DEFAULT '',
  subheadline TEXT DEFAULT '',
  banner_text TEXT DEFAULT '',
  cta_text TEXT DEFAULT 'Claim Offer',
  cta_url TEXT DEFAULT '/pricing',
  countdown_end TEXT DEFAULT '',
  badge_text TEXT DEFAULT '',
  banner_image TEXT DEFAULT '',
  show_banner INTEGER DEFAULT 1,
  show_countdown INTEGER DEFAULT 1,
  show_decorations INTEGER DEFAULT 1,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS campaign_theme_settings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER UNIQUE NOT NULL,
  primary_color TEXT DEFAULT '#e8c56b',
  secondary_color TEXT DEFAULT '#7020cb',
  bg_accent TEXT DEFAULT '#140b24',
  banner_bg TEXT DEFAULT '#1a102b',
  banner_text_color TEXT DEFAULT '#ffffff',
  button_bg TEXT DEFAULT '#e8c56b',
  button_text TEXT DEFAULT '#090910',
  badge_bg TEXT DEFAULT '#e8c56b',
  badge_text_color TEXT DEFAULT '#090910',
  border_color TEXT DEFAULT '#e8c56b',
  glow_intensity INTEGER DEFAULT 55,
  decoration_intensity INTEGER DEFAULT 50,
  animation_speed TEXT DEFAULT 'normal',
  animations_enabled INTEGER DEFAULT 1,
  typo_accent TEXT DEFAULT 'Fraunces NX',
  bg_effects INTEGER DEFAULT 1,
  banner_position TEXT DEFAULT 'top',
  effects_json TEXT DEFAULT '{}',
  draft_json TEXT DEFAULT '',
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS offers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  offer_type TEXT DEFAULT 'discount',
  description TEXT DEFAULT '',
  promo_image TEXT DEFAULT '',
  banner_image TEXT DEFAULT '',
  discount_type TEXT DEFAULT 'percentage',
  discount_value REAL DEFAULT 0,
  original_price REAL,
  discounted_price REAL,
  is_custom_quote INTEGER DEFAULT 0,
  bonus_services TEXT DEFAULT '',
  benefits TEXT DEFAULT '',
  terms TEXT DEFAULT '',
  cta_text TEXT DEFAULT 'Claim This Offer',
  cta_style TEXT DEFAULT 'grad',
  enable_whatsapp INTEGER DEFAULT 1,
  enable_contact INTEGER DEFAULT 1,
  enable_page INTEGER DEFAULT 1,
  priority INTEGER DEFAULT 100,
  active INTEGER DEFAULT 1,
  featured INTEGER DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS offer_pages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  offer_id INTEGER,
  campaign_id INTEGER,
  title TEXT NOT NULL,
  slug TEXT UNIQUE NOT NULL,
  meta_description TEXT DEFAULT '',
  status TEXT DEFAULT 'draft',
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (offer_id) REFERENCES offers(id) ON DELETE SET NULL,
  FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL);
CREATE TABLE IF NOT EXISTS offer_page_sections (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  page_id INTEGER NOT NULL,
  block_type TEXT NOT NULL,
  sort_order INTEGER DEFAULT 10,
  bg_style TEXT DEFAULT 'dark',
  spacing TEXT DEFAULT 'normal',
  data_json TEXT DEFAULT '{}',
  is_visible INTEGER DEFAULT 1,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (page_id) REFERENCES offer_pages(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS campaign_activity (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER,
  action TEXT NOT NULL,
  details TEXT DEFAULT '',
  actor TEXT DEFAULT 'admin',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ai_action_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mode TEXT DEFAULT 'chat',
  user_prompt TEXT NOT NULL,
  ai_reply TEXT DEFAULT '',
  proposed_actions_json TEXT DEFAULT '[]',
  status TEXT DEFAULT 'pending',
  before_snapshot_json TEXT DEFAULT '{}',
  after_snapshot_json TEXT DEFAULT '{}',
  actor TEXT DEFAULT 'admin',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  resolved_at TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS content_revisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  entity_type TEXT NOT NULL,
  entity_id TEXT DEFAULT '',
  action TEXT NOT NULL,
  summary TEXT DEFAULT '',
  before_json TEXT DEFAULT '{}',
  after_json TEXT DEFAULT '{}',
  actor TEXT DEFAULT 'admin',
  source TEXT DEFAULT 'admin',
  can_undo INTEGER DEFAULT 1,
  undone INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_campaigns_active ON campaigns(is_active);
CREATE INDEX IF NOT EXISTS idx_offers_campaign_active ON offers(campaign_id, active, priority);
CREATE INDEX IF NOT EXISTS idx_offer_pages_slug ON offer_pages(slug);
CREATE INDEX IF NOT EXISTS idx_offer_sections_page ON offer_page_sections(page_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_revisions_created ON content_revisions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ai_history_created ON ai_action_history(status, created_at DESC);
"""


def hybrid_row(cursor):
    names = [col.name for col in cursor.description]
    class Row(dict):
        def __getitem__(self, key):
            if isinstance(key, int): return tuple(self.values())[key]
            return super().__getitem__(key)
    return lambda values: Row(zip(names, values))

class PgCursor:
    def __init__(self, cursor, lastrowid=None):
        self._cursor = cursor
        self.lastrowid = lastrowid
    def fetchall(self): return self._cursor.fetchall()
    def fetchone(self): return self._cursor.fetchone()
    def close(self): return self._cursor.close()

class PgConnection:
    def __init__(self, connection): self.connection = connection
    @staticmethod
    def _sql(sql):
        raw = sql.strip()
        ignore = raw.upper().startswith("INSERT OR IGNORE INTO ")
        replace = raw.upper().startswith("INSERT OR REPLACE INTO SETTINGS ")
        if ignore: raw = re.sub(r"(?i)^INSERT OR IGNORE INTO", "INSERT INTO", raw)
        if replace: raw = re.sub(r"(?i)^INSERT OR REPLACE INTO", "INSERT INTO", raw)
        raw = raw.replace("?", "%s")
        if replace: raw += " ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value"
        elif ignore: raw += " ON CONFLICT DO NOTHING"
        return raw
    def execute(self, sql, args=()):
        statement = self._sql(sql)
        wants_id = statement.lstrip().upper().startswith("INSERT INTO") and re.search(r"(?i)INSERT INTO\s+(settings|stats)\b", statement) is None
        if wants_id and " RETURNING " not in statement.upper(): statement += " RETURNING id"
        cur = self.connection.execute(statement, args or ())
        last_id = None
        if wants_id:
            row = cur.fetchone()
            last_id = row["id"] if row else None
        return PgCursor(cur, last_id)
    def executemany(self, sql, rows):
        return PgCursor(self.connection.cursor().executemany(self._sql(sql), rows))
    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip(): self.execute(statement)
    def commit(self): self.connection.commit()
    def close(self): self.connection.close()

def get_db():
    if "db" not in g:
        url = os.environ.get("DATABASE_URL")
        if url:
            if psycopg is None: raise RuntimeError("Install psycopg to use DATABASE_URL.")
            g.db = PgConnection(psycopg.connect(url, row_factory=hybrid_row))
        else:
            raw = sqlite3.connect(DB_PATH)
            raw.row_factory = sqlite3.Row
            g.db = raw
    return g.db

def close_db(_=None):
    conn = g.pop("db", None)
    if conn is not None: conn.close()

def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows

def execute(sql, args=()):
    conn = get_db()
    cur = conn.execute(sql, args)
    conn.commit()
    return cur.lastrowid


def slugify(text):
    text = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return text or "item"


def unique_slug(table, text, exclude_id=None):
    base = slugify(text)
    slug, n = base, 2
    while True:
        row = query(f"SELECT id FROM {table} WHERE slug=?", (slug,), one=True)
        if not row or (exclude_id and row["id"] == exclude_id):
            return slug
        slug, n = f"{base}-{n}", n + 1


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Starter content. Everything marked sample=1 is DEMO ONLY — replace it from
# the admin panel (or press "Remove all sample content" on the dashboard).
# ---------------------------------------------------------------------------
PROJECTS = [
    ("Concept: Jewellery Store", "aurelio-jewels", "", "E-commerce", "2026",
     "Self-initiated concept exploring an elegant online jewellery shop.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nExplore a calm visual identity, clear product photography, and an easy path from browsing to checkout.\n\n## What this concept demonstrates\n- A consistent colour and type system\n- Mobile-first product pages\n- A sample storefront layout and shopping flow",
     "img/work/aurelio-jewels.jpg"),
    ("Concept: Natural Skincare Shop", "kaveri-naturals", "", "E-commerce", "2026",
     "Self-initiated concept for a small-batch skincare shop.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nMake product details easy to scan, with ingredients and usage information easy to find.\n\n## What this concept demonstrates\n- Clear product information hierarchy\n- A mobile-friendly shop layout\n- A sample checkout journey",
     "img/work/kaveri-naturals.jpg"),
    ("Concept: Fitness Studio Website", "pulse-studio", "", "Websites", "2026",
     "Self-initiated concept showing class information and a simple booking flow.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nHelp visitors understand class options, schedules, and how to ask about joining.\n\n## What this concept demonstrates\n- Clear class and schedule sections\n- A prominent enquiry action\n- A bright, mobile-friendly visual direction",
     "img/work/pulse-studio.jpg"),
    ("Concept: Online Learning Portal", "orbit-academy", "", "Web Apps", "2026",
     "Self-initiated concept for a learning platform and course dashboard.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nShow how a learner might browse lessons and see course progress in one place.\n\n## What this concept demonstrates\n- Course and lesson navigation\n- A sample learner dashboard\n- A considered layout for future student tools",
     "img/work/orbit-academy.jpg"),
    ("Concept: Café Menu Website", "saffron-cafe", "", "Websites", "2026",
     "Self-initiated café concept focused on menus, location, and enquiries.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nMake it easy to scan a sample menu, find the café, and learn how to get in touch.\n\n## What this concept demonstrates\n- A readable menu layout\n- Location and opening information placement\n- A phone-friendly page structure",
     "img/work/saffron-cafe.jpg"),
    ("Concept: Clinic Website", "lumen-dental", "", "Websites", "2026",
     "Self-initiated clinic concept with clear service and appointment information.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nUse calm design and plain language to help visitors find service and appointment details.\n\n## What this concept demonstrates\n- Clear service information\n- A sample appointment enquiry action\n- Accessible, mobile-friendly content structure",
     "img/work/lumen-dental.jpg"),
    ("Concept: Property Listing Website", "nova-homes", "", "Web Apps", "2026",
     "Self-initiated property concept with sample listings and search controls.",
     "This is a self-initiated concept project with a fictional brief. No client commissioned this work.\n\n## Concept direction\nExplore a way to browse sample properties and narrow results by a few useful details.\n\n## What this concept demonstrates\n- A sample property listing layout\n- Search and filter interface ideas\n- A clear property enquiry path",
     "img/work/nova-homes.jpg"),
]

SERVICES = [
    ("Website Design & Development", "website-design",
     "Fast, beautiful websites that turn visitors into customers.",
     "Custom, responsive websites designed around your goals — not a template with your logo on it.",
     "Your website is your hardest-working team member. We design it to load fast, read clearly on any phone and make the next step obvious.\n\n## How we work\nWe start with your customers and your goals, sketch the structure, design the key pages, then build and test everything before launch.\n\n## Good for\nBusinesses, studios, clinics, restaurants, consultants and anyone who needs a professional home online.",
     "Custom design, no generic templates\nMobile-first and fast\nEditable content (you stay in control)\nSEO-ready structure\nContact forms and WhatsApp links\nLaunch support and handover"),
    ("Web Apps & Dashboards", "web-applications",
     "Custom tools that run your business online.",
     "Booking systems, customer portals, admin panels and dashboards built to fit the way you actually work.",
     "When a spreadsheet and a group chat are no longer enough, a small custom app can save hours every week.\n\n## Examples\n- Booking and appointment systems\n- Customer or student portals\n- Inventory, order and invoice tools\n- Internal dashboards and reports",
     "Database-backed and fully dynamic\nSecure logins and roles\nAdmin panel for your team\nReports and CSV export\nAPI and payment integrations\nDocumentation and training"),
    ("Branding & Identity", "branding-identity",
     "A brand people recognise and remember.",
     "Logo, colour, typography and guidelines that make every touchpoint look like one confident company.",
     "Branding is the sum of every impression — your logo, your colours, your tone, your packaging, your site.\n\n## What you get\nA logo family, colour and type system, and a short guide so anyone who works with you can keep things consistent.",
     "Logo and mark design\nColour and typography system\nSocial media templates\nStationery and packaging direction\nBrand guidelines document\nSource files you own"),
    ("SEO & Growth", "growth-seo",
     "Be found, then be chosen.",
     "Technical and local SEO, analytics and content that bring the right people to your site.",
     "Great sites still need to be found. We fix the foundations first, then build momentum.\n\n## What we look at\n- Speed, structure and indexing\n- Local search and your Google Business profile\n- Content that answers real questions\n- Analytics so you can see what works",
     "Technical SEO audit\nLocal SEO set-up\nAnalytics and goal tracking\nContent plan\nMonthly progress report\nConversion improvements"),
    ("E-commerce", "ecommerce",
     "Online stores that are simple to run.",
     "Product catalogues, secure checkout and order management without the headaches.",
     "Selling online should feel as natural as selling in person. We build stores that are quick for customers and easy for you to manage.\n\n## Includes\nProduct pages, cart and checkout, payment gateway set-up, shipping options and order emails.",
     "Product catalogue and variants\nSecure payment gateway\nOrder and stock management\nDiscount codes\nAbandoned-cart improvements\nTraining for your team"),
    ("Care & Maintenance", "care-plans",
     "We keep it running, safe and fresh.",
     "Updates, backups, security checks and small changes every month, so you never worry about your site.",
     "Launching is the beginning. A care plan keeps your site fast, secure and up to date while you get on with your business.\n\n## Every month\nBackups, updates, uptime checks, small edits and a quick report.",
     "Regular backups\nSecurity and software updates\nUptime monitoring\nSmall content changes\nPerformance checks\nPriority support"),
]

CLIENTS = []  # No client claims until Nexora has real clients.

POSTS = [
    ("What does a small business website actually need?", "small-business-website-basics", "Websites",
     "Skip the bloat. These are the pages and features that earn their place.",
     "A good small-business site is simpler than most people think.\n\n## The essentials\n- **A clear home page.** Say what you do, who it is for and what to do next.\n- **Services or products.** One page each is ideal.\n- **Proof.** Real work, real reviews, real faces.\n- **Easy contact.** A form, a phone number and a WhatsApp link.\n\n## What can wait\nAnimations, mega menus and ten pages of filler. Launch the useful version, then improve it with real feedback."),
    ("Branding is more than a logo", "branding-is-more-than-a-logo", "Branding",
     "A logo is one part of a system. Here is the rest.",
     "A logo is the signature on the letter, not the letter.\n\n## What a brand really includes\n- **Voice:** how you write and speak\n- **Colour and type:** the look people recognise from across a room\n- **Consistency:** the same feeling on your site, your invoices and your packaging\n\nStart with who you serve and what you promise them. The visuals follow from there."),
    ("Five quick wins for local SEO", "quick-wins-local-seo", "Growth",
     "Small changes that help nearby customers find you.",
     "Local search is often the cheapest growth channel.\n\n## Try these first\n1. Claim and complete your Google Business profile.\n2. Keep your name, address and phone identical everywhere.\n3. Add real photos regularly.\n4. Ask happy customers for reviews, and reply to each one.\n5. Give every service its own page on your website.\n\nNone of these need a big budget, only consistency."),
]


def init_db(app):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        if psycopg is None: raise RuntimeError("Install psycopg to use DATABASE_URL.")
        raw = psycopg.connect(database_url, row_factory=hybrid_row)
        con = PgConnection(raw)
        pg_schema = re.sub(r"INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY", SCHEMA, flags=re.I)
        pg_schema = re.sub(r"REAL", "DOUBLE PRECISION", pg_schema, flags=re.I)
        con.executescript(pg_schema)
    else:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        con = sqlite3.connect(DB_PATH)
        con.executescript(SCHEMA)
    def ensure_column(table, name, definition):
        if database_url:
            row = con.execute("SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name=? AND column_name=?", (table, name)).fetchone()
            exists = row is not None
        else:
            columns = {row[1] for row in con.execute(f"PRAGMA table_info({table})").fetchall()}
            exists = name in columns
        if not exists: con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")

    ensure_column("projects", "published", "INTEGER DEFAULT 1")
    ensure_column("projects", "desktop_image", "TEXT")
    ensure_column("projects", "mobile_image", "TEXT")
    ensure_column("projects", "technologies", "TEXT")
    ensure_column("services", "active", "INTEGER DEFAULT 1")
    ensure_column("services", "image", "TEXT")
    ensure_column("services", "availability", "TEXT")
    ensure_column("messages", "business_name", "TEXT")
    ensure_column("campaign_theme_settings", "deco_preset", "TEXT DEFAULT 'balanced'")
    ensure_column("campaign_theme_settings", "header_effects", "INTEGER DEFAULT 1")
    ensure_column("campaign_theme_settings", "hero_effects", "INTEGER DEFAULT 1")
    ensure_column("campaign_theme_settings", "card_effects", "INTEGER DEFAULT 1")
    ensure_column("campaign_theme_settings", "footer_effects", "INTEGER DEFAULT 1")
    # Remove seeded fictional clients from older starter databases.
    con.execute("DELETE FROM clients WHERE sample=1")
    con.execute("UPDATE projects SET client='' WHERE sample=1")
    if con.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0 and \
       con.execute("SELECT COUNT(*) FROM settings WHERE key='seeded'").fetchone()[0] == 0:
        for i, (title, slug, client, cat, year, summary, body, cover) in enumerate(PROJECTS):
            con.execute("INSERT INTO projects (title,slug,client,category,year,summary,body,cover,featured,sort,sample)"
                        " VALUES (?,?,?,?,?,?,?,?,1,?,1)", (title, slug, client, cat, year, summary, body, cover, (i + 1) * 10))
        for i, (title, slug, tagline, summary, body, feats) in enumerate(SERVICES):
            con.execute("INSERT INTO services (title,slug,tagline,summary,body,features,sort,sample) VALUES (?,?,?,?,?,?,?,0)",
                        (title, slug, tagline, summary, body, feats, (i + 1) * 10))
        for i, name in enumerate(CLIENTS):
            con.execute("INSERT INTO clients (name,sort,sample) VALUES (?,?,1)", (name, (i + 1) * 10))
        for title, slug, tag, excerpt, body in POSTS:
            con.execute("INSERT INTO posts (title,slug,tag,excerpt,body,published,sample) VALUES (?,?,?,?,?,1,1)",
                        (title, slug, tag, excerpt, body))
        con.execute("INSERT OR REPLACE INTO settings (key,value) VALUES ('seeded','1')")
    # Keep untouched starter portfolio entries honest on older installs too.
    for title, slug, _client, category, year, summary, body, cover in PROJECTS:
        con.execute("UPDATE projects SET title=?,client='',category=?,year=?,summary=?,body=?,cover=? WHERE slug=? AND sample=1",
                    (title, category, year, summary, body, cover, slug))
    con.execute("UPDATE projects SET published=1 WHERE published IS NULL")
    old_service_slugs = ("website-design", "web-applications", "branding-identity", "growth-seo", "ecommerce", "care-plans")
    for slug in old_service_slugs:
        con.execute("UPDATE services SET active=0 WHERE slug=?", (slug,))
    nexora_services = [
        ("Business Website Development", "business-website-development", "Professional websites for established and growing businesses.", "Clear, responsive websites that present your business, services and credibility.", "A complete business website built around your goals, customers and brand.", "Custom responsive design\nClear service pages\nContact and enquiry forms\nSEO-ready structure", 10),
        ("Coaching Institute Websites", "coaching-institute-websites", "Focused websites for coaching institutes and education teams.", "Present courses, faculty, admissions and enquiry options in one clear experience.", "A structured website that helps students and parents understand courses and take the next step.", "Course pages\nAdmission enquiry\nFaculty and facility sections\nMobile-first layout", 20),
        ("Landing Page Development", "landing-pages", "High-focus pages for campaigns, launches and lead generation.", "One clear message, strong calls to action and a direct path to enquiry.", "Purpose-built landing pages for a specific offer or campaign.", "Conversion-focused layout\nResponsive design\nLead capture\nAnalytics-ready setup", 30),
        ("Portfolio Websites", "portfolio-websites", "Professional websites that showcase individual or studio work.", "Present your work with strong hierarchy, fast loading and an easy enquiry path.", "A portfolio designed to make your strongest work easy to explore.", "Project showcase\nAbout and biography\nCase studies\nContact CTA", 40),
        ("Website Redesign", "website-redesign", "Improve an existing website without losing its useful foundation.", "Modernize structure, visuals, content and usability while preserving what matters.", "A considered redesign that improves clarity and performance.", "Content and UX review\nVisual refresh\nResponsive improvements\nMigration support", 50),
        ("Responsive Website Development", "responsive-website-development", "Websites that remain clear and usable on every screen.", "Build or optimize the experience across phones, tablets and desktop devices.", "Responsive implementation based on practical testing and clean layouts.", "Mobile-first build\nCross-device testing\nPerformance optimization\nAccessible interactions", 60),
        ("Custom Website Solutions", "custom-website-solutions", "Tailored website builds for specific workflows and requirements.", "When a standard page structure is not enough, we create a focused custom solution.", "A custom website shaped around the exact features and journey you need.", "Custom feature planning\nTailored interface\nBackend integration\nLaunch support", 70),
    ]
    for title, slug, tagline, summary, body, features, sort in nexora_services:
        if con.execute("SELECT id FROM services WHERE slug=?", (slug,)).fetchone() is None:
            con.execute("INSERT INTO services (title,slug,tagline,summary,body,features,sort,sample,active) VALUES (?,?,?,?,?,?,?,?,?)",
                        (title, slug, tagline, summary, body, features, sort, 0, 1))
    if con.execute("SELECT COUNT(*) FROM team").fetchone()[0] == 0:
        team = [
            ("Apurva Pawar", "apurva-pawar", "Founder · Backend", "Foundation and backend for the ideas we build.", "", "", "Backend development, Digital systems", "", "", "", "", "", 1, 10),
            ("Pratik Pradhan", "pratik-pradhan", "Hosting · Client & Social", "Helping projects stay connected, live and supported.", "", "", "Hosting, Client handling, Social media", "", "", "", "", "", 1, 20),
            ("Vedant Gholap", "vedant-gholap", "DMS · Backend Support", "Supporting reliable websites and digital operations.", "", "", "DMS, Backend support", "", "", "", "", "", 1, 30),
            ("Prathmesh Raval", "prathmesh-raval", "UI / UX Development", "Turning clear ideas into polished and usable interfaces.", "", "", "User interface, User experience", "", "", "", "", "", 1, 40),
        ]
        con.executemany("INSERT INTO team (name,slug,position,short_intro,biography,photo,skills,instagram,linkedin,github,portfolio,other_social,active,sort) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        team)
    if con.execute("SELECT COUNT(*) FROM pricing").fetchone()[0] == 0:
        pricing = [
            ("Starter Website", "starter-website", "A focused, professional website for a new or small business.",
             "New businesses and personal brands", "Custom Quote",
             "Mobile-responsive design\nEssential pages\nContact form\nBasic SEO setup",
             "Up to 5 pages", "Discuss after enquiry", "Design, development and launch support", "Hosting, domain and added features quoted separately", 0, 1, 10),
            ("Business Website", "business-website", "A complete website for businesses ready to present their services clearly.",
             "Growing businesses", "Custom Quote",
             "Custom responsive design\nCore business pages\nEnquiry integrations\nSEO foundation\nAnalytics setup",
             "Up to 10 pages", "Discuss after enquiry", "Content structure, design, development and launch", "Hosting, domain and additional integrations quoted separately", 1, 1, 20),
            ("Premium Website", "premium-website", "A tailored digital experience for brands needing a more advanced website.",
             "Established businesses and custom needs", "Custom Quote",
             "Bespoke design system\nAdvanced page structure\nCustom interactions\nCMS setup\nPerformance and SEO setup",
             "Custom page count", "Discuss after enquiry", "Strategy, design, development, CMS and launch", "Hosting, domain and advanced integrations quoted separately", 0, 1, 30),
        ]
        con.executemany("INSERT INTO pricing (name,slug,description,audience,price,features,pages,delivery,included,additional_charges,popular,active,sort) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        pricing)
    if con.execute("SELECT COUNT(*) FROM faqs").fetchone()[0] == 0:
        faqs = [
            ("How much does a website cost?", "Every project is priced by scope, pages and features. Starter, business and custom options are available; the exact cost is confirmed in a proposal."),
            ("How long does website development take?", "Timelines depend on the project scope and feedback speed. We confirm an expected delivery schedule before development begins."),
            ("Do you provide domain and hosting?", "Domain registration and hosting can be included as separate services. The required setup and any recurring charges are explained clearly before launch."),
            ("Can I update my website after launch?", "Yes. Depending on the package, we can set up an admin system or provide an update and maintenance arrangement."),
            ("Do you provide website maintenance?", "Website maintenance and support can be arranged after launch. This may include updates, backups, edits and technical monitoring."),
            ("Will my website work on mobile devices?", "Yes. All new NEXORA websites are designed and tested to work across phones, tablets and desktop screens."),
            ("Can I request changes during development?", "Yes. Feedback rounds are planned into the process so changes can be reviewed at the right stage."),
            ("How do I get started?", "Use the contact form or WhatsApp us with a short description of your business, required website type and desired timeline."),
        ]
        con.executemany("INSERT INTO faqs (question,answer,active,sort) VALUES (?,?,1,?)",
                        [(q, a, (i + 1) * 10) for i, (q, a) in enumerate(faqs)])
    _seed_campaigns(con)
    con.commit()
    con.close()


PREDEFINED_CAMPAIGNS = [
    {
        "slug": "diwali-sale",
        "name": "Diwali Sale",
        "edition": "diwali",
        "headline": "Light Up Your Digital Presence This Diwali",
        "subheadline": "Festive website packages with royal gold polish and fast turnaround.",
        "banner_text": "Diwali Edition — Celebrate with special festive studio offers.",
        "cta_text": "Explore Diwali Offers",
        "badge_text": "DIWALI EDITION",
        "theme": {
            "primary_color": "#f2c96d",
            "secondary_color": "#7020cb",
            "bg_accent": "#1e0d2e",
            "banner_bg": "#241136",
            "banner_text_color": "#fff8e7",
            "button_bg": "#f2c96d",
            "button_text": "#13091b",
            "badge_bg": "#f59e0b",
            "badge_text_color": "#13091b",
            "border_color": "#f2c96d",
            "glow_intensity": 60,
            "decoration_intensity": 55,
            "effects": {"particles": True, "diyas": True, "rangoli": True, "sparkles": True},
        },
    },
    {
        "slug": "christmas-sale",
        "name": "Christmas Sale",
        "edition": "christmas",
        "headline": "Unwrap Your Next Website This Christmas",
        "subheadline": "Holiday-ready websites, seasonal landing pages and bonus support.",
        "banner_text": "Christmas Edition — Seasonal gift offers for growing brands.",
        "cta_text": "Unwrap Holiday Offers",
        "badge_text": "CHRISTMAS EDITION",
        "theme": {
            "primary_color": "#e63946",
            "secondary_color": "#1b6b45",
            "bg_accent": "#0d1b16",
            "banner_bg": "#15261f",
            "banner_text_color": "#f8fafc",
            "button_bg": "#e63946",
            "button_text": "#ffffff",
            "badge_bg": "#1b6b45",
            "badge_text_color": "#ffffff",
            "border_color": "#cbd5e1",
            "glow_intensity": 50,
            "decoration_intensity": 50,
            "effects": {"snow": True, "snowflakes": True, "lights": True},
        },
    },
    {
        "slug": "new-year-sale",
        "name": "New Year Sale",
        "edition": "new-year",
        "headline": "Step Into the New Year With a Stronger Website",
        "subheadline": "Champagne-gold launch packages built for momentum.",
        "banner_text": "New Year Edition — Launch fresh with NEXORA.",
        "cta_text": "View New Year Deals",
        "badge_text": "NEW YEAR EDITION",
        "theme": {
            "primary_color": "#e8c56b",
            "secondary_color": "#1e3a8a",
            "bg_accent": "#09122b",
            "banner_bg": "#0c1736",
            "banner_text_color": "#f8fafc",
            "button_bg": "#e8c56b",
            "button_text": "#09122b",
            "badge_bg": "#cbd5e1",
            "badge_text_color": "#09122b",
            "border_color": "#e8c56b",
            "glow_intensity": 60,
            "decoration_intensity": 50,
            "effects": {"fireworks": True, "particles": True, "glow_type": True},
        },
    },
    {
        "slug": "black-friday-sale",
        "name": "Black Friday Sale",
        "edition": "black-friday",
        "headline": "Black Friday Studio Flash Deals",
        "subheadline": "High-contrast limited-time savings on custom website builds.",
        "banner_text": "BLACK FRIDAY — Limited-time flash offers live now.",
        "cta_text": "Grab Flash Deal",
        "badge_text": "BLACK FRIDAY",
        "theme": {
            "primary_color": "#facc15",
            "secondary_color": "#f97316",
            "bg_accent": "#141004",
            "banner_bg": "#181305",
            "banner_text_color": "#ffffff",
            "button_bg": "#facc15",
            "button_text": "#000000",
            "badge_bg": "#f97316",
            "badge_text_color": "#000000",
            "border_color": "#facc15",
            "glow_intensity": 65,
            "decoration_intensity": 55,
            "effects": {"flash_strip": True, "pulse_badges": True},
        },
    },
    {
        "slug": "mega-clearance-sale",
        "name": "Mega Clearance Sale",
        "edition": "mega-clearance",
        "headline": "Mega Clearance — Final Studio Slots",
        "subheadline": "Last-chance bundle savings before the season closes.",
        "banner_text": "MEGA CLEARANCE — Final slots & bundle offers available.",
        "cta_text": "Claim Clearance Offer",
        "badge_text": "MEGA CLEARANCE",
        "theme": {
            "primary_color": "#ef4444",
            "secondary_color": "#f97316",
            "bg_accent": "#210909",
            "banner_bg": "#290b0b",
            "banner_text_color": "#ffffff",
            "button_bg": "#ef4444",
            "button_text": "#ffffff",
            "badge_bg": "#facc15",
            "badge_text_color": "#09090b",
            "border_color": "#f97316",
            "glow_intensity": 65,
            "decoration_intensity": 55,
            "effects": {"clearance_strip": True, "urgent_badges": True},
        },
    },
]


def _seed_campaigns(con):
    """Idempotently seed the exact 5 predefined campaigns and their default theme settings."""
    for c in PREDEFINED_CAMPAIGNS:
        row = con.execute("SELECT id FROM campaigns WHERE slug=?", (c["slug"],)).fetchone()
        if row is None:
            cur = con.execute(
                "INSERT INTO campaigns (slug,name,edition,is_active,status,headline,subheadline,banner_text,cta_text,cta_url,badge_text)"
                " VALUES (?,?,?,0,'published',?,?,?,?,'/pricing',?)",
                (c["slug"], c["name"], c["edition"], c["headline"], c["subheadline"], c["banner_text"], c["cta_text"], c["badge_text"]),
            )
            cid = cur.lastrowid
        else:
            cid = row[0]
        t_row = con.execute("SELECT id FROM campaign_theme_settings WHERE campaign_id=?", (cid,)).fetchone()
        if t_row is None:
            t = c["theme"]
            con.execute(
                "INSERT INTO campaign_theme_settings (campaign_id,primary_color,secondary_color,bg_accent,banner_bg,banner_text_color,"
                "button_bg,button_text,badge_bg,badge_text_color,border_color,glow_intensity,decoration_intensity,effects_json)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (cid, t["primary_color"], t["secondary_color"], t["bg_accent"], t["banner_bg"], t["banner_text_color"],
                 t["button_bg"], t["button_text"], t["badge_bg"], t["badge_text_color"], t["border_color"],
                 t["glow_intensity"], t["decoration_intensity"], json.dumps(t["effects"])),
            )

import os
"""
=====================================================================
  NEXORA WEB — SITE CONFIGURATION
=====================================================================
  This is the ONE file where you put your private details.
  Everything below is used automatically across the whole website
  (navigation, footer, contact page, WhatsApp button, social icons,
  search-engine tags ...).

  Two ways to set your details:
    A) Edit the values in CONTACT below, save, restart the site.
    B) Run the site, open  http://127.0.0.1:5000/admin  →  Settings,
       and type them in there (no code needed, takes effect instantly).
       Anything you type in the admin panel overrides this file.

  Leave a value as "" (empty) to hide it from the website.
=====================================================================
"""

# ---------------------------------------------------------------
# 1) YOUR CONTACT DETAILS  (replace the example values!)
# ---------------------------------------------------------------
CONTACT = {
    "owner_name":   "Your Name",                    # shown on About / Contact
    "email":        "hello@example.com",            # public business e-mail
    "phone":        "+91 00000 00000",              # shown as plain text + tel: link
    "whatsapp":     "910000000000",                 # digits only, with country code (no + or spaces)
    "address":      "Your City, Your State, India", # or "" to hide
    "hours":        "Mon – Sat, 10:00 – 19:00 IST", # working hours
    "map_embed":    "",                             # Google Maps > Share > Embed a map > copy the src="..." URL
    "booking_link": "",                             # optional Calendly / Cal.com link for "Book a call"
    "founded_year": "2026",                         # shows as "Est. 2026" on the home page

    # Social media — full links. Empty = icon hidden.
    "instagram":    "https://instagram.com/yourhandle",
    "facebook":     "https://facebook.com/yourpage",
    "twitter":      "https://x.com/yourhandle",
    "linkedin":     "",
    "github":       "",
    "youtube":      "",
}

# ---------------------------------------------------------------
# 2) ADMIN LOGIN   →  http://127.0.0.1:5000/admin
# ---------------------------------------------------------------
# Change this BEFORE you ever put the site online.
# (You can also change it later inside the admin panel → Security.)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

# ---------------------------------------------------------------
# 3) GET CONTACT-FORM MESSAGES BY E-MAIL (optional)
# ---------------------------------------------------------------
# Messages are ALWAYS saved in the admin inbox. If you also want an e-mail
# copy, set enabled=True and fill the SMTP details (Gmail example below:
# create an "App password" in your Google account; never use your real password).
EMAIL_NOTIFY = {
    "enabled":  False,
    "host":     "smtp.gmail.com",
    "port":     587,
    "username": "your-gmail@gmail.com",
    "password": "your-16-char-app-password",
    "send_to":  "your-gmail@gmail.com",
}

# ---------------------------------------------------------------
# 4) TECHNICAL SETTINGS (usually leave as they are)
# ---------------------------------------------------------------
SITE_NAME = "NEXORA WEB"
TAGLINE = "Beyond Digital. Into What's Next."
HOST = "127.0.0.1"        # "0.0.0.0" lets phones on your Wi-Fi open the site too
PORT = 5000               # if "port in use", change to 5001, 8000 ...
DEBUG = False             # True = auto-reload + error details while you code
BUDGET_OPTIONS = [        # choices in the contact form (edit freely)
    "Under ₹25,000", "₹25,000 – ₹75,000", "₹75,000 – ₹2,00,000",
    "₹2,00,000+", "Not sure yet",
]
MAX_UPLOAD_MB = 8

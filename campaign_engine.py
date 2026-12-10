"""NEXORA Campaign Studio, Theme Engine, Offer Pricing, Page Builder & Revision History."""
import json
from flask import session
from database import PREDEFINED_CAMPAIGNS, execute, get_db, now, query

ALLOWED_BLOCK_TYPES = [
    ("hero", "Hero Section"),
    ("text", "Heading & Text"),
    ("image", "Image Section"),
    ("video", "Video Section"),
    ("offer_banner", "Offer Banner"),
    ("discount_card", "Discount Card"),
    ("pricing_table", "Pricing Table"),
    ("features", "Features List"),
    ("benefits", "Benefits Section"),
    ("testimonials", "Testimonials"),
    ("faq", "FAQ Section"),
    ("countdown", "Countdown Timer"),
    ("gallery", "Gallery"),
    ("cta", "CTA Section"),
    ("contact", "Contact Section"),
]
ALLOWED_BLOCK_SET = {b[0] for b in ALLOWED_BLOCK_TYPES}


def safe_json_loads(raw, default):
    if not raw:
        return default
    try:
        val = json.loads(raw)
        return val if isinstance(val, type(default)) else default
    except Exception:
        return default


def log_activity(campaign_id, action, details="", actor="admin"):
    execute(
        "INSERT INTO campaign_activity (campaign_id, action, details, actor, created_at) VALUES (?,?,?,?,?)",
        (campaign_id, action, details[:500], actor, now()),
    )


def log_revision(entity_type, entity_id, action, summary, before_obj, after_obj, actor="admin", source="admin", can_undo=1):
    return execute(
        "INSERT INTO content_revisions (entity_type, entity_id, action, summary, before_json, after_json, actor, source, can_undo, undone, created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,0,?)",
        (
            entity_type,
            str(entity_id or ""),
            action,
            summary[:240],
            json.dumps(before_obj or {}, default=str),
            json.dumps(after_obj or {}, default=str),
            actor,
            source,
            1 if can_undo else 0,
            now(),
        ),
    )


def _row_to_dict(row):
    return dict(row) if row is not None else None


def get_campaign_theme(campaign_id, use_draft=False):
    row = query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (campaign_id,), one=True)
    if not row:
        return {}
    theme = dict(row)
    if use_draft and theme.get("draft_json"):
        draft = safe_json_loads(theme["draft_json"], {})
        theme.update(draft)
    theme["effects"] = safe_json_loads(theme.get("effects_json"), {})
    return theme


def get_active_campaign(preview_slug=None):
    """Return (campaign, theme, offers) for active campaign or admin preview, else (None, None, [])."""
    camp = None
    use_draft = False
    if preview_slug and session.get("admin"):
        camp = query("SELECT * FROM campaigns WHERE slug=?", (preview_slug,), one=True)
        use_draft = True
    if camp is None:
        camp = query("SELECT * FROM campaigns WHERE is_active=1 ORDER BY id LIMIT 1", one=True)
    if camp is None:
        return None, None, []
    camp_d = dict(camp)
    theme = get_campaign_theme(camp_d["id"], use_draft=use_draft)
    offers_rows = query(
        "SELECT * FROM offers WHERE campaign_id=? AND active=1 ORDER BY priority ASC, id DESC",
        (camp_d["id"],),
    )
    offers = [enrich_offer(dict(o), camp_d) for o in offers_rows]
    return camp_d, theme, offers


def activate_campaign(campaign_id, actor="admin", source="admin"):
    prev = query("SELECT id, name FROM campaigns WHERE is_active=1", one=True)
    before = {"active_campaign_id": prev["id"] if prev else None}
    db = get_db()
    db.execute("UPDATE campaigns SET is_active=0")
    db.execute("UPDATE campaigns SET is_active=1, updated_at=? WHERE id=?", (now(), campaign_id))
    db.commit()
    target = query("SELECT id, name FROM campaigns WHERE id=?", (campaign_id,), one=True)
    log_activity(campaign_id, "activate", f"Activated {target['name'] if target else campaign_id}", actor)
    log_revision(
        "campaign_activation",
        campaign_id,
        "activate",
        f"Activated campaign: {target['name'] if target else campaign_id}",
        before,
        {"active_campaign_id": campaign_id},
        actor=actor,
        source=source,
    )


def deactivate_all_campaigns(actor="admin", source="admin"):
    prev = query("SELECT id, name FROM campaigns WHERE is_active=1", one=True)
    before = {"active_campaign_id": prev["id"] if prev else None}
    execute("UPDATE campaigns SET is_active=0, updated_at=?", (now(),))
    log_activity(prev["id"] if prev else None, "deactivate", "Restored Normal NEXORA Mode", actor)
    log_revision(
        "campaign_activation",
        prev["id"] if prev else 0,
        "deactivate",
        "Restored Normal NEXORA appearance",
        before,
        {"active_campaign_id": None},
        actor=actor,
        source=source,
    )


def reset_campaign_theme(campaign_id, actor="admin", source="admin"):
    camp = query("SELECT slug, name FROM campaigns WHERE id=?", (campaign_id,), one=True)
    if not camp:
        return False
    default_def = next((c for c in PREDEFINED_CAMPAIGNS if c["slug"] == camp["slug"]), None)
    if not default_def:
        return False
    before = _row_to_dict(query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (campaign_id,), one=True))
    t = default_def["theme"]
    execute(
        "UPDATE campaign_theme_settings SET primary_color=?, secondary_color=?, bg_accent=?, banner_bg=?, banner_text_color=?,"
        " button_bg=?, button_text=?, badge_bg=?, badge_text_color=?, border_color=?, glow_intensity=?, decoration_intensity=?,"
        " animation_speed='normal', animations_enabled=1, typo_accent='Fraunces NX', bg_effects=1, header_effects=1, hero_effects=1, card_effects=1, footer_effects=1, deco_preset='balanced', banner_position='top',"
        " effects_json=?, draft_json='', updated_at=? WHERE campaign_id=?",
        (
            t["primary_color"], t["secondary_color"], t["bg_accent"], t["banner_bg"], t["banner_text_color"],
            t["button_bg"], t["button_text"], t["badge_bg"], t["badge_text_color"], t["border_color"],
            t["glow_intensity"], t["decoration_intensity"], json.dumps(t["effects"]), now(), campaign_id,
        ),
    )
    after = _row_to_dict(query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (campaign_id,), one=True))
    log_activity(campaign_id, "theme_reset", f"Reset theme for {camp['name']}", actor)
    log_revision("campaign_theme", campaign_id, "reset", f"Reset {camp['name']} theme to defaults", before, after, actor=actor, source=source)
    return True


def compute_offer_pricing(original_price, discount_type, discount_value, discounted_price=None, is_custom_quote=0):
    """Validate and compute offer pricing cleanly without inventing prices."""
    if int(is_custom_quote or 0) == 1:
        return None, None, "Custom Quote"
    try:
        orig = float(original_price) if original_price not in (None, "") else None
    except (TypeError, ValueError):
        orig = None
    try:
        dval = float(discount_value or 0)
    except (TypeError, ValueError):
        dval = 0.0
    try:
        explicit_disc = float(discounted_price) if discounted_price not in (None, "") else None
    except (TypeError, ValueError):
        explicit_disc = None

    if orig is not None and orig < 0:
        orig = 0.0
    if dval < 0:
        dval = 0.0

    final = explicit_disc
    badge = ""
    if discount_type == "percentage" and dval > 0:
        dval = min(dval, 95.0)
        badge = f"{int(dval) if dval.is_integer() else dval}% OFF"
        if orig is not None and final is None:
            final = round(max(0.0, orig * (1.0 - dval / 100.0)), 2)
    elif discount_type == "fixed" and dval > 0:
        badge = f"SAVE ₹{int(dval):,}" if dval.is_integer() else f"SAVE ₹{dval:,.2f}"
        if orig is not None and final is None:
            final = round(max(0.0, orig - dval), 2)
    elif orig is not None and final is None:
        final = orig

    return orig, final, badge


def format_inr(val):
    if val is None:
        return ""
    v = float(val)
    return f"₹{int(v):,}" if v.is_integer() else f"₹{v:,.2f}"


def enrich_offer(offer, campaign=None):
    orig, final, badge = compute_offer_pricing(
        offer.get("original_price"),
        offer.get("discount_type"),
        offer.get("discount_value"),
        offer.get("discounted_price"),
        offer.get("is_custom_quote"),
    )
    offer["original_price_fmt"] = format_inr(orig)
    offer["final_price_fmt"] = format_inr(final)
    offer["discount_badge"] = badge
    offer["benefits_list"] = [b.strip() for b in (offer.get("benefits") or "").splitlines() if b.strip()]
    offer["bonus_list"] = [b.strip() for b in (offer.get("bonus_services") or "").splitlines() if b.strip()]
    if campaign:
        offer["campaign_name"] = campaign.get("name", "")
        offer["campaign_edition"] = campaign.get("edition", "")
    return offer


def undo_revision(revision_id, actor="admin"):
    """Revert a tracked revision inside a transaction."""
    rev = query("SELECT * FROM content_revisions WHERE id=?", (revision_id,), one=True)
    if not rev or rev["undone"] or not rev["can_undo"]:
        return False, "This change cannot be undone or was already reverted."
    before = safe_json_loads(rev["before_json"], {})
    etype = rev["entity_type"]
    eid = rev["entity_id"]

    if etype == "campaign_activation":
        prev_id = before.get("active_campaign_id")
        db = get_db()
        db.execute("UPDATE campaigns SET is_active=0")
        if prev_id:
            db.execute("UPDATE campaigns SET is_active=1, updated_at=? WHERE id=?", (now(), prev_id))
        db.commit()
    elif etype == "campaign_theme" and before:
        cols = [
            "primary_color", "secondary_color", "bg_accent", "banner_bg", "banner_text_color",
            "button_bg", "button_text", "badge_bg", "badge_text_color", "border_color",
            "glow_intensity", "decoration_intensity", "animation_speed", "animations_enabled",
            "typo_accent", "bg_effects", "header_effects", "hero_effects", "card_effects", "footer_effects", "deco_preset", "banner_position", "effects_json", "draft_json",
        ]
        sets = ", ".join(f"{c}=?" for c in cols)
        vals = [before.get(c) for c in cols] + [now(), eid]
        execute(f"UPDATE campaign_theme_settings SET {sets}, updated_at=? WHERE campaign_id=?", vals)
    elif etype == "campaign" and before:
        cols = ["headline", "subheadline", "banner_text", "cta_text", "cta_url", "countdown_end", "badge_text", "show_banner", "show_countdown", "show_decorations", "is_active"]
        sets = ", ".join(f"{c}=?" for c in cols)
        vals = [before.get(c) for c in cols] + [now(), eid]
        execute(f"UPDATE campaigns SET {sets}, updated_at=? WHERE id=?", vals)
    elif etype == "offer":
        if rev["action"] == "create":
            execute("DELETE FROM offers WHERE id=?", (eid,))
        elif rev["action"] == "delete" and before:
            cols = [k for k in before.keys() if k != "id"]
            placeholders = ", ".join("?" for _ in cols)
            execute(f"INSERT INTO offers ({', '.join(cols)}) VALUES ({placeholders})", [before[k] for k in cols])
        elif before:
            cols = [k for k in before.keys() if k not in ("id", "created_at")]
            sets = ", ".join(f"{k}=?" for k in cols)
            execute(f"UPDATE offers SET {sets} WHERE id=?", [before[k] for k in cols] + [eid])
    elif etype == "pricing" and before:
        cols = [k for k in before.keys() if k not in ("id", "created_at")]
        sets = ", ".join(f"{k}=?" for k in cols)
        execute(f"UPDATE pricing SET {sets} WHERE id=?", [before[k] for k in cols] + [eid])
    elif etype == "setting" and "key" in before:
        execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (before["key"], before.get("value", "")))
    elif etype == "offer_page_section" and rev["action"] == "create":
        execute("DELETE FROM offer_page_sections WHERE id=?", (eid,))
    elif etype == "faq" and rev["action"] == "create":
        execute("DELETE FROM faqs WHERE id=?", (eid,))
    else:
        return False, f"Undo is not supported for '{etype}' ({rev['action']})."

    execute("UPDATE content_revisions SET undone=1 WHERE id=?", (revision_id,))
    log_revision(etype, eid, "undo", f"Undid: {rev['summary']}", {}, before, actor=actor, source="admin", can_undo=0)
    return True, f"Reverted: {rev['summary']}"

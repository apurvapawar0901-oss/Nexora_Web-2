"""NEXORA AI — Authenticated Admin Website Manager (Allowlisted Actions + Preview/Approve/Undo)."""
import json
import os
import re
import urllib.error
import urllib.request
from urllib.parse import quote

from campaign_engine import (
    ALLOWED_BLOCK_SET,
    activate_campaign,
    compute_offer_pricing,
    deactivate_all_campaigns,
    log_activity,
    log_revision,
    safe_json_loads,
)
from database import execute, now, query, unique_slug

ALLOWED_SITE_KEYS = {"hero_title", "hero_description", "tagline", "about_text", "cta_title"}
ALLOWED_ACTIONS = {
    "activate_campaign",
    "deactivate_campaigns",
    "update_campaign_banner",
    "update_campaign_theme",
    "update_offer",
    "create_offer",
    "toggle_campaign_offers",
    "update_site_text",
    "create_pricing_package",
    "update_pricing_package",
    "create_faq",
    "add_page_builder_section",
}


def get_ai_provider_status():
    """Return configured provider/model without ever exposing API keys."""
    cfg = {}
    for row in query("SELECT key, value FROM settings WHERE key LIKE 'cb:%'"):
        cfg[row["key"][3:]] = row["value"]
    provider = (cfg.get("provider") or "gemini").lower()
    model = cfg.get("model") or "gemini-3.5-flash-lite"
    env_map = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "groq": "GROQ_API_KEY"}
    env_name = env_map.get(provider, "GEMINI_API_KEY")
    configured = bool(os.environ.get(env_name, "").strip())
    return {"provider": provider, "model": model, "env_name": env_name, "configured": configured}


def _snapshot_site_for_ai():
    """Build a concise, secret-free snapshot of campaigns, offers, pricing, and site text."""
    campaigns = [dict(r) for r in query("SELECT id, slug, name, edition, is_active, headline, banner_text, cta_text, badge_text FROM campaigns ORDER BY id")]
    themes = [dict(r) for r in query("SELECT campaign_id, primary_color, secondary_color, bg_accent, banner_bg, button_bg, glow_intensity, decoration_intensity FROM campaign_theme_settings ORDER BY campaign_id")]
    offers = [dict(r) for r in query("SELECT id, campaign_id, slug, title, discount_type, discount_value, original_price, discounted_price, active FROM offers ORDER BY id")]
    pricing = [dict(r) for r in query("SELECT id, name, price, pages, delivery, active FROM pricing ORDER BY sort, id")]
    pages = [dict(r) for r in query("SELECT id, slug, title, status FROM offer_pages ORDER BY id")]
    site_rows = {r["key"][2:]: r["value"] for r in query("SELECT key, value FROM settings WHERE key LIKE 's:%'") if r["key"][2:] in ALLOWED_SITE_KEYS}
    return {
        "campaigns": campaigns,
        "themes": themes,
        "offers": offers,
        "pricing": pricing,
        "offer_pages": pages,
        "site_text": site_rows,
    }


def _call_llm_json(provider, model, system_prompt, user_prompt):
    if provider == "gemini":
        key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not key:
            return None, "GEMINI_API_KEY is not configured in the server environment."
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model)}:generateContent?key={quote(key)}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"maxOutputTokens": 900, "temperature": 0.25, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        raw = "".join(p.get("text", "") for p in parts).strip()
        return raw, None

    env_name = "GROQ_API_KEY" if provider == "groq" else "OPENAI_API_KEY"
    endpoint = "https://api.groq.com/openai/v1/chat/completions" if provider == "groq" else "https://api.openai.com/v1/chat/completions"
    key = os.environ.get(env_name, "").strip()
    if not key:
        return None, f"{env_name} is not configured in the server environment."
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "max_tokens": 900,
        "temperature": 0.25,
    }
    req = urllib.request.Request(endpoint, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"}, method="POST")
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
    return raw, None


def _extract_json(raw):
    text = (raw or "").strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    return json.loads(text)


def _describe_action(act):
    """Attach human-readable current_value, proposed_value, affected_campaign, affected_pages."""
    a = act.get("action")
    params = act.get("params") or {}
    c_slug = params.get("campaign_slug", "")
    camp = query("SELECT * FROM campaigns WHERE slug=?", (c_slug,), one=True) if c_slug else None
    cname = camp["name"] if camp else ("All Campaigns" if a == "deactivate_campaigns" else "Global Website")

    cur_val = "—"
    prop_val = json.dumps(params, ensure_ascii=False)
    pages = "Public Website"

    if a == "activate_campaign" and camp:
        prev = query("SELECT name FROM campaigns WHERE is_active=1", one=True)
        cur_val = prev["name"] if prev else "Normal NEXORA Mode"
        prop_val = f"Activate {camp['name']}"
        pages = "All Public Pages (Banner + Seasonal Theme)"
    elif a == "deactivate_campaigns":
        prev = query("SELECT name FROM campaigns WHERE is_active=1", one=True)
        cur_val = prev["name"] if prev else "Normal NEXORA Mode"
        prop_val = "Restore Normal NEXORA Appearance"
        pages = "All Public Pages"
    elif a == "update_campaign_banner" and camp:
        cur_val = f"headline='{camp['headline']}', banner='{camp['banner_text']}'"
        prop_val = ", ".join(f"{k}='{v}'" for k, v in params.items() if k != "campaign_slug")
        pages = "Announcement Banner & Home Offer Section"
    elif a == "update_campaign_theme" and camp:
        th = query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (camp["id"],), one=True)
        cur_val = ", ".join(f"{k}={th[k]}" for k in params if k != "campaign_slug" and th and k in th.keys())
        prop_val = ", ".join(f"{k}={v}" for k, v in params.items() if k != "campaign_slug")
        pages = "All Public Pages (Theme CSS Variables)"
    elif a == "update_offer":
        o = None
        if params.get("offer_id"):
            o = query("SELECT * FROM offers WHERE id=?", (params["offer_id"],), one=True)
        elif params.get("offer_slug"):
            o = query("SELECT * FROM offers WHERE slug=?", (params["offer_slug"],), one=True)
        elif camp:
            o = query("SELECT * FROM offers WHERE campaign_id=? ORDER BY priority, id LIMIT 1", (camp["id"],), one=True)
        if o:
            cur_val = f"{o['title']} ({o['discount_type']}: {o['discount_value']}, active={o['active']})"
            cname = query("SELECT name FROM campaigns WHERE id=?", (o["campaign_id"],), one=True)["name"]
        prop_val = ", ".join(f"{k}={v}" for k, v in params.items() if k not in ("campaign_slug", "offer_id", "offer_slug"))
        pages = "Home, Pricing, Offer Strips & /offers/..."
    elif a == "create_offer":
        cur_val = "New offer"
        prop_val = f"{params.get('title', 'Untitled')} ({params.get('discount_type', 'percentage')}: {params.get('discount_value', 0)})"
        pages = "Home, Pricing & Offer Page"
    elif a == "toggle_campaign_offers" and camp:
        cnt = query("SELECT COUNT(*) c FROM offers WHERE campaign_id=? AND active=1", (camp["id"],), one=True)["c"]
        cur_val = f"{cnt} active offer(s)"
        prop_val = f"Set all {camp['name']} offers active={params.get('active', 0)}"
        pages = "Home, Pricing & Offer Pages"
    elif a == "update_site_text":
        k = params.get("key", "")
        row = query("SELECT value FROM settings WHERE key=?", ("s:" + k,), one=True)
        cur_val = row["value"] if row else "(default)"
        prop_val = params.get("value", "")
        pages = "Home / Global"
    elif a == "create_pricing_package":
        cur_val = "New pricing package"
        prop_val = f"{params.get('name')} — {params.get('price', 'Custom Quote')}"
        pages = "Pricing Page"
    elif a == "update_pricing_package":
        p = query("SELECT * FROM pricing WHERE id=? OR LOWER(name)=LOWER(?)", (params.get("id", 0), params.get("name", "")), one=True)
        cur_val = f"{p['name']} ({p['price']})" if p else "(not found)"
        prop_val = ", ".join(f"{k}={v}" for k, v in params.items())
        pages = "Pricing Page"
    elif a == "create_faq":
        cur_val = "New FAQ"
        prop_val = f"Q: {params.get('question', '')}"
        pages = "FAQ & Pricing"
    elif a == "add_page_builder_section":
        cur_val = f"Page: {params.get('page_slug', 'home-promo')}"
        prop_val = f"Add {params.get('block_type', 'offer_banner')}: {params.get('heading', '')}"
        pages = f"/p/{params.get('page_slug', 'home-promo')}"

    return {
        "action": a,
        "params": params,
        "summary": act.get("summary") or prop_val,
        "current_value": cur_val,
        "proposed_value": prop_val,
        "affected_campaign": cname,
        "affected_pages": pages,
        "requires_confirm": a in {"toggle_campaign_offers", "deactivate_campaigns"},
    }


def propose_ai_actions(user_prompt, mode="chat", actor="admin"):
    """Ask the configured AI model to propose structured allowlisted actions for admin preview."""
    status = get_ai_provider_status()
    if not status["configured"]:
        return None, f"AI provider '{status['provider']}' is not configured ({status['env_name']} missing)."

    snap = _snapshot_site_for_ai()
    system_prompt = (
        "You are NEXORA AI — YOUR WEBSITE MANAGER inside the authenticated Nexora Admin Panel. "
        "You understand English, Hindi, and Hinglish. Reply in the same language/style as the admin. "
        "Your job is to inspect the website snapshot and return ONLY valid JSON with keys:\n"
        '{"reply": "short helpful message", "actions": [{"action": "...", "summary": "...", "params": {...}}]}\n\n'
        "ALLOWLISTED ACTIONS & PARAMS:\n"
        "1. activate_campaign: {campaign_slug}\n"
        "2. deactivate_campaigns: {}\n"
        "3. update_campaign_banner: {campaign_slug, headline?, subheadline?, banner_text?, cta_text?, badge_text?, countdown_end?, show_banner?, show_countdown?, show_decorations?}\n"
        "4. update_campaign_theme: {campaign_slug, primary_color?, secondary_color?, bg_accent?, banner_bg?, banner_text_color?, button_bg?, button_text?, badge_bg?, badge_text_color?, border_color?, glow_intensity?, decoration_intensity?, animation_speed?, animations_enabled?, bg_effects?, banner_position?}\n"
        "5. update_offer: {campaign_slug?, offer_id?, offer_slug?, title?, description?, discount_type?, discount_value?, original_price?, discounted_price?, cta_text?, active?, benefits?, bonus_services?, terms?}\n"
        "6. create_offer: {campaign_slug, title, description?, offer_type?, discount_type?, discount_value?, original_price?, benefits?, bonus_services?, cta_text?}\n"
        "7. toggle_campaign_offers: {campaign_slug, active (0 or 1)}\n"
        "8. update_site_text: {key (one of hero_title, hero_description, tagline, about_text, cta_title), value}\n"
        "9. create_pricing_package: {name, price, audience?, description?, pages?, delivery?, features?}\n"
        "10. update_pricing_package: {id? or name, price?, description?, features?}\n"
        "11. create_faq: {question, answer}\n"
        "12. add_page_builder_section: {page_slug, block_type (hero|text|offer_banner|discount_card|features|benefits|cta|countdown), heading, body?, cta_text?, cta_url?, bg_style?}\n\n"
        "RULES: Never invent passwords or secrets. Use valid hex colors (#rrggbb). If the user is only asking a question, return actions: [].\n"
        f"ACTIVE MODE: {mode}\n"
        f"CURRENT WEBSITE SNAPSHOT:\n{json.dumps(snap, ensure_ascii=False)}"
    )

    try:
        raw, err = _call_llm_json(status["provider"], status["model"], system_prompt, user_prompt)
        if err:
            return None, err
        parsed = _extract_json(raw)
    except urllib.error.HTTPError as exc:
        return None, f"AI provider error (HTTP {exc.code}). Please try again."
    except Exception:
        return None, "Could not parse AI response right now. Please try rephrasing."

    reply = str(parsed.get("reply") or "Prepared proposed changes for your review.")
    raw_actions = parsed.get("actions") if isinstance(parsed.get("actions"), list) else []
    validated = []
    for act in raw_actions[:8]:
        if isinstance(act, dict) and act.get("action") in ALLOWED_ACTIONS:
            validated.append(_describe_action(act))

    hid = execute(
        "INSERT INTO ai_action_history (mode, user_prompt, ai_reply, proposed_actions_json, status, actor, created_at)"
        " VALUES (?,?,?,?,?,?,?)",
        (mode, user_prompt[:1000], reply, json.dumps(validated, ensure_ascii=False), "pending", actor, now()),
    )
    return {"id": hid, "reply": reply, "actions": validated, "status": "pending"}, None


def approve_ai_proposal(history_id, actor="admin"):
    """Execute validated pending AI actions inside DB transactions with revision logging."""
    row = query("SELECT * FROM ai_action_history WHERE id=?", (history_id,), one=True)
    if not row or row["status"] != "pending":
        return False, "Proposal not found or already processed."
    actions = safe_json_loads(row["proposed_actions_json"], [])
    if not actions:
        execute("UPDATE ai_action_history SET status='approved', resolved_at=? WHERE id=?", (now(), history_id))
        return True, "No database changes were required."

    applied_summaries = []
    for act in actions:
        a = act.get("action")
        p = act.get("params") or {}
        if a == "activate_campaign":
            camp = query("SELECT id FROM campaigns WHERE slug=?", (p.get("campaign_slug", ""),), one=True)
            if camp:
                activate_campaign(camp["id"], actor=actor, source="ai")
                applied_summaries.append(act["summary"])
        elif a == "deactivate_campaigns":
            deactivate_all_campaigns(actor=actor, source="ai")
            applied_summaries.append(act["summary"])
        elif a == "update_campaign_banner":
            camp = query("SELECT * FROM campaigns WHERE slug=?", (p.get("campaign_slug", ""),), one=True)
            if camp:
                before = dict(camp)
                allowed = ("headline", "subheadline", "banner_text", "cta_text", "cta_url", "badge_text", "countdown_end", "show_banner", "show_countdown", "show_decorations")
                updates = {k: p[k] for k in allowed if k in p}
                if updates:
                    sets = ", ".join(f"{k}=?" for k in updates)
                    execute(f"UPDATE campaigns SET {sets}, updated_at=? WHERE id=?", list(updates.values()) + [now(), camp["id"]])
                    after = dict(query("SELECT * FROM campaigns WHERE id=?", (camp["id"],), one=True))
                    log_revision("campaign", camp["id"], "update", f"AI: {act['summary']}", before, after, actor=actor, source="ai")
                    applied_summaries.append(act["summary"])
        elif a == "update_campaign_theme":
            camp = query("SELECT id, name FROM campaigns WHERE slug=?", (p.get("campaign_slug", ""),), one=True)
            if camp:
                th = query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (camp["id"],), one=True)
                before = dict(th) if th else {}
                allowed = (
                    "primary_color", "secondary_color", "bg_accent", "banner_bg", "banner_text_color",
                    "button_bg", "button_text", "badge_bg", "badge_text_color", "border_color",
                    "glow_intensity", "decoration_intensity", "animation_speed", "animations_enabled",
                    "bg_effects", "banner_position",
                )
                updates = {k: p[k] for k in allowed if k in p}
                if updates:
                    sets = ", ".join(f"{k}=?" for k in updates)
                    execute(f"UPDATE campaign_theme_settings SET {sets}, draft_json='', updated_at=? WHERE campaign_id=?", list(updates.values()) + [now(), camp["id"]])
                    after = dict(query("SELECT * FROM campaign_theme_settings WHERE campaign_id=?", (camp["id"],), one=True))
                    log_revision("campaign_theme", camp["id"], "update", f"AI: {act['summary']}", before, after, actor=actor, source="ai")
                    applied_summaries.append(act["summary"])
        elif a == "update_offer":
            o = None
            if p.get("offer_id"):
                o = query("SELECT * FROM offers WHERE id=?", (p["offer_id"],), one=True)
            elif p.get("offer_slug"):
                o = query("SELECT * FROM offers WHERE slug=?", (p["offer_slug"],), one=True)
            elif p.get("campaign_slug"):
                camp = query("SELECT id FROM campaigns WHERE slug=?", (p["campaign_slug"],), one=True)
                if camp:
                    o = query("SELECT * FROM offers WHERE campaign_id=? ORDER BY priority, id LIMIT 1", (camp["id"],), one=True)
            if o:
                before = dict(o)
                allowed = ("title", "description", "discount_type", "discount_value", "original_price", "discounted_price", "cta_text", "active", "benefits", "bonus_services", "terms")
                updates = {k: p[k] for k in allowed if k in p}
                if any(k in updates for k in ("discount_type", "discount_value", "original_price")) and "discounted_price" not in updates:
                    _, final_p, _ = compute_offer_pricing(
                        updates.get("original_price", o["original_price"]),
                        updates.get("discount_type", o["discount_type"]),
                        updates.get("discount_value", o["discount_value"]),
                        None,
                        o["is_custom_quote"],
                    )
                    updates["discounted_price"] = final_p
                if updates:
                    sets = ", ".join(f"{k}=?" for k in updates)
                    execute(f"UPDATE offers SET {sets}, updated_at=? WHERE id=?", list(updates.values()) + [now(), o["id"]])
                    after = dict(query("SELECT * FROM offers WHERE id=?", (o["id"],), one=True))
                    log_revision("offer", o["id"], "update", f"AI: {act['summary']}", before, after, actor=actor, source="ai")
                    applied_summaries.append(act["summary"])
        elif a == "create_offer":
            camp = query("SELECT id FROM campaigns WHERE slug=?", (p.get("campaign_slug", ""),), one=True)
            if camp and p.get("title"):
                slug = unique_slug("offers", p["title"])
                orig, final_p, _ = compute_offer_pricing(p.get("original_price"), p.get("discount_type", "percentage"), p.get("discount_value", 0))
                oid = execute(
                    "INSERT INTO offers (campaign_id,title,slug,offer_type,description,discount_type,discount_value,original_price,discounted_price,benefits,bonus_services,cta_text,active,created_at,updated_at)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1,?,?)",
                    (camp["id"], p["title"], slug, p.get("offer_type", "discount"), p.get("description", ""),
                     p.get("discount_type", "percentage"), float(p.get("discount_value") or 0), orig, final_p,
                     p.get("benefits", ""), p.get("bonus_services", ""), p.get("cta_text", "Claim This Offer"), now(), now()),
                )
                after = dict(query("SELECT * FROM offers WHERE id=?", (oid,), one=True))
                log_revision("offer", oid, "create", f"AI: Created offer {p['title']}", {}, after, actor=actor, source="ai")
                applied_summaries.append(act["summary"])
        elif a == "toggle_campaign_offers":
            camp = query("SELECT id, name FROM campaigns WHERE slug=?", (p.get("campaign_slug", ""),), one=True)
            if camp:
                val = 1 if int(p.get("active", 0)) else 0
                for o in query("SELECT * FROM offers WHERE campaign_id=?", (camp["id"],)):
                    before = dict(o)
                    execute("UPDATE offers SET active=?, updated_at=? WHERE id=?", (val, now(), o["id"]))
                    after = dict(query("SELECT * FROM offers WHERE id=?", (o["id"],), one=True))
                    log_revision("offer", o["id"], "update", f"AI: Set {o['title']} active={val}", before, after, actor=actor, source="ai")
                applied_summaries.append(act["summary"])
        elif a == "update_site_text":
            k = p.get("key", "")
            if k in ALLOWED_SITE_KEYS:
                prev = query("SELECT value FROM settings WHERE key=?", ("s:" + k,), one=True)
                before = {"key": "s:" + k, "value": prev["value"] if prev else ""}
                execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("s:" + k, str(p.get("value", ""))))
                log_revision("setting", "s:" + k, "update", f"AI: Updated {k}", before, {"key": "s:" + k, "value": p.get("value", "")}, actor=actor, source="ai")
                applied_summaries.append(act["summary"])
        elif a == "create_pricing_package" and p.get("name"):
            slug = unique_slug("pricing", p["name"])
            pid = execute(
                "INSERT INTO pricing (name,slug,description,audience,price,features,pages,delivery,active,sort)"
                " VALUES (?,?,?,?,?,?,?,?,1,100)",
                (p["name"], slug, p.get("description", ""), p.get("audience", ""), p.get("price", "Custom Quote"),
                 p.get("features", ""), p.get("pages", ""), p.get("delivery", "")),
            )
            log_revision("pricing", pid, "create", f"AI: Created pricing package {p['name']}", {}, p, actor=actor, source="ai")
            applied_summaries.append(act["summary"])
        elif a == "update_pricing_package":
            pkg = query("SELECT * FROM pricing WHERE id=? OR LOWER(name)=LOWER(?)", (p.get("id", 0), p.get("name", "")), one=True)
            if pkg:
                before = dict(pkg)
                updates = {k: p[k] for k in ("price", "description", "features", "pages", "delivery") if k in p}
                if updates:
                    sets = ", ".join(f"{k}=?" for k in updates)
                    execute(f"UPDATE pricing SET {sets} WHERE id=?", list(updates.values()) + [pkg["id"]])
                    after = dict(query("SELECT * FROM pricing WHERE id=?", (pkg["id"],), one=True))
                    log_revision("pricing", pkg["id"], "update", f"AI: Updated pricing {pkg['name']}", before, after, actor=actor, source="ai")
                    applied_summaries.append(act["summary"])
        elif a == "create_faq" and p.get("question") and p.get("answer"):
            fid = execute("INSERT INTO faqs (question, answer, active, sort) VALUES (?,?,1,100)", (p["question"], p["answer"]))
            log_revision("faq", fid, "create", f"AI: Added FAQ {p['question'][:50]}", {}, p, actor=actor, source="ai")
            applied_summaries.append(act["summary"])
        elif a == "add_page_builder_section":
            pslug = p.get("page_slug") or "home-promo"
            page = query("SELECT * FROM offer_pages WHERE slug=?", (pslug,), one=True)
            if not page:
                pid = execute("INSERT INTO offer_pages (title, slug, status, updated_at) VALUES (?, ?, 'published', ?)", (pslug.replace("-", " ").title(), pslug, now()))
            else:
                pid = page["id"]
            btype = p.get("block_type") if p.get("block_type") in ALLOWED_BLOCK_SET else "offer_banner"
            data_obj = {k: p[k] for k in ("heading", "body", "cta_text", "cta_url", "badge") if k in p}
            sid = execute(
                "INSERT INTO offer_page_sections (page_id, block_type, sort_order, bg_style, spacing, data_json, is_visible, updated_at)"
                " VALUES (?, ?, 90, ?, 'normal', ?, 1, ?)",
                (pid, btype, p.get("bg_style", "accent"), json.dumps(data_obj, ensure_ascii=False), now()),
            )
            log_revision("offer_page_section", sid, "create", f"AI: Added {btype} section to {pslug}", {}, data_obj, actor=actor, source="ai")
            applied_summaries.append(act["summary"])

    execute(
        "UPDATE ai_action_history SET status='approved', after_snapshot_json=?, resolved_at=? WHERE id=?",
        (json.dumps({"applied": applied_summaries}, ensure_ascii=False), now(), history_id),
    )
    log_activity(None, "ai_execute", "; ".join(applied_summaries), actor)
    return True, f"Applied {len(applied_summaries)} change(s) successfully."


def reject_ai_proposal(history_id):
    execute("UPDATE ai_action_history SET status='rejected', resolved_at=? WHERE id=? AND status='pending'", (now(), history_id))

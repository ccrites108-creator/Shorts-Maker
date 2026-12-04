"""
Shorts Maker - TikTok Shop mode.

Plain data and small helpers for product videos: sales-style video formats, the product details a script
may use, the script prompt, and the caption with hashtags. Nothing in here talks to the network, so it is
easy to test and to extend.

To add your own product format, add an entry to SHOP_FORMATS below.

License: MIT (see LICENSE)
"""

import json
import os
import re
import time
import uuid

# --------------------------------------------------------------------------- product video formats

SHOP_FORMATS = {
    "reasons": {
        "name": "3 reasons to get it",
        "tagline": "Quick list, best reason last",
        "beats": ["Hook", "Reason 1", "Reason 2", "Reason 3", "Call to action"],
        "guide": "Promise three reasons in the first line. Give each reason its own scene, taken from the "
                 "product's features, with the strongest one last.",
    },
    "problem": {
        "name": "Problem, then the fix",
        "tagline": "Name the pain, show the answer",
        "beats": ["Hook", "The problem", "The fix", "How it works", "Call to action"],
        "guide": "Open on an everyday annoyance the viewer knows well. Make them feel it for a moment, then "
                 "show how this product solves it and how simple it is to use.",
    },
    "viral": {
        "name": "Viral find",
        "tagline": "The thing people keep talking about",
        "beats": ["Hook", "What it is", "Why people like it", "Best detail", "Call to action"],
        "guide": "Open with curiosity about this product. Say plainly what it is, then why it is so handy, "
                 "and save the coolest detail for last.",
    },
    "compare": {
        "name": "Old way vs new way",
        "tagline": "Before and after",
        "beats": ["Hook", "The old way", "The new way", "The difference", "Call to action"],
        "guide": "Contrast how people usually do this task with how it goes with this product. Keep the "
                 "comparison fair and concrete.",
    },
    "demo": {
        "name": "Quick demo",
        "tagline": "Show how it works, step by step",
        "beats": ["Hook", "Step 1", "Step 2", "The result", "Call to action"],
        "guide": "Walk through using the product in a few simple steps, as if showing a friend, and end on "
                 "the result.",
    },
    "gift": {
        "name": "Gift idea",
        "tagline": "Who it's perfect for",
        "beats": ["Hook", "Who it's for", "Why they'll love it", "The best part", "Call to action"],
        "guide": "Pitch it as a gift. Name the kind of person who would love it, why, and the detail that "
                 "makes it an easy pick.",
    },
}

DEFAULT_FORMAT = "reasons"

# How the last scene sends people to the product: key -> (name on the page, what the script is told)
CTAS = {
    "cart": ("Tap the cart", "The last scene tells viewers to tap the shopping cart or product link on this video "
                             "to check it out."),
    "bio": ("Link in bio", "The last scene tells viewers the link is in the bio."),
    "follow": ("Follow for more finds", "The last scene invites viewers to follow for more useful finds like this. "
                                        "Do not mention a link or a cart."),
}

DEFAULT_CTA = "cart"

BASE_TAGS = ["#tiktokshop", "#founditontiktok", "#musthaves"]

STOP = set("the a an and or of for with to in on my your our this that is are it its by from new pro set pack "
           "best mini max plus inch".split())

MAX_PHOTOS = 6

# --------------------------------------------------------------------------- cleaning up what the page sends


def _line(value, n):
    return " ".join(str(value or "").split())[:n]


def normalize_product(raw):
    """Turn whatever the page sent into a safe product dict, or None if there's no product name."""
    if not isinstance(raw, dict):
        return None
    name = _line(raw.get("name"), 120)
    if not name:
        return None
    feats = raw.get("features") or []
    if isinstance(feats, str):
        feats = re.split(r"[\n;]+", feats)
    features = [f for f in (_line(re.sub(r"^\s*[-*•\d.)]+\s*", "", str(x)), 160) for x in feats) if f][:8]
    photos = [p for p in (raw.get("photos") or []) if isinstance(p, str) and re.fullmatch(r"\d{1,2}\.jpg", p)]
    pid = str(raw.get("id") or "")
    return {
        "id": pid if re.fullmatch(r"[0-9a-f]{8}", pid) else uuid.uuid4().hex[:8],
        "name": name,
        "price": _line(raw.get("price"), 40),
        "features": features,
        "audience": _line(raw.get("audience"), 160),
        "link": _line(raw.get("link"), 300),
        "photos": photos[:MAX_PHOTOS],
    }


def normalize(raw):
    """The shop part of a story: {"format", "cta", "product"}, or None when this isn't a product video."""
    if not isinstance(raw, dict):
        return None
    product = normalize_product(raw.get("product"))
    if not product:
        return None
    fmt = raw.get("format") if raw.get("format") in SHOP_FORMATS else DEFAULT_FORMAT
    cta = raw.get("cta") if raw.get("cta") in CTAS else DEFAULT_CTA
    return {"format": fmt, "cta": cta, "product": product}


def formats_for_batch(first, count):
    """Pick `count` different formats for a batch, starting with the chosen one."""
    keys = list(SHOP_FORMATS)
    first = first if first in SHOP_FORMATS else DEFAULT_FORMAT
    order = [first] + [k for k in keys if k != first]
    count = max(1, min(len(keys), int(count)))
    return order[:count]

# --------------------------------------------------------------------------- the script prompt


PROMPT = """You write scripts for TikTok Shop product videos (vertical, about {seconds} seconds long).

Product: {name}
{facts}
Video format: {fmt_name}. {guide}
Build the script around these beats, in this order: {beats}. A beat may take two scenes but never skip one,
and each scene's "beat" field names the beat it belongs to.
Narrator voice: {tone}. Write every line so it sounds like that when read aloud.
{style}
Return ONLY valid JSON with this exact shape:
{{
  "title": "a short, catchy on-screen title under 60 characters, no hashtags",
  "description": "one short caption sentence under 120 characters, no hashtags",
  "hashtags": ["3 to 5 hashtags about this product or its niche, each starting with #"],
  "visual_style": "a short phrase giving every picture the same look, e.g. 'bright clean product photography'",
  "scenes": [
    {{"beat": "the beat this scene belongs to (a short label)",
      "narration": "what the voice says (1-2 short sentences)",
      "visual_query": "2-4 English words a camera could film, showing the product or the situation it is used in",
      "image_prompt": "one detailed sentence describing the picture: the product or situation, setting, lighting, mood"}}
  ]
}}

Rules:
- {scenes_lo} to {scenes_hi} scenes. Scene 1 must be a scroll-stopping hook in the first 3 seconds.
- {cta}
- Total narration must be {words_lo} to {words_hi} words (about {seconds} seconds when spoken).
- Be honest. Only use the product facts listed above. Never invent numbers, test results, discounts,
  reviews, awards, sales figures, celebrity use or health and medical claims.
- Never pretend the narrator personally bought, owns or tested the product. Talk about the product itself.
- {price_rule}
- visual_query must be concrete and filmable, like "kitchen counter cooking" or "woman packing suitcase".
  Each scene should have a different visual_query.
- image_prompt must never include words, letters or logos."""

TONE = "upbeat, friendly creator who sounds natural and genuinely helpful, never pushy or salesy"


def product_facts(product):
    lines = []
    if product.get("features"):
        lines.append("Features you may mention:\n" + "\n".join(f"- {f}" for f in product["features"]))
    else:
        lines.append("No features were given: describe only what the product name makes obvious.")
    if product.get("audience"):
        lines.append(f"Who it's for: {product['audience']}")
    if product.get("price"):
        lines.append(f"Price: {product['price']}")
    return "\n".join(lines) + "\n"


def build_prompt(shop, plan, style=""):
    """The full script prompt for a product video. plan comes from shorts_maker.length_plan()."""
    fmt = SHOP_FORMATS[shop["format"]]
    product = shop["product"]
    return PROMPT.format(
        name=product["name"], facts=product_facts(product), fmt_name=fmt["name"], guide=fmt["guide"],
        beats=" > ".join(fmt["beats"]), tone=TONE, style=f"Extra direction: {style}\n" if style else "",
        cta=CTAS[shop["cta"]][1],
        price_rule=(f"You may say the price ({product['price']}) once." if product.get("price")
                    else "Do not mention any price."),
        **plan)

# --------------------------------------------------------------------------- caption and hashtags


def _tag(word):
    word = re.sub(r"[^0-9a-zA-Z]", "", word)
    return "#" + word.lower() if len(word) > 2 else ""


def hashtags(product, model_tags=None):
    """3 base TikTok Shop tags, the model's tags, and one or two from the product name. No duplicates."""
    tags = []
    for t in list(model_tags or [])[:5]:
        t = _tag(str(t).lstrip("#"))
        if t:
            tags.append(t)
    words = [w for w in re.findall(r"[A-Za-z]+", product["name"]) if w.lower() not in STOP]
    tags += [_tag(w) for w in words[:2]]
    tags += BASE_TAGS
    seen, out = set(), []
    for t in tags:
        if t and t not in seen:
            seen.add(t)
            out.append(t)
    return out[:8]


def finish_script(script, shop, model_tags=None):
    """After the model has written: plain title (no #shorts) and a ready-to-paste caption."""
    product = shop["product"]
    title = script["title"].replace("#shorts", "").strip() or product["name"]
    caption = script["description"].replace("#shorts", "").strip()
    caption = re.sub(r"\s*#\w+", "", caption).strip() or f"{product['name']} is worth a look."
    script["title"] = title[:90]
    script["description"] = (caption[:150] + "\n\n" + " ".join(hashtags(product, model_tags))).strip()
    return script


POSTING_NOTES = ("Before posting on TikTok:\n"
                 "- Turn on 'AI-generated content' in the post settings (TikTok requires it for AI-made videos).\n"
                 "- If you earn a commission or were paid, turn on 'Content disclosure' > 'Branded content' / "
                 "add the product link through TikTok Shop so it's labeled.\n"
                 "- Read the script: make sure every claim matches the product listing.")

# --------------------------------------------------------------------------- saved products


def products_dir(settings_dir):
    return os.path.join(settings_dir, "products")


def photo_dir(settings_dir, product_id):
    return os.path.join(products_dir(settings_dir), product_id)


def photo_paths(settings_dir, product):
    folder = photo_dir(settings_dir, product["id"])
    return [os.path.join(folder, p) for p in product.get("photos", []) if os.path.isfile(os.path.join(folder, p))]


def load_products(settings_dir):
    try:
        with open(os.path.join(products_dir(settings_dir), "products.json"), encoding="utf-8") as f:
            items = json.load(f).get("products", [])
        return [p for p in (normalize_product(x) for x in items if isinstance(x, dict)) if p]
    except (OSError, ValueError, AttributeError):
        return []


def save_product(settings_dir, product):
    """Insert or update a product (newest first). Keeps at most 50."""
    items = [p for p in load_products(settings_dir) if p["id"] != product["id"]]
    items.insert(0, dict(product, saved=time.time()))
    os.makedirs(products_dir(settings_dir), exist_ok=True)
    path = os.path.join(products_dir(settings_dir), "products.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"products": items[:50]}, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    return product


def delete_product(settings_dir, product_id):
    import shutil
    items = [p for p in load_products(settings_dir) if p["id"] != product_id]
    os.makedirs(products_dir(settings_dir), exist_ok=True)
    path = os.path.join(products_dir(settings_dir), "products.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"products": items}, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    if re.fullmatch(r"[0-9a-f]{8}", product_id or ""):
        shutil.rmtree(photo_dir(settings_dir, product_id), ignore_errors=True)

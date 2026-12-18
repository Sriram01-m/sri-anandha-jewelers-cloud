"""Catalog, Virtual Exhibition pavilions, and seed jewelry data."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from app.repositories.base import DataStore
from app.security import sanitize_text

PAVILIONS = [
    {
        "id": "garbhagriha",
        "title": "Garbhagriha Temple Heritage",
        "subtitle": "Sacred Nakshi & Kempu masterpieces sculpted in 22K antique gold",
        "era": "Chola & Pandya Temple Lineage",
        "accent": "maroon",
    },
    {
        "id": "kaveri-bridal",
        "title": "Kaveri Delta Bridal Trousseau",
        "subtitle": "Auspicious Muhurtham Kasu Malas, Oddiyanams & Vanki armlets",
        "era": "Thanjavur & Kumbakonam Craft Guilds",
        "accent": "gold",
    },
    {
        "id": "royal-court",
        "title": "Chettinad & Mysuru Royal Court",
        "subtitle": "Regal Jadau, Manga Mala, and uncut Kemp collar ensembles",
        "era": "19th Century Karaikudi & Mysuru Palaces",
        "accent": "emerald",
    },
    {
        "id": "sacred-adorns",
        "title": "Sacred Ear & Head Ornaments",
        "subtitle": "Suryaprabha & Chandraprabha Netti Chuttis, Jhumkas & Mattals",
        "era": "Bharatanatyam & Classical Bridal Canon",
        "accent": "ivory",
    },
]

CATEGORIES = [
    "Haram & Long Necklaces",
    "Chokers & Necklaces",
    "Earrings & Jhumkas",
    "Waistbelts (Oddiyanam)",
    "Headpieces (Netti Chutti)",
    "Bangles & Vanki",
]

SEED_JEWELRY: list[dict[str, Any]] = [
    {
        "item_id": "SAJ-HAR-001",
        "slug": "brihadeeswara-lakshmi-temple-haram",
        "name": "Brihadeeswara Lakshmi Kemp Haram",
        "category": "Haram & Long Necklaces",
        "craft_style": "Nakshi & Kemp Temple Work",
        "pavilion": "garbhagriha",
        "bridal_slot": "haram",
        "price_inr": 285000,
        "making_charge_inr": 24500,
        "weight_grams": 74.5,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Nagercoil & Thanjavur, Tamil Nadu",
        "gemstones": "Uncut Burmese Kemp Rubies, South Sea Pearls",
        "short_desc": "Heirloom Gajalakshmi temple haram handcrafted with deep-embossed Nakshi gold and uncut Kemp rubies.",
        "heritage_story": (
            "Inspired by the sanctum reliefs of the Brihadeeswara Temple in Thanjavur, master sthapatis "
            "spend 140 hours hand-chasing each Gajalakshmi medallion before setting natural Kemp cabochons "
            "and pearl drops along the sacred crescent."
        ),
        "image_url": "/static/images/kemp-haram.jpg",
        "stock_count": 4,
        "featured": True,
    },
    {
        "item_id": "SAJ-NCK-002",
        "slug": "thanjavur-kasu-mala-locket",
        "name": "Thanjavur 108-Coin Kasu Mala",
        "category": "Chokers & Necklaces",
        "craft_style": "Repoussé Coin Craft",
        "pavilion": "kaveri-bridal",
        "bridal_slot": "necklace",
        "price_inr": 198000,
        "making_charge_inr": 16800,
        "weight_grams": 52.0,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Kumbakonam, Tamil Nadu",
        "gemstones": "Antique Matte Gold Coins, Ruby Centerpiece",
        "short_desc": "Overlapping Goddess Lakshmi gold coins strung seamlessly to drape gracefully over Kanjeevaram silk.",
        "heritage_story": (
            "Symbolizing Ashtalakshmi abundance for the Muhurtham bride, every individual coin is stamped "
            "and hand-burnished in Kumbakonam so the necklace cascades like liquid gold over zari borders."
        ),
        "image_url": "/static/images/kasu-mala.jpg",
        "stock_count": 6,
        "featured": True,
    },
    {
        "item_id": "SAJ-WST-003",
        "slug": "madurai-meenakshi-nakshi-oddiyanam",
        "name": "Madurai Meenakshi Nakshi Oddiyanam",
        "category": "Waistbelts (Oddiyanam)",
        "craft_style": "High-Relief Nakshi Sculpture",
        "pavilion": "garbhagriha",
        "bridal_slot": "waistbelt",
        "price_inr": 340000,
        "making_charge_inr": 31000,
        "weight_grams": 92.4,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Madurai, Tamil Nadu",
        "gemstones": "Temple Kemp Rubies, Panna Emeralds, Ghungroo Drops",
        "short_desc": "Sculpted bridal waistbelt featuring Ashta-Lakshmi motifs, peacock clasps, and rhythmic gold ghungroos.",
        "heritage_story": (
            "Worn to cinch the bridal Kanjeevaram saree, this hinged Oddiyanam unites temple iconography "
            "with subtle articulation so the bride moves effortlessly through every wedding ritual."
        ),
        "image_url": "/static/images/oddiyanam.jpg",
        "stock_count": 3,
        "featured": True,
    },
    {
        "item_id": "SAJ-EAR-004",
        "slug": "mayura-temple-jhumka-mattal",
        "name": "Mayura Peacock Jhumkas with Pearl Mattal",
        "category": "Earrings & Jhumkas",
        "craft_style": "Filigree & Granulation",
        "pavilion": "sacred-adorns",
        "bridal_slot": "earrings",
        "price_inr": 112000,
        "making_charge_inr": 11500,
        "weight_grams": 28.6,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Coimbatore, Tamil Nadu",
        "gemstones": "Freshwater Basra-style Pearls, Kemp Rubies",
        "short_desc": "Twin dancing-peacock bell jhumkas paired with triple-strand pearl earchains (Mattal).",
        "heritage_story": (
            "Traditional bridal Mattal chains distribute the weight of heirloom jhumkas across the hair "
            "while framing the face with lustrous pearl arcs and delicate temple bells."
        ),
        "image_url": "/static/images/peacock-jhumkas.jpg",
        "stock_count": 8,
        "featured": True,
    },
    {
        "item_id": "SAJ-HED-005",
        "slug": "suryaprabha-chandraprabha-netti-chutti",
        "name": "Suryaprabha Netti Chutti & Surya-Chandra Set",
        "category": "Headpieces (Netti Chutti)",
        "craft_style": "Kemp & Temple Filigree",
        "pavilion": "sacred-adorns",
        "bridal_slot": "headpiece",
        "price_inr": 96000,
        "making_charge_inr": 9800,
        "weight_grams": 24.2,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Nagercoil, Tamil Nadu",
        "gemstones": "Cabochon Kemp Stones, Seed Pearls",
        "short_desc": "Forehead Netti Chutti accompanied by celestial Sun and Moon hair crests (Surya & Chandra Pirai).",
        "heritage_story": (
            "In South Indian bridal tradition, the Surya and Chandra emblems bless the bride with radiant "
            "vitality and serene grace, echoing the classical Bharatanatyam temple crown."
        ),
        "image_url": "/static/images/netti-chutti.jpg",
        "stock_count": 5,
        "featured": True,
    },
    {
        "item_id": "SAJ-BNG-006",
        "slug": "mysuru-royal-vanki-bangle-pair",
        "name": "Mysuru Royal Nagas Vanki & Kada Pair",
        "category": "Bangles & Vanki",
        "craft_style": "Nagas & Emerald Kemp",
        "pavilion": "royal-court",
        "bridal_slot": "bangles",
        "price_inr": 215000,
        "making_charge_inr": 19000,
        "weight_grams": 58.0,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Mysuru, Karnataka",
        "gemstones": "Kemp Rubies, Kempu Emeralds, Gold Beads",
        "short_desc": "Inverted-V Nagas armlet (Vanki) paired with screw-clasp Makara bridal bangles.",
        "heritage_story": (
            "Crafted in the heritage workshops of Mysuru, the Vanki armlet honors sacred serpent motifs "
            "believed to safeguard the bride as she steps into a new chapter of life."
        ),
        "image_url": "/static/images/vanki-bangles.jpg",
        "stock_count": 5,
        "featured": True,
    },
    {
        "item_id": "SAJ-HAR-007",
        "slug": "karaikudi-chettinad-manga-mala",
        "name": "Karaikudi Chettinad Manga Mala",
        "category": "Haram & Long Necklaces",
        "craft_style": "Chettinad Paisley Kemp",
        "pavilion": "royal-court",
        "bridal_slot": "haram",
        "price_inr": 262000,
        "making_charge_inr": 22500,
        "weight_grams": 68.4,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Karaikudi, Chettinad",
        "gemstones": "Hand-cut Red & Green Kemp, Uncut Polki Accent",
        "short_desc": "Thirty-six auspicious mango-paisley links studded with deep crimson Kemp and framed by peacock pendants.",
        "heritage_story": (
            "The Manga Mala celebrates fertility and auspicious beginnings. Chettinad merchant families "
            "treasured these vivid paisley garlands as centerpiece heirlooms passed across generations."
        ),
        "image_url": "/static/images/manga-mala.jpg",
        "stock_count": 4,
        "featured": False,
    },
    {
        "item_id": "SAJ-NCK-008",
        "slug": "palakka-kerala-emerald-attigai",
        "name": "Palakka & Kemp Bridal Attigai Choker",
        "category": "Chokers & Necklaces",
        "craft_style": "Heritage Attigai & Enamel",
        "pavilion": "kaveri-bridal",
        "bridal_slot": "necklace",
        "price_inr": 154000,
        "making_charge_inr": 13900,
        "weight_grams": 41.2,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Thrissur & Tiruchirappalli",
        "gemstones": "Emerald-green Palakka Enamel, Kemp Rubies",
        "short_desc": "Close-fitting bridal Attigai collar adorned with leaf-shaped emerald Palakka crests and gold droplets.",
        "heritage_story": (
            "Sitting high along the collarbone above a longer Kasu Mala or Kemp Haram, the Attigai anchors "
            "the classic multi-layered South Indian bridal silhouette."
        ),
        "image_url": "/static/images/attigai-choker.jpg",
        "stock_count": 7,
        "featured": False,
    },
    {
        "item_id": "SAJ-EAR-009",
        "slug": "kaveri-chandbali-jimikki",
        "name": "Kaveri Crescent Chandbali Jimikki",
        "category": "Earrings & Jhumkas",
        "craft_style": "Crescent Temple Granulation",
        "pavilion": "kaveri-bridal",
        "bridal_slot": "earrings",
        "price_inr": 88000,
        "making_charge_inr": 8900,
        "weight_grams": 22.8,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Tiruchirappalli, Tamil Nadu",
        "gemstones": "Kemp Rubies, Pearl Cluster Fringes",
        "short_desc": "Luminous crescent-moon studs suspending fluted temple bells with delicate pearl clusters.",
        "heritage_story": (
            "Designed for Sangeet and Nalangu ceremonies, these agile Chandbali Jimikkis echo temple "
            "gopuram arches with shimmering rava gold beads."
        ),
        "image_url": "/static/images/peacock-jhumkas.jpg",
        "stock_count": 9,
        "featured": False,
    },
    {
        "item_id": "SAJ-BNG-010",
        "slug": "mahalakshmi-gajendra-kemp-bangles",
        "name": "Gajendra Kemp Bridal Bangles (Set of 4)",
        "category": "Bangles & Vanki",
        "craft_style": "Gajendra Temple Embossing",
        "pavilion": "garbhagriha",
        "bridal_slot": "bangles",
        "price_inr": 176000,
        "making_charge_inr": 15200,
        "weight_grams": 46.8,
        "purity": "22K (916 BIS Hallmarked)",
        "origin": "Chennai & Madurai, Tamil Nadu",
        "gemstones": "Alternating Ruby & Emerald Kemp Cabochons",
        "short_desc": "Four richly embossed 22K temple bangles featuring royal elephant processions and ruby rosettes.",
        "heritage_story": (
            "Paired beside glass wedding bangles, Gajendra kadas frame the bride's hennaed hands during "
            "the sacred Kanyadaan and Mangalsutra ceremonies."
        ),
        "image_url": "/static/images/vanki-bangles.jpg",
        "stock_count": 6,
        "featured": False,
    },
]


def ensure_seed_catalog(store: DataStore) -> None:
    """Populate initial South Indian bridal jewelry catalog if store is empty."""
    existing = store.list_jewelry()
    if existing:
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    for item in SEED_JEWELRY:
        record = dict(item)
        record["created_at"] = now_iso
        store.upsert_jewelry(record)


def filter_jewelry(
    items: list[dict[str, Any]],
    *,
    category: str = "",
    pavilion: str = "",
    query: str = "",
    sort_by: str = "featured",
    max_price: int | None = None,
) -> list[dict[str, Any]]:
    """Filter and sort jewelry items by category, exhibition pavilion, search, and price."""
    result = items
    if category:
        result = [it for it in result if it.get("category") == category]
    if pavilion:
        result = [it for it in result if it.get("pavilion") == pavilion]
    if max_price is not None and max_price > 0:
        result = [it for it in result if int(it.get("price_inr", 0)) <= max_price]
    if query:
        q = query.strip().lower()
        result = [
            it
            for it in result
            if q in it.get("name", "").lower()
            or q in it.get("craft_style", "").lower()
            or q in it.get("origin", "").lower()
            or q in it.get("short_desc", "").lower()
            or q in it.get("gemstones", "").lower()
        ]

    if sort_by == "price_asc":
        result = sorted(result, key=lambda x: int(x.get("price_inr", 0)))
    elif sort_by == "price_desc":
        result = sorted(result, key=lambda x: int(x.get("price_inr", 0)), reverse=True)
    elif sort_by == "weight_desc":
        result = sorted(result, key=lambda x: float(x.get("weight_grams", 0)), reverse=True)
    else:
        result = sorted(result, key=lambda x: (not x.get("featured", False), x.get("name", "")))
    return result


def create_or_update_jewelry(store: DataStore, form_data: dict[str, Any], item_id: str | None = None) -> dict[str, Any]:
    """Curator/Admin operation to add or update a jewelry exhibition piece."""
    name = sanitize_text(form_data.get("name", ""), 120)
    if len(name) < 3:
        raise ValueError("Piece name must be at least 3 characters.")

    price_inr = int(form_data.get("price_inr", 0))
    making_charge_inr = int(form_data.get("making_charge_inr", 0))
    weight_grams = float(form_data.get("weight_grams", 0))
    stock_count = int(form_data.get("stock_count", 0))
    if price_inr <= 0 or weight_grams <= 0 or stock_count < 0:
        raise ValueError("Price and weight must be positive, and stock cannot be negative.")

    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    existing = store.get_jewelry(item_id) if item_id else None
    new_id = item_id or f"SAJ-CUR-{uuid.uuid4().hex[:6].upper()}"

    record = {
        "item_id": new_id,
        "slug": slug,
        "name": name,
        "category": sanitize_text(form_data.get("category", CATEGORIES[0]), 60),
        "craft_style": sanitize_text(form_data.get("craft_style", "Temple Nakshi"), 80),
        "pavilion": sanitize_text(form_data.get("pavilion", "garbhagriha"), 40),
        "bridal_slot": sanitize_text(form_data.get("bridal_slot", "necklace"), 30),
        "price_inr": price_inr,
        "making_charge_inr": max(0, making_charge_inr),
        "weight_grams": round(weight_grams, 2),
        "purity": sanitize_text(form_data.get("purity", "22K (916 BIS Hallmarked)"), 60),
        "origin": sanitize_text(form_data.get("origin", "Tamil Nadu"), 80),
        "gemstones": sanitize_text(form_data.get("gemstones", "Kemp Rubies & Pearls"), 120),
        "short_desc": sanitize_text(form_data.get("short_desc", ""), 260),
        "heritage_story": sanitize_text(form_data.get("heritage_story", ""), 800),
        "image_url": sanitize_text(
            form_data.get("image_url") or "/static/images/kemp-haram.jpg", 200
        ),
        "stock_count": stock_count,
        "featured": bool(form_data.get("featured")),
        "created_at": existing["created_at"] if existing else datetime.now(timezone.utc).isoformat(),
    }
    return store.upsert_jewelry(record)

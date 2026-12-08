
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "category"
BASE_URL = "https://unix-shop.ir"

# Stable, readable slugs. Category IDs remain the source of truth so renaming a
# category in the ERP does not silently change its URL.
CATEGORY_SLUGS = {
    1: "laptop",
    2: "accessories",
    3: "lenovo-laptop",
    4: "asus-laptop",
    5: "hp-laptop",
    6: "acer-laptop",
    7: "stock-laptop",
    8: "used-laptop",
    9: "mouse",
    10: "wired-mouse",
    11: "wireless-mouse",
    12: "cooling-pad",
    13: "gamepad",
    14: "wired-gamepad",
    15: "wireless-gamepad",
    16: "mouse-pad",
    17: "adapter",
    18: "keyboard-stickers",
    19: "laptop-bag",
    20: "monitor",
    21: "innoverse-monitor",
    22: "gaming-wheel",
    23: "twisted-minds-monitor",
    24: "aoc-monitor",
}


# ============================================================
# URL HELPERS
# ============================================================

def root_relative_url(path: str) -> str:
    """
    Convert a website-root path into a path relative to:
        category/<slug>/index.html

    Example:
        /css/style.css -> ../../css/style.css
    """
    return "../../" + path.lstrip("/")


def category_url(category_id: int) -> str | None:
    """
    Absolute website URL path.
    Used for canonical URLs and SEO structured data.
    """
    slug = CATEGORY_SLUGS.get(int(category_id))
    return f"/category/{slug}/" if slug else None


def local_category_url(category_id: int) -> str | None:
    """
    Relative URL for navigation between generated category pages.

    Example:
        ../monitor/index.html
    """
    slug = CATEGORY_SLUGS.get(int(category_id))
    return f"../{slug}/index.html" if slug else None


def product_url(code: str) -> str:
    """
    Absolute website URL path.
    Used only for SEO structured data.
    """
    code = clean(code)
    return f"/product.html?code={code}"


def local_product_url(code: str) -> str:
    """
    Relative URL for product links inside locally opened category pages.
    """
    code = clean(code)
    return f"../../product.html?code={code}"


# ============================================================
# GENERAL HELPERS
# ============================================================

def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def normalize_id(value: object) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def descendants(
    category_id: int,
    by_id: dict[int, dict],
    children: dict[int | None, list[dict]],
) -> set[int]:
    result = {category_id}
    stack = [category_id]

    while stack:
        current = stack.pop()

        for child in children.get(current, []):
            cid = normalize_id(child.get("id"))

            if cid is not None and cid not in result:
                result.add(cid)
                stack.append(cid)

    return result


def category_path(
    category_id: int,
    by_id: dict[int, dict],
) -> list[dict]:
    result: list[dict] = []
    seen: set[int] = set()
    current = by_id.get(category_id)

    while current:
        cid = normalize_id(current.get("id"))

        if cid is None or cid in seen:
            break

        seen.add(cid)
        result.insert(0, current)

        parent = normalize_id(current.get("parent_id"))
        current = by_id.get(parent) if parent is not None else None

    return result


# ============================================================
# PRODUCT INFORMATION
# ============================================================

def spec_summary(product: dict, specs: dict) -> str:
    spec = specs.get(str(product.get("id"))) or {}

    pieces: list[str] = []

    basic = spec.get("basic") or {}
    processor = spec.get("processor") or {}
    memory = spec.get("memory") or {}
    storage = spec.get("storage") or {}
    display = spec.get("display") or {}
    graphics = spec.get("graphics") or {}

    for value in (basic.get("brand"), basic.get("model")):
        if clean(value):
            pieces.append(clean(value))

    if clean(processor.get("model")):
        pieces.append(clean(processor["model"]))

    if memory.get("capacity_gb"):
        pieces.append(
            f"رم {clean(memory['capacity_gb'])} گیگابایت"
        )

    if storage.get("capacity_gb"):
        pieces.append(
            f"حافظه {clean(storage['capacity_gb'])} گیگابایت"
        )

    if display.get("size_inch"):
        pieces.append(
            f"نمایشگر {clean(display['size_inch'])} اینچ"
        )

    if graphics.get("model_gpu"):
        pieces.append(clean(graphics["model_gpu"]))

    return "، ".join(pieces[:5])


# ============================================================
# CATEGORY SEO CONTENT
# ============================================================

def category_title(name: str, parent: str | None) -> str:
    if name == "لپ تاپ":
        return "لپ‌تاپ | مشخصات، قیمت و موجودی لپ تاپ در ارومیه | یونیکس شاپ"

    if name == "لوازم جانبی":
        return "لوازم جانبی لپ تاپ و کامپیوتر | مشخصات و قیمت | یونیکس شاپ"

    if name == "مانیتور":
        return "مانیتور | مشخصات، قیمت و موجودی مانیتور در ارومیه | یونیکس شاپ"

    if parent == "لپ تاپ":
        return f"لپ‌تاپ {name} | مشخصات و قیمت مدل‌های {name} | یونیکس شاپ"

    if parent == "لوازم جانبی":
        return f"{name} | مشخصات و قیمت {name} | یونیکس شاپ"

    if parent == "مانیتور":
        return f"مانیتور {name} | مشخصات و قیمت | یونیکس شاپ"

    return f"{name} | مشخصات و قیمت محصولات | یونیکس شاپ"


def category_description(
    name: str,
    parent: str | None,
    count: int,
) -> str:
    if name == "لپ تاپ":
        return (
            f"مشاهده {count} مدل لپ‌تاپ فعال در یونیکس شاپ؛ "
            "مشخصات فنی، قیمت و وضعیت موجودی مدل‌های مختلف برای بررسی در ارومیه."
        )

    if name == "لوازم جانبی":
        return (
            f"مشاهده {count} محصول از لوازم جانبی لپ‌تاپ و کامپیوتر "
            "در یونیکس شاپ؛ ماوس، کول‌پد، کیف، تبدیل و سایر تجهیزات "
            "با مشخصات و قیمت."
        )

    if name == "مانیتور":
        return (
            f"مشاهده {count} مدل مانیتور در یونیکس شاپ؛ بررسی مشخصات فنی، "
            "اندازه، رزولوشن، برند، قیمت و وضعیت موجودی مانیتورها."
        )

    if parent == "لپ تاپ":
        return (
            f"مدل‌های لپ‌تاپ {name} در یونیکس شاپ؛ مشخصات فنی، قیمت "
            "و وضعیت موجودی مدل‌های فعال را بررسی و برای مقایسه باز کنید."
        )

    if parent == "لوازم جانبی":
        return (
            f"محصولات دسته {name} در یونیکس شاپ؛ مشاهده مشخصات، قیمت "
            "و موجودی محصولات فعال و ورود به صفحه هر محصول برای اطلاعات کامل‌تر."
        )

    if parent == "مانیتور":
        return (
            f"مانیتورهای برند {name} در یونیکس شاپ؛ مشخصات فنی، اندازه، "
            "رزولوشن، قیمت و موجودی مدل‌های فعال را مشاهده کنید."
        )

    return (
        f"مشاهده محصولات {name} در یونیکس شاپ "
        "با مشخصات فنی، قیمت و وضعیت موجودی."
    )


def category_intro(
    name: str,
    parent: str | None,
    count: int,
) -> str:
    if name == "لپ تاپ":
        return (
            "در این صفحه فهرست لپ‌تاپ‌های فعال یونیکس شاپ را می‌بینید. "
            "برای هر مدل، صفحه اختصاصی با مشخصات فنی و اطلاعات "
            "به‌روز قیمت و موجودی در دسترس است."
        )

    if name == "لوازم جانبی":
        return (
            "در این صفحه می‌توانید لوازم جانبی لپ‌تاپ و کامپیوتر را "
            "بر اساس دسته‌بندی بررسی کنید و برای دیدن جزئیات هر محصول "
            "وارد صفحه اختصاصی آن شوید."
        )

    if name == "مانیتور":
        return (
            "این صفحه فهرست مانیتورهای موجود در کاتالوگ یونیکس شاپ "
            "را جمع‌آوری می‌کند تا بتوانید مدل‌ها، مشخصات فنی و "
            "صفحات اختصاصی آن‌ها را سریع‌تر بررسی کنید."
        )

    if parent == "لپ تاپ":
        return (
            f"در دسته لپ‌تاپ {name}، مدل‌های فعال یونیکس شاپ را "
            "همراه با مشخصات کلیدی و لینک صفحه اختصاصی هر محصول مشاهده می‌کنید."
        )

    if parent == "لوازم جانبی":
        return (
            f"این صفحه محصولات دسته {name} را در یک فهرست قابل بررسی "
            "جمع‌آوری کرده و برای هر محصول به صفحه اختصاصی آن لینک می‌دهد."
        )

    if parent == "مانیتور":
        return (
            f"در این صفحه مدل‌های مانیتور برند {name} را همراه با "
            "مشخصات اصلی و لینک صفحه اختصاصی هر محصول مشاهده می‌کنید."
        )

    return (
        f"فهرست محصولات {name} در یونیکس شاپ با لینک مستقیم "
        "به صفحه هر محصول و اطلاعات قابل بررسی."
    )


# ============================================================
# CATEGORY NAVIGATION
# ============================================================

def render_child_nav(
    path: list[dict],
    children: dict[int | None, list[dict]],
    product_category_ids: set[int],
    descendants_cache: dict[int, set[int]],
) -> str:
    current = path[-1]
    cid = normalize_id(current.get("id"))

    if cid is None:
        return ""

    nav_items = []

    for child in children.get(cid, []):
        child_id = normalize_id(child.get("id"))

        if child_id is None:
            continue

        if not (descendants_cache[child_id] & product_category_ids):
            continue

        # Local sibling-category link.
        url = local_category_url(child_id)

        if not url:
            continue

        nav_items.append(
            f'<a class="category-chip" href="{esc(url)}">'
            f'{esc(clean(child.get("name")))}</a>'
        )

    if not nav_items:
        return ""

    return f'''<section class="category-subcategories" aria-labelledby="subcategory-title">
<h2 id="subcategory-title">دسته‌های مرتبط</h2>
<div class="category-chip-list">{"".join(nav_items)}</div>
</section>'''


def render_root_child_nav(
    cid: int,
    children: dict[int | None, list[dict]],
    product_category_ids: set[int],
    descendants_cache: dict[int, set[int]],
) -> str:
    links = []

    for child in children.get(cid, []):
        child_id = normalize_id(child.get("id"))

        if child_id is None:
            continue

        if not (descendants_cache[child_id] & product_category_ids):
            continue

        url = local_category_url(child_id)

        if not url:
            continue

        links.append(
            f'<a href="{esc(url)}" class="category-chip">'
            f'{esc(clean(child.get("name")))}</a>'
        )

    if not links:
        return ""

    return f'''<section class="category-subcategories">
<h2>برندها و دسته‌های این بخش</h2>
<div class="category-chip-list">{"".join(links)}</div>
</section>'''


# ============================================================
# PRODUCT CARDS
# ============================================================

def render_product_card(product: dict, specs: dict) -> str:
    code = clean(product.get("code"))
    name = clean(product.get("name")) or code

    image = (
        f"../../images/products/{esc(code)}.webp"
        if code
        else "../../images/logo.png"
    )

    summary = spec_summary(product, specs)

    if not summary:
        summary = (
            clean(product.get("technical_specs"))
            or "مشاهده مشخصات فنی و اطلاعات محصول در صفحه اختصاصی."
        )

    qty = float(product.get("qty") or 0)

    status_class = "in-stock" if qty > 0 else "out-of-stock"
    status_text = "موجود" if qty > 0 else "ناموجود"

    # Relative product URL for local browsing.
    product_link = local_product_url(code)

    return f'''<article class="category-product-card">
<a class="category-product-media" href="{esc(product_link)}" aria-label="مشاهده {esc(name)}">
<span class="category-stock-badge {status_class}" data-stock-for="{esc(code)}">{status_text}</span>
<img src="{image}" alt="{esc(name)}" loading="lazy" decoding="async" data-image-base="../../images/products/{esc(code)}" onerror="categoryImageFallback(this)">
<div class="category-image-fallback" hidden>یونیکس شاپ</div>
</a>
<div class="category-product-body">
<p class="category-product-code">{esc(code)}</p>
<h3><a href="{esc(product_link)}">{esc(name)}</a></h3>
<p class="category-product-summary">{esc(summary)}</p>
<div class="category-product-footer">
<div class="category-product-price" data-price-for="{esc(code)}">قیمت در صفحه محصول</div>
<a class="category-product-link" href="{esc(product_link)}">مشاهده مشخصات <span>←</span></a>
</div>
</div>
</article>'''


# ============================================================
# CATEGORY PAGE GENERATOR
# ============================================================

def build_page(
    category: dict,
    products: list[dict],
    categories_by_id: dict[int, dict],
    children: dict[int | None, list[dict]],
    specs: dict,
    descendants_cache: dict[int, set[int]],
) -> str:

    cid = normalize_id(category.get("id"))

    if cid is None:
        raise ValueError("Invalid category ID")

    name = clean(category.get("name"))

    path = category_path(cid, categories_by_id)

    parent_name = (
        clean(path[-2].get("name"))
        if len(path) > 1
        else None
    )

    descendants_ids = descendants_cache[cid]

    matching = [
        p for p in products
        if normalize_id(p.get("category_id")) in descendants_ids
    ]

    matching.sort(
        key=lambda p: (
            float(p.get("qty") or 0) <= 0,
            clean(p.get("name")).lower(),
        )
    )

    # Absolute URL for SEO.
    url_path = category_url(cid)

    if not url_path:
        raise ValueError(f"No URL slug configured for category ID {cid}")

    canonical = BASE_URL + url_path

    title = category_title(name, parent_name)
    description = category_description(name, parent_name, len(matching))

    display_name = name

    if parent_name == "لپ تاپ":
        display_name = f"لپ‌تاپ {name}"
    elif parent_name == "مانیتور":
        display_name = f"مانیتور {name}"

    product_category_ids = {
        normalize_id(p.get("category_id"))
        for p in products
        if normalize_id(p.get("category_id")) is not None
    }

    # ========================================================
    # SEO STRUCTURED DATA
    # Keep these URLs absolute for Google.
    # ========================================================

    breadcrumb = [
        {
            "@type": "ListItem",
            "position": 1,
            "name": "خانه",
            "item": BASE_URL + "/",
        },
        {
            "@type": "ListItem",
            "position": 2,
            "name": "محصولات",
            "item": BASE_URL + "/products.html",
        },
    ]

    for i, item in enumerate(path, start=3):
        item_id = normalize_id(item.get("id"))

        item_url = (
            BASE_URL + category_url(item_id)
            if item_id in CATEGORY_SLUGS
            else None
        )

        entry = {
            "@type": "ListItem",
            "position": i,
            "name": clean(item.get("name")),
        }

        if item_url:
            entry["item"] = item_url

        breadcrumb.append(entry)

    breadcrumb_schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": breadcrumb,
    }

    item_list = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "url": canonical,
        "numberOfItems": len(matching),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "name": clean(p.get("name")) or clean(p.get("code")),
                "url": BASE_URL + product_url(clean(p.get("code"))),
            }
            for i, p in enumerate(matching, start=1)
        ],
    }

    collection_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": name,
        "url": canonical,
        "description": description,
        "isPartOf": {
            "@type": "WebSite",
            "name": "یونیکس شاپ",
            "url": BASE_URL + "/",
        },
    }

    # ========================================================
    # BREADCRUMBS
    # Relative URLs for local browsing.
    # ========================================================

    breadcrumbs_html = [
        '<nav class="category-breadcrumb" aria-label="مسیر صفحه">',
        '<a href="../../index.html">خانه</a>',
        '<span>›</span>',
        '<a href="../../products.html">محصولات</a>',
    ]

    for item in path:
        item_id = normalize_id(item.get("id"))

        if item_id is None:
            continue

        breadcrumbs_html.append('<span>›</span>')

        item_name = clean(item.get("name"))

        local_url = local_category_url(item_id)

        if item_id == cid:
            breadcrumbs_html.append(
                f'<span aria-current="page">{esc(item_name)}</span>'
            )
        elif local_url:
            breadcrumbs_html.append(
                f'<a href="{esc(local_url)}">{esc(item_name)}</a>'
            )
        else:
            breadcrumbs_html.append(
                f'<span>{esc(item_name)}</span>'
            )

    breadcrumbs_html.append("</nav>")

    # ========================================================
    # SUBCATEGORIES
    # ========================================================

    subcategories_html = render_child_nav(
        path,
        children,
        product_category_ids,
        descendants_cache,
    )

    child_links_for_root = ""

    if len(path) == 1:
        child_links_for_root = render_root_child_nav(
            cid,
            children,
            product_category_ids,
            descendants_cache,
        )

    # ========================================================
    # PRODUCT CARDS
    # ========================================================

    product_cards = "".join(
        render_product_card(p, specs)
        for p in matching
    )

    if not product_cards:
        product_cards = '''<div class="category-empty">
<h2>محصول فعالی در این دسته ثبت نشده است</h2>
<p>برای مشاهده همه محصولات به فهرست محصولات یونیکس شاپ بروید.</p>
<a href="../../products.html" class="category-main-action">مشاهده همه محصولات</a>
</div>'''

    # ========================================================
    # FINAL HTML
    # ========================================================

    return f'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{esc(canonical)}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<meta property="og:locale" content="fa_IR">
<meta property="og:type" content="website">
<meta property="og:site_name" content="یونیکس شاپ">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{BASE_URL}/images/logo.png">

<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">

<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">

<link rel="stylesheet" href="../../css/style.css?v=1.7.0">
<link rel="stylesheet" href="../../css/category-page.css?v=1.0.0">
<link rel="stylesheet" href="../../css/shared-layout.css?v=1.0.2">

<link rel="icon" href="../../images/Favicon/favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="../../images/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="../../images/Favicon/favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="../../images/Favicon/favicon-16x16.png">
<link rel="apple-touch-icon" sizes="180x180" href="../../images/Favicon/apple-touch-icon.png">
<script>
(function () {{
    try {{
        var saved = localStorage.getItem('unix-shop-theme');
        var theme = saved || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);
    }} catch (error) {{}}
}})();
</script>

<script type="application/ld+json">{json.dumps(collection_schema, ensure_ascii=False, separators=(",", ":"))}</script>
<script type="application/ld+json">{json.dumps(item_list, ensure_ascii=False, separators=(",", ":"))}</script>
<script type="application/ld+json">{json.dumps(breadcrumb_schema, ensure_ascii=False, separators=(",", ":"))}</script>
</head>

<body>

<div class="announcement-bar">
    <div class="wrap announcement-inner">
      <span><i class="live-dot"></i> قیمت‌ها و موجودی محصولات به‌روز هستند</span>
      <span class="announcement-note">برای خرید و دریافت مشاوره با ما در تماس باشید</span>
      <a href="tel:+989384081327">تماس: ۱۳۲۷ ۴۰۸ ۰۹۳۸</a>
    </div>
</div>

<header class="header" id="home">
    <div class="wrap header-main">
      <a class="brand" href="../../index.html" aria-label="صفحه اصلی یونیکس شاپ">
        <img src="../../images/logo.png" alt="یونیکس شاپ" width="160" height="60">
        <span> یونیکس <span class="brand-accent"> شاپ </span><small>دنیای انتخاب هوشمند</small></span>
      </a>
      <nav class="main-nav" aria-label="منوی اصلی">
        <a class="nav-link" href="../../index.html#home">خانه</a>
        <a class="nav-link" href="../../index.html#categories">دسته‌بندی‌ها</a>
        <a class="nav-link active" href="../../products.html">محصولات</a>
        <a class="nav-link" href="../../products.html?finder=1">راهنمای انتخاب</a>
        <a class="nav-link" href="../../compare.html">مقایسه محصولات</a>
        <a class="nav-link" href="../../about.html">درباره ما</a>
        <a class="nav-link" href="../../contact.html">تماس با ما</a>
      </nav>
      <div class="header-actions">
        <a class="header-contact" href="../../contact.html"><span>مشاوره و خرید</span><b>←</b></a>
        <button class="theme-toggle" type="button" aria-label="تغییر حالت روشن و تاریک" aria-pressed="false"><span class="theme-toggle-icon theme-toggle-sun">☀</span><span class="theme-toggle-track"><span class="theme-toggle-thumb"></span></span><span class="theme-toggle-icon theme-toggle-moon">☾</span></button>
        <button class="mobile-menu-button" type="button" aria-label="باز کردن منوی سایت" aria-expanded="false"><span></span><span></span><span></span></button>
      </div>
    </div>
</header>

<main class="category-page">
<div class="section-container">

{''.join(breadcrumbs_html)}

<section class="category-hero">
<div class="category-hero-copy">
<span class="section-eyebrow">دسته‌بندی محصولات یونیکس شاپ</span>
<h1>{esc(display_name)}</h1>
<p>{esc(category_intro(name, parent_name, len(matching)))}</p>
</div>

<div class="category-hero-meta">
<strong>{len(matching):,}</strong>
<span>محصول</span>
</div>
</section>

{subcategories_html}

{child_links_for_root}

<section class="category-products-section" aria-labelledby="category-products-title">

<div class="category-section-heading">
<div>
<span class="section-eyebrow">محصولات این دسته</span>
<h2 id="category-products-title">مدل‌های {esc(display_name)}</h2>
</div>

<a href="../../products.html" class="category-main-action secondary">
همه محصولات <span>←</span>
</a>
</div>

<div class="category-products-grid">
{product_cards}
</div>

</section>

<section class="category-seo-text">
<h2>مشخصات و اطلاعات {esc(name)} در یونیکس شاپ</h2>
<p>{esc(category_description(name, parent_name, len(matching)))}</p>
<p>
برای بررسی دقیق‌تر هر مدل، روی نام محصول کلیک کنید تا صفحه اختصاصی همان محصول،
مشخصات فنی، تصویر و اطلاعات به‌روز قیمت و موجودی را ببینید.
</p>
</section>

</div>
</main>

<footer class="product-footer">
<div class="product-footer-inner">
<span>© یونیکس شاپ — ارومیه، آذربایجان غربی</span>
<a href="../../products.html">محصولات</a>
<a href="../laptop/index.html">لپ تاپ</a>
<a href="../monitor/index.html">مانیتور</a>
<a href="../accessories/index.html">لوازم جانبی</a>
<a href="../../index.html#contact">تماس با ما</a>
</div>
</footer>

<script>
async function refreshCategoryLiveData() {{
    try {{
        const response = await fetch(
            '../../data/availability.json',
            {{ cache: 'no-store' }}
        );

        if (!response.ok) return;

        const products = await response.json();

        const byCode = new Map(
            Array.isArray(products)
                ? products.map(item => [
                    String(item.code || '').trim(),
                    item
                ])
                : []
        );

        document.querySelectorAll('[data-stock-for]').forEach(el => {{
            const code = el.dataset.stockFor || '';
            const product = byCode.get(code);

            if (!product) {{
                el.closest('.category-product-card')?.remove();
                return;
            }}

            const inStock = Number(product.qty || 0) > 0;

            el.textContent = inStock ? 'موجود' : 'ناموجود';
            el.classList.toggle('in-stock', inStock);
            el.classList.toggle('out-of-stock', !inStock);
        }});

        document.querySelectorAll('[data-price-for]').forEach(el => {{
            const code = el.dataset.priceFor || '';
            const product = byCode.get(code);

            if (!product) {{
                el.textContent = '';
                return;
            }}

            const price = Number(product.sale_price || 0);

            if (!Number.isFinite(price) || price <= 0) {{
                el.textContent = 'استعلام قیمت';
                return;
            }}

            el.textContent =
                new Intl.NumberFormat('fa-IR').format(Math.round(price))
                + ' ریال';
        }});

    }} catch (error) {{
        console.warn('Category live data error:', error);
    }}
}}


function categoryImageFallback(img) {{
    const base = img.dataset.imageBase;
    const step = img.dataset.imageStep || 'webp';

    if (step === 'webp') {{
        img.dataset.imageStep = 'jpg';
        img.src = base + '.jpg';
        return;
    }}

    if (step === 'jpg') {{
        img.dataset.imageStep = 'jpeg';
        img.src = base + '.jpeg';
        return;
    }}

    if (step === 'jpeg') {{
        img.dataset.imageStep = 'png';
        img.src = base + '.png';
        return;
    }}

    img.hidden = true;

    const fallback = img.nextElementSibling;

    if (fallback) {{
        fallback.hidden = false;
    }}
}}


refreshCategoryLiveData();
</script>

<script src="../../js/main.js?v=2.0.0" defer></script>
<script>
(function () {{
    const root = document.documentElement;
    const toggle = document.querySelector('.theme-toggle');

    function setTheme(mode, save) {{
        root.setAttribute('data-theme', mode);
        if (save) {{
            try {{ localStorage.setItem('unix-shop-theme', mode); }} catch (error) {{}}
        }}
        if (toggle) {{
            const dark = mode === 'dark';
            toggle.setAttribute('aria-pressed', dark ? 'true' : 'false');
            toggle.setAttribute('aria-label', dark ? 'فعال کردن حالت روشن' : 'فعال کردن حالت تاریک');
        }}
    }}

    setTheme(
        root.getAttribute('data-theme') ||
        (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
        false
    );

    if (toggle) {{
        toggle.addEventListener('click', function () {{
            setTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark', true);
        }});
    }}
}})();
</script>

</body>
</html>
'''


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    availability_file = DATA_DIR / "availability.json"
    categories_file = DATA_DIR / "categories.json"
    specs_file = DATA_DIR / "product-specs.json"

    for file_path in (
        availability_file,
        categories_file,
        specs_file,
    ):
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required data file not found: {file_path}"
            )

    availability = json.loads(
        availability_file.read_text(encoding="utf-8")
    )

    categories = json.loads(
        categories_file.read_text(encoding="utf-8")
    )

    specs_data = json.loads(
        specs_file.read_text(encoding="utf-8")
    )

    specs = (
        specs_data.get("products", {})
        if isinstance(specs_data, dict)
        else {}
    )

    categories_by_id = {
        int(c["id"]): c
        for c in categories
        if int(c.get("is_active", 0)) == 1
        and int(c["id"]) in CATEGORY_SLUGS
    }

    children: dict[int | None, list[dict]] = {}

    for c in categories_by_id.values():
        parent = normalize_id(c.get("parent_id"))
        children.setdefault(parent, []).append(c)

    for group in children.values():
        group.sort(
            key=lambda item: clean(item.get("name"))
        )

    active_products = [
        p for p in availability
        if int(p.get("is_active", 0)) == 1
        and clean(p.get("code"))
    ]

    descendants_cache = {
        cid: descendants(cid, categories_by_id, children)
        for cid in categories_by_id
    }

    # Generate all pages in a clean category directory.
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    generated = []

    for cid, category in categories_by_id.items():

        matching = [
            p for p in active_products
            if normalize_id(p.get("category_id"))
            in descendants_cache[cid]
        ]

        if not matching:
            continue

        slug = CATEGORY_SLUGS[cid]

        directory = OUTPUT_DIR / slug
        directory.mkdir(parents=True, exist_ok=True)

        page_html = build_page(
            category,
            active_products,
            categories_by_id,
            children,
            specs,
            descendants_cache,
        )

        (directory / "index.html").write_text(
            page_html,
            encoding="utf-8",
        )

        generated.append((cid, slug, len(matching)))

    print()
    print(f"Generated {len(generated)} category pages")
    print("-" * 50)

    for cid, slug, count in generated:
        print(
            f"  {cid}: /category/{slug}/ ({count} products)"
        )

    print("-" * 50)
    print("Category generation completed successfully.")


if __name__ == "__main__":
    main()

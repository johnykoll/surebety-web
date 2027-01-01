#!/usr/bin/env python3
"""Zostaví statický web surebety.blog z obsahu na WordPress.com.

Spúšťa sa v GitHub Actions. Obsah (stránky, články, kategórie) sťahuje
z verejného WordPress.com REST API a skladá ho do šablón v štýle „Terminál“.

  python build.py                 # stiahne obsah z WordPressu
  python build.py --fixtures dir  # použije lokálne JSON súbory (test)

Premenné prostredia:
  BASE_PATH  – predpona adries, napr. "/surebety-web" pre github.io ("" pre vlastnú doménu)
  TEST_SITE  – "1" = skúšobná verzia (noindex + pruh hore)
"""
import argparse, datetime, html, json, os, re, shutil, sys
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

SITE_ID = 30781076
API = f"https://public-api.wordpress.com/wp/v2/sites/{SITE_ID}"
DOMAIN = "https://surebety.blog"
BASE = os.environ.get("BASE_PATH", "").rstrip("/")
TEST = os.environ.get("TEST_SITE", "") == "1"
OUT = Path("_site")
ROOT = Path(__file__).parent
VER = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M")  # proti starej kópii CSS/JS v cache

FRONT_PAGE = 1023
POSTS_PAGE = 1547
RESPONSIBLE = 1636

# Menu (podľa menu na WordPresse, stav 11/2026). ("page"|"post", id, popis)
MENU = [
    ("Surebety", ("page", 88), [
        ("page", 326, "Typy stávok"), ("page", 436, "Ako narábať so sure betom"),
        ("page", 373, "Riziká"), ("page", 534, "Middle arbitráže"),
        ("page", 1126, "Koľko peňazí potrebuješ"), ("page", 929, "Prečo tipéri prehrávajú")]),
    ("Kancelárie a brokeri", ("page", 1281), [
        ("page", 1281, "Stávkové kancelárie a brokeri"), ("page", 1463, "Krypto kancelárie"),
        ("page", 904, "Stávkové burzy"), ("page", 2, "Bonus hunting")]),
    ("Nástroje", ("page", 1436), [
        ("page", 1436, "Surebet kalkulačka"), ("page", 1523, "Value bet kalkulačka"),
        ("page", 1776, "Simulátor kurzov"),
        ("page", 1524, "Blackjack tréner")]),
    ("Blackjack", ("page", 1553), [
        ("post", 1518, "Základná stratégia"), ("post", 1761, "Stratégia podľa kasína"),
        ("post", 1519, "Online blackjack"),
        ("post", 1520, "Počítanie kariet"), ("page", 1524, "Blackjack tréner")]),
    ("Pyramída", ("page", 1672), [("post", 1666, "Tipsport Pyramída – stratégia a šanca")]),
    ("Články", ("page", POSTS_PAGE), []),
]
FOOTER_MENU = [("page", 699, "Užitočné odkazy"), ("page", 438, "Galéria"),
               ("page", 655, "Kontakt"), ("page", RESPONSIBLE, "18+ Zodpovedné stávkovanie")]

START_HERE = [
    ("page", 88, "Čo je sure bet", "Princíp a výpočet arbitráže"),
    ("page", 1436, "Surebet kalkulačka", "Rozloženie vkladov za pár sekúnd"),
    ("post", 1601, "BetBurger", "Softvér, ktorý ti arbitráže nájde"),
    ("page", 1281, "Brokeri a kancelárie", "Kde stávkovať, aby ťa nezlimitovali"),
    ("page", 2, "Bonus hunting a riziká", "Ako začať s malým kapitálom a vyhnúť sa chybám"),
    ("page", 1672, "Tipsport Pyramída", "Hlavná cena nad 1,1 mil. € a ako ju hrať s rozumom"),
]
TOOLS = {  # stránka → nástroj na GitHub Pages (tu už JavaScript funguje)
    1436: "https://johnykoll.github.io/nastroje/surebet/?theme=terminal",
    1523: "https://johnykoll.github.io/nastroje/value/?theme=terminal",
    1524: "https://johnykoll.github.io/nastroje/blackjack/?theme=terminal",
    1776: "https://johnykoll.github.io/nastroje/kurzy/?theme=terminal",
}
INLINE_TOOLS = {  # odkaz v samostatnom odseku článku → vložený nástroj
    "https://johnykoll.github.io/nastroje/kurzy/": "Simulátor podhodnotených a nadhodnotených kurzov",
}
ICONS = {
    "calc": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 12h2M14 12h2M8 16h2M14 16h2"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "cards": '<rect x="3" y="5" width="11" height="15" rx="2"/><rect x="10" y="3" width="11" height="15" rx="2"/>',
}
SOCIAL = [("Facebook", "https://www.facebook.com/SurebetyBlog"),
          ("Instagram", "https://www.instagram.com/surebety.blog"),
          ("X / Twitter", "https://x.com/Jan786860682321")]
EMAIL = "jancibet@gmail.com"
GOATCOUNTER = "https://surebety.goatcounter.com/count"  # štatistiky: https://surebety.goatcounter.com
OG_DEFAULT = "/assets/og-image.png"  # obrázok pri zdieľaní (1200×630), ak článok nemá vlastný

# Ručne napísané popisy pre Google (meta description, do ~155 znakov). Inak sa berie úryvok z WordPressu.
DESCRIPTIONS = {
    88: "Čo je sure bet (športová arbitráž), kedy kurzy dvoch kancelárií zaručia zisk a ako rozložiť vklad – s príkladmi z praxe vrátane hendikepu.",
    326: "Na aké typy stávok sa pri surebetoch zamerať: tenis 1/2, futbal 1X2, hendikepy a over/under – a kde sa kancelárie líšia vo vyhodnocovaní.",
    373: "Na čo si dať pozor pri surebetoch: overenie dokladov, oneskorené kurzy v softvéri, palpable error, pohyb kurzov, limity a ďalšie chyby začiatočníkov.",
    436: "Vklady pri sure bete nemusíš rozkladať presne podľa kalkulačky. Ako podať viac na stranu, ktorú favorizuješ, a čo to znamená pre zisk.",
    534: "Middle arbitráž je surebet, ktorý necháva interval gólov či bodov – ak sa doň výsledok trafí, vyhráš na oboch stranách. Ako funguje a kedy sa oplatí.",
    2: "Ako začať so surebetmi a bonus huntingom s 200 – 300 €: kde začať, ako fungujú vstupné bonusy slovenských kancelárií a zásady pre začiatočníkov.",
    904: "Ako fungujú stávkové burzy (betting exchange): rozdiel medzi BACK a LAY, provízia burzy a prečo sa burzy hodia pri športových arbitrážach.",
    929: "Prečo tipéri dlhodobo prehrávajú: ako kancelárie zarábajú na marži, analýza tipovania a simulácia podhodnotených kurzov v číslach.",
    1126: "Koľko peňazí potrebuješ na surebety? Ja som začínal s 250 €. Ako zhodnocovať kapitál dlhodobo, aké komplikácie nastanú a ako ich riešiť.",
    1281: "Slovenské a zahraničné stávkové kancelárie, v ktorých podávam surebety, ktorým sa radšej vyhnúť a na čo myslieť pri výbere kancelárie.",
    1463: "Krypto stávkové kancelárie: výhody a nevýhody stávkovania s kryptomenami, ako začať a prehľad známych kancelárií ako Cloudbet či Stake.",
    699: "Stránky a nástroje, ktoré pri surebetoch používam: softvér na arbitráže, kurzy a štatistiky, burzy, sharp kancelárie, brokeri a e-peňaženky.",
    655: "Kontakt na autora blogu surebety.blog – e-mail, Facebook, Instagram, X a Telegram. Ozvi sa, ak chceš začať so surebetmi alebo sa poradiť.",
    438: "Ukážky surebetov z praxe – video stávky medzi Sbobet a 188bet a príklady arbitráží so ziskom od 3 do 16 %.",
    1436: "Bezplatná surebet kalkulačka: zistí, či ide o arbitráž, rozloží vklady na rovnaký zisk, počíta s províziou burzy a zaokrúhľuje vklady.",
    1523: "Value bet kalkulačka „Podať?“: z kurzov soft a sharp kancelárie zistí, či má stávka hodnotu a koľko na ňu podať. Pohodlne aj na mobile.",
    1524: "Blackjack tréner zadarmo: ku každej ruke ukáže optimálne rozhodnutie podľa pravidiel a balíčkov a pomôže natrénovať počítanie kariet.",
    1776: "Simulátor podhodnotených a nadhodnotených kurzov: nastav šancu, kurz a počet stávok a uvidíš, čo to dlhodobo spraví s tvojím bankom.",
    1553: "Blackjack na jednom mieste: pravidlá a základná stratégia, online blackjack a plnenie kasínových bonusov, počítanie kariet a tréner zadarmo.",
    1672: "Tipsport Pyramída: ako súťaž s desiatimi kolami funguje, akú stratégiu používame, aká je reálna šanca na hlavnú cenu a nástroje, ktoré pomôžu.",
    1636: "Zodpovedné stávkovanie: obsah len pre 18+, riziká stávkovania, zásady, kde hľadať pomoc a ako fungujú partnerské (affiliate) odkazy na tomto webe.",
    1028: "Sportarbitrage (Surebets) einfach erklärt – sicheres Wetten und Geld verdienen ohne Tippen, aus eigener Erfahrung.",
    1501: "Prehľad betting brokerov (BetInAsia, Sportmarket, VOdds), sharp kancelárií a toho, čo sa zmenilo na slovenskom stávkovom trhu.",
}
NOINDEX = {1256, 1004, 274}  # prázdne/staré stránky (galéria bez obsahu, video, anketa) – Google ich nemá indexovať
LANG = {1028: "de"}
EXCLUDE = {1028}  # na novom webe sa negenerujú (nemecká verzia úvodu – ostáva vo WordPresse na neskôr), adresa → úvod
AUTHOR = {"@type": "Person", "name": "Jan", "url": DOMAIN + "/"}


# ---------------------------------------------------------------- data

def fetch_all(kind):
    import requests
    items, page = [], 1
    while True:
        r = requests.get(f"{API}/{kind}", params={"per_page": 100, "page": page}, timeout=60)
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        batch = r.json()
        items += batch
        if len(batch) < 100:
            break
        page += 1
    print(f"  {kind}: {len(items)}")
    return items


def load(fixtures):
    if fixtures:
        d = Path(fixtures)
        return {k: json.loads((d / f"{k}.json").read_text()) for k in ("pages", "posts", "categories")}
    print("Sťahujem obsah z WordPress.com …")
    return {k: fetch_all(k) for k in ("pages", "posts", "categories")}


def text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).replace("\xa0", " ").strip()


def path_of(link):
    p = urlparse(link).path or "/"
    return p if p.endswith("/") else p + "/"


def url(p):
    return BASE + p


def sk_date(iso):
    d = datetime.datetime.fromisoformat(iso[:19])
    return f"{d.day}. {d.month}. {d.year}"


def iso(s):
    """Dátum z WordPressu (miestny čas) -> ISO 8601 s časovou zónou Bratislavy."""
    import zoneinfo
    d = datetime.datetime.fromisoformat(s[:19]).replace(tzinfo=zoneinfo.ZoneInfo("Europe/Bratislava"))
    return d.isoformat()


# ---------------------------------------------------------------- content clean-up

UPLOAD_RE = re.compile(r"^https?://(?:i\d\.wp\.com/)?(?:surebety\.wordpress\.com|surebety\.blog|surebety\.files\.wordpress\.com)(?:/wp-content/uploads)?/(\d{4}/\d{2}/[^?#]+)")
IMAGES = {}  # lokálna cesta -> cesta v uploads (napr. 2026/11/obrazok.png)
LOCAL_IMAGES = os.environ.get("LOCAL_IMAGES", "1") == "1"


def local_img(u):
    """Obrázok z WordPressu -> lokálna kópia na našom webe (stiahne sa pri zostavení)."""
    if not LOCAL_IMAGES or not u:
        return u
    m = UPLOAD_RE.match(u)
    if not m:
        return u
    rel = "/wp-content/uploads/" + m.group(1)
    # zdroj sa hľadá pri sťahovaní (download_images) – surebety.files.wordpress.com po presmerovaní
    # domény vedie na náš nový web, takže nové obrázky by tam ešte neboli
    IMAGES.setdefault(rel, m.group(1))
    return url(rel)


LINK_RE = re.compile(r"^https?://(www\.)?(surebety\.blog|surebety\.wordpress\.com)(?=/|$)")


def rewrite_links(soup):
    for img in soup.find_all("img"):
        if img.get("src"):
            img["src"] = local_img(img["src"])
        if LOCAL_IMAGES and img.get("src", "").startswith(BASE + "/wp-content/"):
            for k in ("srcset", "sizes", "data-orig-file", "data-medium-file", "data-large-file", "data-permalink"):
                img.attrs.pop(k, None)
        if not img.get("loading"):
            img["loading"] = "lazy"
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if "/wp-content/uploads/" in h:
            a["href"] = local_img(h)
            continue
        if LINK_RE.match(h):
            p = LINK_RE.sub("", h) or "/"
            m = re.match(r"^/?\?(p|page_id)=(\d+)", p)
            if m and SITE:  # krátke odkazy ?p=123 → skutočná adresa
                it = SITE.posts.get(int(m.group(2))) or SITE.pages.get(int(m.group(2)))
                if it:
                    p = path_of(it["link"])
            a["href"] = url(p)
    for tag in soup.select(".sharedaddy, .jp-relatedposts, .wpcnt, #jp-post-flair"):
        tag.decompose()


def add_heading_ids(soup):
    toc, used = [], set()
    for h in soup.find_all("h2"):
        t = h.get_text(" ", strip=True)
        if not t:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", strip_accents(t.lower())).strip("-")[:60] or "sekcia"
        base, i = slug, 2
        while slug in used:
            slug, i = f"{base}-{i}", i + 1
        used.add(slug)
        h["id"] = slug
        toc.append((slug, t))
    return toc


def strip_accents(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def embed_tools(soup):
    """Odsek s odkazom na nástroj z INLINE_TOOLS nahradí priamo vloženým nástrojom."""
    for a in soup.select("p a[href]"):
        name = INLINE_TOOLS.get(a["href"].split("?")[0].rstrip("/") + "/")
        if not name:
            continue
        src = a["href"].split("?")[0].rstrip("/") + "/?theme=terminal"
        a.find_parent("p").replace_with(BeautifulSoup(
            f'<div class="tool-frame"><iframe src="{src}" title="{name}" loading="lazy"></iframe></div>'
            f'<div class="tool-open"><a href="{src}" target="_blank" rel="noopener">Otvoriť na celú obrazovku ↗</a></div>',
            "html.parser"))


def clean(content, front=False):
    soup = BeautifulSoup(content or "", "html.parser")
    rewrite_links(soup)
    if front:  # úvod: rozcestník a najnovšie články kreslí šablóna sama
        for g in soup.select("div.wp-block-group"):
            h = g.find(["h2", "h3"])
            if h and h.get_text(strip=True) in ("Začni tu", "Najnovšie články"):
                g.decompose()
        for hr in soup.select("hr"):  # pätičku 18+ máme v šablóne
            nxt = hr.find_next_sibling()
            if nxt and "18+" in nxt.get_text():
                nxt.decompose(); hr.decompose()
    embed_tools(soup)
    toc = add_heading_ids(soup)
    return str(soup), toc


# ---------------------------------------------------------------- templates

def esc(s):
    return html.escape(s, quote=True)


def shorten(s, n=158):
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0].rstrip(",;:–-")
    return cut + "…"


def describe(it, fallback=""):
    if it["id"] in DESCRIPTIONS:
        return DESCRIPTIONS[it["id"]]
    d = text(it.get("excerpt", {}).get("rendered", "")) or text(it["content"]["rendered"])
    d = re.sub(r"\s*(\[…\]|\[&hellip;\]|Continue reading.*)$", "", d)
    return shorten(d) or fallback


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": DOMAIN + p} for i, (n, p) in enumerate(items, 1)]}


def layout(*, title, desc, path, body, current=None, og_image=None, og_type="website",
           ld=(), noindex=False, lang="sk", published=None, modified=None):
    canon = DOMAIN + path
    robots = '<meta name="robots" content="noindex, nofollow">' if TEST else (
        '<meta name="robots" content="noindex, follow">' if noindex else "")
    testbar = ('<div class="testbar">Skúšobná verzia nového webu – ostrý web je na '
               '<a href="https://surebety.blog/">surebety.blog</a></div>') if TEST else ""
    img = og_image or DOMAIN + OG_DEFAULT
    og = f'<meta property="og:image" content="{esc(img)}">'
    if not og_image:
        og += '\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
    og += f'\n<meta property="og:image:alt" content="{esc(title)}">'
    if published:
        og += f'\n<meta property="article:published_time" content="{published}">'
    if modified:
        og += f'\n<meta property="article:modified_time" content="{modified}">'
    locale = "de_DE" if lang == "de" else "sk_SK"
    lds = "\n".join(jsonld(x) for x in ld)
    # návštevnosť: GoatCounter (bez cookies), len na ostrom webe
    stats = "" if TEST else f'<script data-goatcounter="{GOATCOUNTER}" async src="//gc.zgo.at/count.js"></script>'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
{robots}
<meta property="og:site_name" content="Surebety.blog">
<meta property="og:locale" content="{locale}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="{og_type}">
{og}
<meta name="twitter:card" content="summary_large_image">
{'' if TEST else '<meta name="msvalidate.01" content="3274F8C8DAE6DD9F5750F9DAD8855132">'}
{lds}
<link rel="alternate" type="application/rss+xml" title="Surebety.blog" href="{url('/feed/')}">
<link rel="icon" href="{url('/assets/favicon.svg')}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{url('/assets/style.css')}?v={VER}">
</head>
<body>
<a class="skip" href="#obsah">Preskočiť na obsah</a>
{testbar}
{header(current)}
<main id="obsah">
{body}
</main>
{footer()}
<script src="{url('/assets/app.js')}?v={VER}" defer></script>
{stats}
</body>
</html>
"""


class Site:
    def __init__(self, data):
        self.pages = {p["id"]: p for p in data["pages"]}
        self.posts = {p["id"]: p for p in data["posts"]}
        self.cats = {c["id"]: c for c in data["categories"]}
        self.posts_sorted = sorted(data["posts"], key=lambda p: p["date"], reverse=True)

    def item(self, kind, id_):
        return (self.pages if kind == "page" else self.posts).get(id_)

    def href(self, kind, id_):
        it = self.item(kind, id_)
        return url(path_of(it["link"])) if it else None


SITE = None


def header(current):
    items = []
    for label, (kind, id_), subs in MENU:
        h = SITE.href(kind, id_)
        if not h:
            continue
        on = ' class="on"' if current == label else ""
        sub = ""
        links = [(SITE.href(k, i), t) for k, i, t in subs]
        links = [(h2, t) for h2, t in links if h2]
        if links:
            sub = '<ul class="sub">' + "".join(f'<li><a href="{h2}">{esc(t)}</a></li>' for h2, t in links) + "</ul>"
        items.append(f'<li{on}><a href="{h}">{esc(label)}</a>{sub}</li>')
    start = SITE.href("page", FRONT_PAGE) or url("/")
    return f"""<header class="site-header"><div class="wrap">
<a class="logo" href="{url('/')}"><i>%</i><span>surebety<b>.blog</b></span></a>
<ul class="nav">{''.join(items)}</ul>
<a class="btn header-cta" href="{start}#zacni-tu">Začni tu</a>
<button class="menu-btn" aria-label="Menu" aria-expanded="false"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
</div></header>"""


def footer():
    links = "".join(f'<a href="{SITE.href(k, i)}">{esc(t)}</a>' for k, i, t in FOOTER_MENU if SITE.href(k, i))
    resp = SITE.href("page", RESPONSIBLE) or "#"
    year = datetime.date.today().year
    return f"""<footer class="site-footer"><div class="wrap">
<a class="logo" href="{url('/')}"><i>%</i><span>surebety<b>.blog</b></span></a>
<nav>{links}</nav>
<div class="legal"><strong>18+ | Hraj zodpovedne.</strong> Stávkovanie je určené len pre osoby staršie ako 18 rokov a vždy so sebou nesie riziko straty peňazí. Niektoré odkazy na tomto webe sú partnerské (affiliate) – ak si cez ne otvoríte účet, môžem získať odmenu, vás to nestojí nič navyše. Viac v časti <a href="{resp}">Zodpovedné stávkovanie a partnerské odkazy</a>. © {year} surebety.blog</div>
</div></footer>"""


def icon(name):
    return (f'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#4ADE80" '
            f'stroke-width="1.8" aria-hidden="true">{ICONS[name]}</svg>')


def post_cat(p):
    for cid in p.get("categories", []):
        c = SITE.cats.get(cid)
        if c and c.get("slug") != "uncategorized":
            return c
    return None


def card(p, excerpt=False):
    img = local_img(p.get("jetpack_featured_media_url") or "")
    cat = post_cat(p)
    catname = text(cat["name"]) if cat else "Článok"
    style = f' style="background-image:url(\'{esc(img)}\')"' if img else ""
    ph = "" if img else f"<em>{esc(catname)}</em>"
    ex = f"<p>{esc(text(p['excerpt']['rendered'])[:150])}…</p>" if excerpt and text(p["excerpt"]["rendered"]) else ""
    return (f'<a class="card" href="{url(path_of(p["link"]))}"><div class="thumb"{style}>{ph}</div>'
            f'<div class="meta">{esc(catname)} · {sk_date(p["date"])}</div>'
            f'<strong>{p["title"]["rendered"]}</strong>{ex}</a>')


def render_home():
    page = SITE.pages[FRONT_PAGE]
    content, _ = clean(page["content"]["rendered"], front=True)
    steps = []
    for n, (k, i, t, d) in enumerate(START_HERE, 1):
        h = SITE.href(k, i)
        if h:
            steps.append(f'<a class="step" href="{h}"><span class="n">{n:02d}</span><strong>{esc(t)}</strong><span>{esc(d)}</span></a>')
    tools = [(1436, "calc", "Surebet kalkulačka", "Zadaj kurzy, uvidíš vklady a zisk."),
             (1523, "trend", "Value bet kalkulačka „Podať?“", "Oplatí sa stávka? Odpoveď za sekundu."),
             (1524, "cards", "Blackjack tréner", "Natrénuj základnú stratégiu.")]
    tools_html = "".join(
        f'<div class="tool">{icon(ic)}<strong>{esc(t)}</strong><p>{esc(d)}</p><a href="{SITE.href("page", pid)}">Otvoriť →</a></div>'
        for pid, ic, t, d in tools if SITE.href("page", pid))
    latest = "".join(card(p) for p in SITE.posts_sorted[:3])
    social = "".join(f'<a class="btn-ghost" href="{u}" target="_blank" rel="noopener">{t}</a>' for t, u in SOCIAL[:2])
    body = f"""
<section class="wrap hero">
<div class="hero-text">
<div class="eyebrow">ŠPORTOVÉ ARBITRÁŽE · VALUE BETTING · BONUS HUNTING</div>
<h1>Kancelárie hrajú proti sebe.<br><span>Ty berieš rozdiel.</span></h1>
<p>Blog o stávkovaní bez tipovania. Začínal som s 250 € a všetko, čo som sa odvtedy naučil o surebetoch, brokeroch a bonusoch, je tu – po slovensky a zadarmo.</p>
<div class="actions"><a class="btn" href="#zacni-tu">Začni tu – 6 krokov</a><a class="btn-ghost" href="{SITE.href('page', 1436) or '#'}">Surebet kalkulačka</a></div>
</div>
<div class="ticket" data-calc>
<div class="ticket-top"><span>VYSKÚŠAJ SI SUREBET</span><span class="live">● PREPÍŠ KURZY</span></div>
<div class="ticket-title">Tenis · Hráč A vs. Hráč B</div>
<div class="legs">
<div class="leg"><label for="o1">Kancelária 1 · A vyhrá</label><input id="o1" name="o1" inputmode="decimal" value="2.08"><div class="stake" data-s1></div></div>
<div class="leg"><label for="o2">Kancelária 2 · B vyhrá</label><input id="o2" name="o2" inputmode="decimal" value="2.02"><div class="stake" data-s2></div></div>
</div>
<div class="ticket-sum"><span data-pay></span><strong data-pct></strong></div>
<div class="ticket-note">Ilustračný príklad. Keď je výsledok kladný, zisk máš istý bez ohľadu na to, kto vyhrá.</div>
</div>
</section>

<section class="wrap sec" id="zacni-tu" style="scroll-margin-top:90px">
<div class="sec-head"><h2>Začni tu</h2><span>Odporúčané poradie čítania pre začiatočníkov</span></div>
<div class="grid3">{''.join(steps)}</div>
</section>

<section class="band"><div class="wrap"><h2>Nástroje zadarmo</h2><div class="grid3">{tools_html}</div></div></section>

<section class="wrap sec">
<div class="sec-head"><h2>Najnovšie články</h2><a href="{SITE.href('page', POSTS_PAGE) or '#'}">Všetky články →</a></div>
<div class="grid3">{latest}</div>
</section>

<section class="home-content"><div class="content">
<div class="label">O SUREBETOCH</div>
{content}
</div></section>

<section class="wrap sec">
<div class="community">
<div><h2>Spolu sa to robí ľahšie</h2><p>Stránka vznikla pre mojich priateľov. Ak chceš začať, poradiť sa alebo spojiť sily, ozvi sa – komunitu práve budujeme.</p></div>
<div class="actions"><a class="btn" href="mailto:{EMAIL}">Napíš mi</a>{social}<span class="soon">Discord – čoskoro</span></div>
</div>
</section>"""
    desc = "Športové arbitráže (surebety), value betting, betting brokeri a bonus hunting – po slovensky, z vlastnej skúsenosti."
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": "Surebety.blog", "url": DOMAIN + "/",
           "inLanguage": "sk", "description": desc, "author": AUTHOR},
          {"@context": "https://schema.org", "@type": "Person", "name": "Jan", "url": DOMAIN + "/",
           "email": "mailto:" + EMAIL, "sameAs": [u for _, u in SOCIAL]}]
    return layout(title="Surebety.blog – športové arbitráže a stávkovanie bez tipovania",
                  desc=desc, path="/", body=body, ld=ld)


def section_for(kind, id_):
    for label, (k, i), subs in MENU:
        if (k, i) == (kind, id_) or any((sk, si) == (kind, id_) for sk, si, _ in subs):
            return label, SITE.href(k, i)
    return None, None


def render_page(p):
    content, toc = clean(p["content"]["rendered"])
    title = p["title"]["rendered"]
    label, sec_href = section_for("page", p["id"])
    crumbs = f'<a href="{url("/")}">Úvod</a> / '
    if label and sec_href and sec_href != url(path_of(p["link"])):
        crumbs += f'<a href="{sec_href}">{esc(label)}</a> / '
    crumbs += f'<span>{esc(text(title))}</span>'
    tool = ""
    if p["id"] in TOOLS:
        t = TOOLS[p["id"]]
        tool = (f'<div class="tool-frame"><iframe src="{t}" title="{esc(text(title))}" loading="lazy"></iframe></div>'
                f'<div class="tool-open"><a href="{t}" target="_blank" rel="noopener">Otvoriť na celú obrazovku ↗</a></div>')
    aside = ""
    if len(toc) >= 3:
        aside = '<aside><div class="box"><h4>NA TEJTO STRÁNKE</h4><div class="toc">' + \
            "".join(f'<a href="#{s}">{esc(t)}</a>' for s, t in toc) + "</div></div></aside>"
    cls = "layout" if aside else "layout single"
    body = f"""<div class="wrap page-top"><div class="crumbs">{crumbs}</div><h1>{title}</h1></div>
<div class="wrap {cls}"><div class="content">{tool}{content}</div>{aside}</div>"""
    path = path_of(p["link"])
    trail = [("Úvod", "/")]
    if label and sec_href and sec_href != url(path):
        trail.append((label, sec_href[len(BASE):]))
    trail.append((text(title), path))
    return layout(title=f"{text(title)} – surebety.blog", desc=describe(p, text(title)), path=path,
                  body=body, current=label, ld=[crumbs_ld(trail)], noindex=p["id"] in NOINDEX,
                  lang=LANG.get(p["id"], "sk"))


def render_post(p):
    content, toc = clean(p["content"]["rendered"])
    title = p["title"]["rendered"]
    cat = post_cat(p)
    label, _ = section_for("post", p["id"])
    crumbs = f'<a href="{url("/")}">Úvod</a> / <a href="{SITE.href("page", POSTS_PAGE) or "#"}">Články</a> / <span>{esc(text(title)[:40])}{"…" if len(text(title)) > 40 else ""}</span>'
    tag = f'<a class="tag" href="{url("/category/" + cat["slug"] + "/")}">{esc(text(cat["name"]))}</a>' if cat else ""
    toc_box = ""
    if toc:
        toc_box = '<div class="box"><h4>V ČLÁNKU</h4><div class="toc">' + \
            "".join(f'<a href="#{s}">{esc(t)}</a>' for s, t in toc) + "</div></div>"
    calc = SITE.href("page", 1436)
    tool_box = (f'<div class="box"><strong>Surebet kalkulačka</strong><p>Počíta aj s províziou burzy a zaokrúhľuje vklady.</p>'
                f'<a class="btn-ghost" href="{calc}">Otvoriť kalkulačku</a></div>') if calc else ""
    img = p.get("jetpack_featured_media_url") or None
    if img and LOCAL_IMAGES and UPLOAD_RE.match(img):
        local_img(img)
        img = DOMAIN + "/wp-content/uploads/" + UPLOAD_RE.match(img).group(1)
    body = f"""<div class="wrap page-top"><div class="crumbs">{crumbs}</div><h1>{title}</h1>
<div class="byline"><span class="avatar">J</span><span>Jan · {sk_date(p['date'])}</span>{tag}</div></div>
<div class="wrap layout"><article class="content">{content}</article><aside>{toc_box}{tool_box}</aside></div>"""
    path = path_of(p["link"])
    desc = describe(p, text(title))
    pub, mod = iso(p["date"]), iso(p.get("modified") or p["date"])
    art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": text(title)[:110],
           "description": desc, "datePublished": pub, "dateModified": mod, "inLanguage": "sk",
           "author": AUTHOR, "publisher": AUTHOR, "mainEntityOfPage": DOMAIN + path,
           "image": img or DOMAIN + OG_DEFAULT}
    if cat:
        art["articleSection"] = text(cat["name"])
    trail = [("Úvod", "/"), ("Články", path_of(SITE.pages[POSTS_PAGE]["link"]) if POSTS_PAGE in SITE.pages else "/clanky/"),
             (text(title), path)]
    return layout(title=f"{text(title)} – surebety.blog", desc=desc, path=path,
                  body=body, current=label or "Články", og_image=img, og_type="article",
                  ld=[art, crumbs_ld(trail)], noindex=p["id"] in NOINDEX, published=pub, modified=mod)


def render_list(title, intro, posts, path, current="Články"):
    cards = "".join(card(p, excerpt=True) for p in posts) or "<p>Zatiaľ tu nie sú žiadne články.</p>"
    body = f"""<div class="wrap page-top"><div class="crumbs"><a href="{url('/')}">Úvod</a> / <span>{esc(title)}</span></div><h1>{esc(title)}</h1>
<p style="color:var(--muted);margin:0 0 40px;max-width:640px">{esc(intro)}</p></div>
<div class="wrap sec"><div class="list">{cards}</div></div>"""
    return layout(title=f"{title} – surebety.blog", desc=intro, path=path, body=body, current=current,
                  ld=[crumbs_ld([("Úvod", "/"), (title, path)])])


def render_404():
    body = f"""<div class="wrap page-top" style="padding-bottom:120px"><div class="crumbs"><span>404</span></div>
<h1>Táto stránka neexistuje</h1><p style="color:var(--muted)">Možno sa presunula. Skús <a href="{url('/')}">úvodnú stránku</a> alebo <a href="{SITE.href('page', POSTS_PAGE) or url('/')}">všetky články</a>.</p></div>"""
    return layout(title="Stránka nenájdená – surebety.blog", desc="Stránka nenájdená", path="/404/", body=body, noindex=True)


# ---------------------------------------------------------------- build

def write(path, html_):
    f = OUT / path.lstrip("/") / "index.html" if path.endswith("/") else OUT / path.lstrip("/")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(html_, encoding="utf-8")


HTACCESS = """# surebety.blog – statický web (generuje build.py)
DirectoryIndex index.html index.xml
ErrorDocument 404 /404.html
Options -Indexes

<IfModule mod_rewrite.c>
RewriteEngine On
# http -> https
RewriteCond %{HTTPS} !=on
RewriteCond %{HTTP:X-Forwarded-Proto} !https
RewriteRule ^(.*)$ https://surebety.blog/$1 [R=301,L]
# www -> bez www
RewriteCond %{HTTP_HOST} ^www\\.surebety\\.blog$ [NC]
RewriteRule ^(.*)$ https://surebety.blog/$1 [R=301,L]
{shortlinks}
# ostatné ?p=123 -> úvod
RewriteCond %{QUERY_STRING} ^(p|page_id)=\\d+
RewriteRule ^$ /? [R=302,L]
</IfModule>

<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType text/css "access plus 1 year"
ExpiresByType application/javascript "access plus 1 year"
ExpiresByType image/png "access plus 1 month"
ExpiresByType image/jpeg "access plus 1 month"
ExpiresByType image/svg+xml "access plus 1 month"
ExpiresByType text/html "access plus 0 seconds"
</IfModule>
"""


def write_feed():
    items = []
    for p in SITE.posts_sorted[:20]:
        link = DOMAIN + path_of(p["link"])
        d = datetime.datetime.fromisoformat(p["date"][:19]).strftime("%a, %d %b %Y %H:%M:%S +0100")
        items.append(f"<item><title>{esc(text(p['title']['rendered']))}</title><link>{link}</link><guid>{link}</guid>"
                     f"<pubDate>{d}</pubDate><description>{esc(text(p['excerpt']['rendered']))}</description></item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Surebety.blog</title>'
            f"<link>{DOMAIN}/</link><description>Športové arbitráže a stávkovanie bez tipovania</description>"
            f"<language>sk</language>{''.join(items)}</channel></rss>\n")
    f = OUT / "feed" / "index.xml"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(feed, encoding="utf-8")


def download_images():
    import requests
    ok = bad = 0
    for rel, path in IMAGES.items():
        f = OUT / rel.lstrip("/")
        f.parent.mkdir(parents=True, exist_ok=True)
        # 1) priamo z WordPress.com (bez presmerovania na vlastnú doménu), 2) cez CDN Photon, 3) starý spôsob
        sources = [f"https://surebety.wordpress.com/wp-content/uploads/{path}",
                   f"https://i0.wp.com/surebety.wordpress.com/wp-content/uploads/{path}",
                   f"https://surebety.files.wordpress.com/{path}?w=1600"]
        err = None
        for src in sources:
            try:
                r = requests.get(src, timeout=60)
                r.raise_for_status()
                if not r.headers.get("content-type", "").startswith("image/"):
                    raise ValueError("nie je obrázok: " + r.headers.get("content-type", "?"))
                f.write_bytes(r.content)
                ok += 1
                err = None
                break
            except Exception as e:  # noqa: BLE001
                err = f"{src} ({e})"
        if err:
            bad += 1
            print(f"  ! obrázok sa nestiahol: {err}")
    print(f"  obrázky: {ok} stiahnutých, {bad} chýba")
    if bad:
        sys.exit("Niektoré obrázky sa nepodarilo stiahnuť – zostavenie zastavené.")


def main():
    global SITE
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures")
    args = ap.parse_args()
    data = load(args.fixtures)
    SITE = Site(data)
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    write("/", render_home())
    n = 1
    for p in SITE.pages.values():
        path = path_of(p["link"])
        if p["id"] == FRONT_PAGE or path == "/" or p["id"] in EXCLUDE:
            continue
        if p["id"] == POSTS_PAGE:
            write(path, render_list("Články", "Všetky články z blogu – od surebetov cez brokerov až po blackjack a Pyramídu.",
                                    SITE.posts_sorted, path))
        else:
            write(path, render_page(p))
        n += 1
    for p in SITE.posts_sorted:
        write(path_of(p["link"]), render_post(p))
        n += 1
    for c in SITE.cats.values():
        posts = [p for p in SITE.posts_sorted if c["id"] in p.get("categories", [])]
        if posts:
            path = f"/category/{c['slug']}/"
            write(path, render_list(text(c["name"]), f"Články v kategórii {text(c['name'])}.", posts, path))
            n += 1
    (OUT / "404.html").write_text(render_404(), encoding="utf-8")
    if IMAGES and not args.fixtures:
        download_images()
    write_feed()
    if not TEST:
        rules = "# stránky vyradené z nového webu -> úvod\n"
        for i in EXCLUDE:
            if i in SITE.pages:
                rules += f"RewriteRule ^{path_of(SITE.pages[i]['link']).strip('/')}/?$ / [R=301,L]\n"
        rules += "# staré krátke odkazy WordPressu ?p=ID -> skutočná adresa\n"
        for it in list(SITE.posts.values()) + list(SITE.pages.values()):
            key = "p" if it["id"] in SITE.posts else "(p|page_id)"
            rules += f"RewriteCond %{{QUERY_STRING}} ^{key}={it['id']}$\nRewriteRule ^$ {path_of(it['link'])}? [R=301,L]\n"
        (OUT / ".htaccess").write_text(HTACCESS.replace("{shortlinks}", rules.rstrip()))
        (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n")
        (OUT / "f593d1cdcc9cf48d7c52c9378fe6977e.txt").write_text("f593d1cdcc9cf48d7c52c9378fe6977e")  # kľúč IndexNow (indexnow.py)
    else:
        (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    entries, seen = [], set()
    for it in [SITE.pages.get(FRONT_PAGE)] + list(SITE.pages.values()) + SITE.posts_sorted:
        if not it or it["id"] in NOINDEX or it["id"] in EXCLUDE:
            continue
        u = "/" if it["id"] == FRONT_PAGE else path_of(it["link"])
        if u in seen:
            continue
        seen.add(u)
        d = it.get("modified") or it.get("date")
        lm = f"<lastmod>{iso(d)[:10]}</lastmod>" if d else ""
        entries.append(f"<url><loc>{DOMAIN}{u}</loc>{lm}</url>\n")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "".join(entries) + "</urlset>\n")
    print(f"Hotovo: {n} stránok v {OUT}/ (BASE_PATH='{BASE}', test={TEST})")


if __name__ == "__main__":
    sys.exit(main())

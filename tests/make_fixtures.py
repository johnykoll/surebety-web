"""Vytvorí umelé testovacie dáta v tvare WordPress REST API (na lokálny test build.py)."""
import json
from pathlib import Path

D = "https://surebety.blog"
pages = {
    1023: ("Surebety, bezpečné stávkovanie", "/", """
<p class="has-text-align-center"><em>Stránka vznikla na podnet mojich priateľov.</em></p>
<div class="wp-block-group has-border-color"><div class="wp-block-group__inner-container"><h2>Začni tu</h2><ol><li><a href="https://surebety.blog/sure-bet/">Čo je sure bet</a></li></ol></div></div>
<div class="wp-block-group"><div class="wp-block-group__inner-container"><h2>Najnovšie články</h2><ul class="wp-block-latest-posts"></ul></div></div>
<h2><strong>Online stávkovanie</strong></h2><p>Text o arbitrážach s <a href="https://surebety.blog/middle-arbitraze/">odkazom</a>.</p>
<figure class="wp-block-image"><img src="https://surebety.wordpress.com/wp-content/uploads/2012/02/images.jpg" alt=""></figure>
<blockquote class="wp-block-quote"><p>Citát</p><cite>Surebety.blog</cite></blockquote>
<div class="wp-block-buttons is-content-justification-center"><div class="wp-block-button"><a class="wp-block-button__link" href="https://www.betburger.com/?ref=2562">Vyskúšať BetBurger</a></div></div>
<hr class="wp-block-separator"/><p class="has-small-font-size"><strong>18+ | Hraj zodpovedne.</strong> pätička</p>"""),
    88: ("Sure bet", "/sure-bet/", "<p>Čo je sure bet.</p><h2>Princíp</h2><p>a</p><h2>Výpočet</h2><p>b</p><h2>Príklad</h2><p>c</p>"),
    326: ("Najčastejšie typy sure bet stávok", "/najcastejsie-typy-sure-bet-stavok/", "<p>x</p>"),
    436: ("Ako narábať so sure betom", "/ako-narabat/", "<p>x</p>"),
    373: ("Aké sú riziká sure betov?", "/ake-su-rizika-sure-betov/", "<p>x</p>"),
    534: ("Middle arbitráže", "/middle-arbitraze/", "<p>x</p>"),
    1126: ("Ako veľa peňazí", "/kolko-penazi/", "<p>x</p>"),
    929: ("Prečo tipéri prehrávajú", "/preco-tiperi/", "<p>x</p>"),
    1281: ("Stávkové kancelárie", "/stavkove-kancelarie/", "<p>x</p>"),
    1463: ("Krypto kancelárie", "/krypto/", "<p>x</p>"),
    904: ("Stávkové burzy", "/burzy/", "<p>x</p>"),
    2: ("Bonus Hunting", "/bonus-hunting/", "<p>x</p>"),
    1436: ("Surebet kalkulačka", "/surebet-kalkulacka/", "<p>Popis kalkulačky.</p>"),
    1523: ("Value bet kalkulačka", "/value-bet-kalkulacka/", "<p>x</p>"),
    1524: ("Blackjack tréner", "/blackjack-trener/", "<p>x</p>"),
    1553: ("Blackjack", "/blackjack/", "<p>x</p>"),
    1672: ("Tipsport Pyramída", "/pyramida/", "<p>x</p>"),
    1547: ("Články", "/clanky/", ""),
    699: ("Užitočné odkazy", "/uzitocne-odkazy/", "<p>x</p>"),
    438: ("Galéria", "/galeria/", "<p>x</p>"),
    655: ("Kontakt", "/kontakt-2/", "<p>x</p>"),
    1636: ("Zodpovedné stávkovanie", "/zodpovedne-stavkovanie/", "<p>x</p>"),
}
posts = {
    1601: ("BetBurger – moje skúsenosti", "/2026/11/07/betburger-skusenosti-softver-na-surebety/", "2026-11-07T17:17:17", [11190024],
           """<p>Úvod.</p><h2>Čo je BetBurger</h2><p>Text.</p><h2>Platená verzia a ceny</h2>
<figure class="wp-block-table"><table><thead><tr><th>Balík</th><th>Cena</th></tr></thead><tbody><tr><td>Prematch</td><td>79,99 €</td></tr></tbody></table><figcaption class="wp-element-caption">Stav 11/2026</figcaption></figure>"""),
    1666: ("Tipsport Pyramída – stratégia", "/2026/11/07/tipsport-pyramida-strategia-sanca/", "2026-11-07T18:15:36", [212361], "<p>x</p>"),
    1518: ("Blackjack: základná stratégia", "/2026/11/07/blackjack-zakladna-strategia/", "2026-11-07T16:26:41", [167095], "<p>x</p>"),
    1519: ("Online blackjack", "/2026/11/07/online-blackjack-bonusy/", "2026-11-07T16:26:45", [167095], "<p>x</p>"),
    1520: ("Počítanie kariet", "/2026/11/07/pocitanie-kariet-blackjack/", "2026-11-07T16:26:48", [167095], "<p>x</p>"),
}
cats = [{"id": 11190024, "name": "Sure betting", "slug": "sure-betting"},
        {"id": 167095, "name": "Blackjack", "slug": "blackjack"},
        {"id": 212361, "name": "Value betting", "slug": "value-betting"}]

out = Path(__file__).parent / "fixtures"
out.mkdir(exist_ok=True)
(out / "pages.json").write_text(json.dumps([
    {"id": i, "link": D + p, "title": {"rendered": t}, "content": {"rendered": c}, "excerpt": {"rendered": ""}}
    for i, (t, p, c) in pages.items()], ensure_ascii=False))
(out / "posts.json").write_text(json.dumps([
    {"id": i, "link": D + p, "date": d, "categories": cs, "title": {"rendered": t},
     "content": {"rendered": c}, "excerpt": {"rendered": "<p>Krátky popis článku.</p>"}, "jetpack_featured_media_url": ""}
    for i, (t, p, d, cs, c) in posts.items()], ensure_ascii=False))
(out / "categories.json").write_text(json.dumps(cats, ensure_ascii=False))
print("fixtures ok")

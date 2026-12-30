#!/usr/bin/env python3
"""Génère produits/<slug>/index.html, sitemap.xml et la partie statique d'index.html
depuis assets/data.json et seo.json. À relancer après chaque changement : python3 build.py"""
import html, json, os, re, shutil

URL = "https://maisonsiderale.com/"
esc = html.escape
DATA = json.load(open("assets/data.json", encoding="utf-8"))
SEO = json.load(open("seo.json", encoding="utf-8"))
SHOWN = [p for p in DATA if p["images"]]


def ld(obj):
    obj = {"@context": "https://schema.org", **obj}
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def clean(desc):
    desc = re.sub(r'\s(style|bgcolor|align)="[^"]*"', "", desc)
    desc = re.sub(r"</?(div|span)>|<br\s*/?>", "", desc)
    desc = re.sub(r"<(/?)h1>", r"<\1h2>", desc)
    return re.sub(r"<p>\s*</p>", "", desc).strip()


def head(title, meta, url, image):
    return f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(meta)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Maison Sidérale">
<meta property="og:locale" content="fr_CH">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(meta)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{URL}{image}">"""


def price(p):
    prices = {v["p"] for v in p["variants"] if v["a"]}
    return ("dès " if len(prices) > 1 else "") + "CHF " + p["price"]


def card(p):
    s = SEO.get(p["handle"])
    href = f"/produits/{s['slug']}/" if s else "/#" + p["handle"]
    return (f'<a class="card" href="{href}" data-h="{p["handle"]}">'
            f'<img src="/{p["images"][0]}" alt="{esc(p["title"])}" loading="lazy">'
            f'<div class="inf"><h3>{esc(p["title"])}</h3><div class="px">{price(p)}</div></div></a>')


def product_page(p, style, footer):
    s = SEO[p["handle"]]
    url = f"{URL}produits/{s['slug']}/"
    offers = {"@type": "Offer", "url": url, "priceCurrency": "CHF", "price": p["price"],
              "itemCondition": "https://schema.org/NewCondition",
              "availability": "https://schema.org/" + ("InStock" if any(v["a"] for v in p["variants"]) else "OutOfStock")}
    data = ld({"@graph": [
        {"@type": "Product", "name": p["title"], "description": s["meta"], "category": s["group"],
         "image": [URL + i for i in p["images"]], "offers": offers},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Maison Sidérale", "item": URL},
            {"@type": "ListItem", "position": 2, "name": p["title"]}]}]})
    also = [q for q in SHOWN if q is not p and SEO.get(q["handle"], {}).get("group") == s["group"]]
    if len(also) < 3:
        also += [q for q in SHOWN if q["handle"] in SEO and q is not p and q not in also][:3 - len(also)]
    thumbs = "".join(f'<img src="/{i}" alt="{esc(p["title"])}, vue {n}" loading="lazy">'
                     for n, i in enumerate(p["images"][1:5], 2))
    text = "".join(f"<p>{esc(t, quote=False)}</p>" for t in s["p"])
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{head(s["title"] + " | Maison Sidérale", s["meta"], url, p["images"][0])}
{style}
{data}
</head>
<body>
<header>
  <a class="brand" href="/">Maison <span>Sidérale</span></a>
  <nav><a href="/">Boutique</a><a href="https://wa.me/41782535452" target="_blank" rel="noopener">WhatsApp</a></nav>
</header>
<main class="page">
<nav class="fil"><a href="/">Boutique</a> · {esc(s["group"])}</nav>
<div class="det">
  <div class="gal"><img src="/{p["images"][0]}" alt="{esc(p["title"])}"><div class="vues">{thumbs}</div></div>
  <div>
    <h1>{esc(p["title"])}</h1>
    <div class="px">{price(p)}</div>
    <a class="btn" href="/#{p["handle"]}">Choisir et commander</a>
    <div class="note">Paiement par TWINT, PayPal ou carte. Livraison en Suisse 7 à 15 jours ouvrés. Retours acceptés sous 14 jours.</div>
    <div class="desc">{clean(p["desc"])}<h2>{esc(s["h"], quote=False)}</h2>{text}</div>
  </div>
</div>
<h2 class="tit">À voir aussi</h2>
<div class="grid">{"".join(map(card, also[:3]))}</div>
</main>
{footer}
</body>
</html>
"""


def between(text, name, new):
    pat = re.compile(rf"(<!-- {name} -->).*?(<!-- /{name} -->)", re.S)
    assert len(pat.findall(text)) == 1, f"repère {name} introuvable dans index.html"
    return pat.sub(lambda m: f"{m[1]}\n{new}\n{m[2]}", text)


def main():
    assert set(SEO) <= {p["handle"] for p in SHOWN}, "seo.json contient un produit absent du catalogue"
    slugs = [s["slug"] for s in SEO.values()]
    assert len(set(slugs)) == len(slugs), "slug en double"
    for s in SEO.values():
        assert len(s["title"]) <= 60 and len(s["meta"]) <= 160, "titre ou description trop long : " + s["slug"]

    index = open("index.html", encoding="utf-8").read()
    title = "Boutique ésotérique suisse : tarots, pendules, encens | Maison Sidérale"
    meta = ("Boutique ésotérique en ligne en Suisse : tarots, pendules, encens, pierres et nappes d'autel. "
            "Paiement par TWINT, PayPal ou carte.")
    store = ld({"@type": "OnlineStore", "@id": URL + "#boutique", "name": "Maison Sidérale", "url": URL,
                "description": meta, "email": "info@marcomedium.com", "telephone": "+41782535452",
                "areaServed": {"@type": "Country", "name": "CH"},
                "founder": {"@type": "Person", "name": "Marco Médium", "url": "https://marcomedium.com/"}})
    index = between(index, "seo", head(title, meta, URL, SHOWN[0]["images"][0]) + "\n" + store)
    index = between(index, "produits", "\n".join(map(card, SHOWN)))
    open("index.html", "w", encoding="utf-8").write(index)

    style = "\n".join(re.findall(r'<link (?:rel="preconnect"|href="https://fonts).*?>|<style>.*?</style>', index, re.S))
    footer = re.search(r"<footer>.*?</footer>", index, re.S)[0]
    # Même calcul d'année que sur l'accueil
    year = re.search(r"document\.getElementById\('cy'\).*?;", index)[0]
    footer += f"\n<script>{year}</script>"
    shutil.rmtree("produits", ignore_errors=True)
    for p in SHOWN:
        if p["handle"] in SEO:
            d = f"produits/{SEO[p['handle']]['slug']}"
            os.makedirs(d)
            open(d + "/index.html", "w", encoding="utf-8").write(product_page(p, style, footer))
    urls = [URL] + [f"{URL}produits/{s}/" for s in slugs]
    open("sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(len(SEO), "pages produits")


if __name__ == "__main__":
    main()

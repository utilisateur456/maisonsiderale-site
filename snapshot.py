#!/usr/bin/env python3
"""Snapshot du catalogue Shopify Maison Siderale vers le repo (avant fermeture Shopify).
Telecharge produits + images et genere assets/data.json. Lance par GitHub Actions."""
import json, os, re, urllib.request

SHOP = "https://asrjks-pp.myshopify.com"
OUT_IMG = "assets/img"
OUT_DATA = "assets/data.json"

# Mapping handle Shopify -> ID produit AliExpress (extrait de DSers le 07.08.2026)
ALI = {
    "tarot-rider-waite-dore": "1005003981875403",
    "diffuseur-parfum-voiture-talisman": "1005009093173393",
    "prisme-suncatcher-7-chakras": "1005007367249229",
    "30-sticks-high-grade-palo-santo-incense-white-sage-cedar-coffee-home-fragrance-natural-aromatherapy-suitable-for-yoga-meditation": "1005010089166400",
    "pierres-cristaux-naturels-vrac-100g": "1005007299260218",
    "bracelet-cuir-tresse-perles-bois": "1005008035580790",
    "beaded-bracelet-handmade-4-6-8mm-natural-stone-shiny-black-onyx-beads-bracelets-bangles-adjustable-size-obsidian-wrist-jewelry": "1005003424046030",
    "bracelet-onyx-protection": "32793358319",
    "transparent-robougie-aromatherapie-cire-soja": "1005010430227876",
    "tapis-tirage-velours": "1005007759689846",
    "pendule-pierre-naturelle": "1005008533587881",
    "pochette-velours-main-hamsa": "1005007878501063",
    "nappe-autel-croix-celtique": "1005008653551104",
    "pochette-velours-phases-lune": "1005009740055642",
    "pendule-7-chakras": "1005008777997541",
    "set-autel-pentagramme": "1005001774605178",
    "pochette-velours-divination": "1005011748486013",
}

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def download(url, path):
    if os.path.exists(path):
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())

def main():
    os.makedirs(OUT_IMG, exist_ok=True)
    data = fetch_json(SHOP + "/products.json?limit=250")
    products = []
    for p in data["products"]:
        handle = p["handle"]
        imgs = []
        for i, img in enumerate(p.get("images", []), 1):
            src = img["src"].split("?")[0]
            ext = os.path.splitext(src)[1] or ".webp"
            local = "%s/%s-%d%s" % (OUT_IMG, handle, i, ext)
            try:
                download(img["src"], local)
                imgs.append(local)
            except Exception as e:
                print("image KO", src, e)
        vimg = {}
        for idx, img in enumerate(p.get("images", [])):
            for vid in img.get("variant_ids", []):
                vimg[vid] = idx
        variants = [
            {"t": v["title"], "p": v["price"], "a": v["available"], "img": vimg.get(v["id"])}
            for v in p.get("variants", [])
        ]
        desc = p.get("body_html", "") or ""
        desc = re.sub(r'\sclass="[^"]*"', "", desc)
        products.append({
            "handle": handle,
            "title": p["title"],
            "desc": desc,
            "price": min((v["p"] for v in variants), key=float) if variants else "",
            "variants": variants,
            "images": imgs,
            "ali": ALI.get(handle, ""),
        })
        print("OK", handle, len(imgs), "images")
    with open(OUT_DATA, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=1)
    print("Total:", len(products), "produits")

if __name__ == "__main__":
    main()

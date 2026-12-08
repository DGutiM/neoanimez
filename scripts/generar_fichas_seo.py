"""Rebuild the fixed SEO pilot from the public catalogue (no network or account data)."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://www.neoanimez.com"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def load(root, name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def text(value):
    return escape(str(value), quote=True)


def page(path, title, description, body, style, image="/preview.png", structured=None):
    url = SITE + path
    image = SITE + image if image.startswith("/") else image
    data = json.dumps(structured, ensure_ascii=False).replace("<", r"\u003c") if structured else ""
    schema = f'<script type="application/ld+json">{data}</script>' if data else ""
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{text(title)} | NeoAnimeZ</title>
<meta name="description" content="{text(description)}"><link rel="canonical" href="{text(url)}">
<meta property="og:locale" content="es_ES"><meta property="og:type" content="website"><meta property="og:site_name" content="NeoAnimeZ">
<meta property="og:title" content="{text(title)}"><meta property="og:description" content="{text(description)}">
<meta property="og:url" content="{text(url)}"><meta property="og:image" content="{text(image)}">
<link rel="icon" href="/icon.png"><link rel="stylesheet" href="/assets/fichas.css?v={style}">{schema}
</head><body><header><div class="wrap bar"><a href="/" aria-label="NeoAnimeZ, inicio"><img src="/logo.png" alt="NeoAnimeZ" width="112" height="60"></a><a href="/anime/">Guías de anime</a></div></header>
<main class="wrap">{body}</main></body></html>
"""


def generate(root=ROOT):
    root = Path(root)
    pilot = load(root, "scripts/data/seo-piloto.json")
    catalog = {a["mal_id"]: a for a in load(root, "anime-lista.json")}
    relations = load(root, "anime-relations.json")["relations"]
    maps = load(root, "anime-timeline-index.json")["navigation"]
    style = hashlib.sha256((root / "assets/fichas.css").read_bytes()).hexdigest()[:10]
    routes = {key: f"/anime/{slug}/" for key, slug, _, _ in pilot}
    names = {key: name for key, _, name, _ in pilot}
    if (len(routes) != 30 or len(set(routes.values())) != len(pilot) or
            any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) for _, slug, _, _ in pilot)):
        raise ValueError("Selección SEO duplicada o ruta no válida")
    pages, directory = {}, []
    for key, _, name, lead in pilot:
        anime = catalog[key]
        fmt = "Película" if anime["type"] == "Movie" else "Serie de televisión"
        facets = [fmt, str(anime["year"])]
        if anime.get("episodes") and anime["type"] != "Movie":
            facets.append(f'{anime["episodes"]} episodios')
        facets.append({"Currently Airing":"En emisión", "Finished Airing":"Finalizado",
                       "Not yet aired":"Pendiente de estreno"}.get(anime.get("airing_status"), ""))
        facts = " · ".join(filter(None, facets))
        aliases = list(dict.fromkeys(t for t in (anime["title"], anime.get("title_english"),
            anime.get("title_japanese")) if t and t.casefold() != name.casefold()))
        img = anime["image"].replace("https://myanimelist.net/images/", "https://cdn.myanimelist.net/images/")
        if not img.startswith("https://"):
            raise ValueError(f"Carátula no válida: {key}")
        alias_line = " · ".join(f'<span lang="ja">{text(t)}</span>' if t == anime.get("title_japanese")
                                else text(t) for t in aliases)
        synopsis = "".join(f"<p>{text(p.strip())}</p>" for p in anime["description_es"].split("\n") if p.strip())
        links = []
        for relation, label in (("prequels","Antes"), ("sequels","Después")):
            for other in relations.get(str(key), {}).get(relation, []):
                entry = catalog[other]
                link = routes.get(other, f"/#anime-{other}")
                other_name = names.get(other) or entry.get("title_english") or entry["title"]
                detail = " · ".join(str(x) for x in (entry.get("type"), entry.get("year")) if x)
                links.append(f'<li><span>{label}</span><a href="{link}">{text(other_name)}</a> <small>{text(detail)}</small></li>')
        saga = '<section><h2>Continuidad de la saga</h2><ul class="routes">' + "".join(links) + '</ul></section>' if links else ""
        map_link = f'<a href="/?saga={key}">Mapa de la saga</a>' if str(key) in maps else ""
        path = routes[key]
        body = f"""<article><div class="intro"><img class="cover" src="{text(img)}" width="168" height="238" alt="Carátula de {text(name)}" referrerpolicy="no-referrer">
<div><p class="facts">{text(facts)}</p><h1>{text(name)}</h1><p class="aliases">{alias_line}</p></div></div>
<p class="lead">{text(lead)}</p><nav aria-label="Acciones de la ficha"><a class="action" href="/#anime-{key}">Abrir ficha interactiva</a>{map_link}</nav>
<section><h2>Sinopsis</h2>{synopsis}</section>{saga}</article>"""
        schema = {"@context":"https://schema.org", "@type":"WebPage", "url":SITE+path,
                  "name":name, "description":lead, "inLanguage":"es", "about":{
                      "@type":"CreativeWork", "name":name, "alternateName":aliases, "image":img}}
        pages[path] = page(path, name, lead, body, style, img, schema)
        directory.append(f'<li><a href="{path}">{text(name)}</a><small>{text(fmt)} · {anime["year"]}</small></li>')
    pages["/anime/"] = page("/anime/", "Guías de anime en español",
        "Sinopsis, episodios y conexiones entre temporadas de 30 de los animes más votados del catálogo de NeoAnimeZ.",
        '<h1>Guías de anime</h1><p class="lead">30 de los animes más votados del catálogo de NeoAnimeZ.</p>'
        + '<ol class="directory">' + "".join(directory) + '</ol>', style)
    for path, content in pages.items():
        target = root / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # Preserve the homepage's real modification date and any unrelated URLs.
    ET.register_namespace("", NS)
    tree = ET.parse(root / "sitemap.xml")
    existing = {loc.text: loc for loc in tree.findall(f".//{{{NS}}}loc")}
    if "https://neoanimez.com/" in existing:
        existing["https://neoanimez.com/"].text = SITE + "/"
    for path in ["/anime/", *routes.values()]:
        if SITE + path not in existing:
            node = ET.SubElement(tree.getroot(), f"{{{NS}}}url")
            ET.SubElement(node, f"{{{NS}}}loc").text = SITE + path
    tree.getroot().text = "\n  "
    for node in tree.getroot():
        node.text, node.tail = "\n    ", "\n  "
        for field in node:
            field.tail = "\n    "
        node[-1].tail = "\n  "
    tree.getroot()[-1].tail = "\n"
    (root / "sitemap.xml").write_bytes(ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True) + b"\n")


if __name__ == "__main__":
    generate()

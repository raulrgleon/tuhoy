#!/usr/bin/env python3
"""Publica o actualiza en Ghost las guías propias de content/guias/*.html.

Cada archivo empieza con un comentario de cabecera (title, slug, excerpt, meta_title,
meta_description, image_query) y sigue con el HTML de la guía. Si la guía ya existe (mismo slug)
se actualiza el texto y se conserva su foto, URL y fecha; si no, se crea con etiquetas Guías e
Inmigración y una foto libre de Wikimedia Commons. Nunca envía la guía por correo.

  python3 scripts/publish_guides.py --dry-run            # muestra qué haría y qué foto elegiría
  python3 scripts/publish_guides.py                      # publica o actualiza todas
  python3 scripts/publish_guides.py --only <slug>        # solo una
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import daily_edition as daily  # noqa: E402

GUIDES = ROOT / "content" / "guias"
TAGS = [{"name": "Guías"}, {"name": "Inmigración"}]


def parse(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: falta la cabecera")
    meta = {}
    for line in m.group(1).strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    for key in ("title", "slug", "excerpt", "meta_title", "meta_description", "image_query"):
        if not meta.get(key):
            raise ValueError(f"{path.name}: falta {key}")
    return meta, text[m.end():].strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()

    env = daily.load_env()
    ghost = daily.Ghost(env["GHOST_URL"], env["GHOST_ADMIN_API_KEY"])
    failed = 0
    for path in sorted(GUIDES.glob("*.html")):
        meta, body = parse(path)
        if args.only and meta["slug"] != args.only:
            continue
        code, resp = ghost.get(f"/posts/slug/{meta['slug']}/")
        existing = resp["posts"][0] if code == 200 else None
        fields = {
            "title": meta["title"],
            "html": body,
            "custom_excerpt": meta["excerpt"][:300],
            "meta_title": meta["meta_title"][:300],
            "meta_description": meta["meta_description"][:500],
            "og_title": meta["meta_title"][:300],
            "og_description": meta["meta_description"][:500],
            "tags": TAGS,
        }
        if existing:
            if args.dry_run:
                print(f"actualizaría {meta['slug']}")
                continue
            fields["updated_at"] = existing["updated_at"]
            c, r = ghost.put_json(f"/posts/{existing['id']}/?source=html", {"posts": [fields]})
            daily.log(f"guía actualizada {meta['slug']} -> {c}")
            failed += c >= 300
            continue

        picked = daily.commons_image(meta["image_query"])
        if not picked:
            daily.log(f"guía sin foto, no se publica: {meta['slug']}")
            failed += 1
            continue
        blob, filename, mime, caption = picked
        if args.dry_run:
            print(f"crearía {meta['slug']} con foto {filename} · {caption}")
            continue
        img = ghost.upload_image(blob, filename, mime)
        if not img:
            daily.log(f"guía: falló la subida de la foto de {meta['slug']}")
            failed += 1
            continue
        fields.update({
            "slug": meta["slug"],
            "status": "published",
            "feature_image": img,
            "feature_image_alt": meta["title"],
            "feature_image_caption": caption,
        })
        c, r = ghost.post_json("/posts/?source=html", {"posts": [fields]})
        daily.log(f"guía publicada {meta['slug']} -> {c} {r.get('posts', [{}])[0].get('url', r) if c < 300 else r}")
        failed += c >= 300
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

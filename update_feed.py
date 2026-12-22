#!/usr/bin/env python3
"""Оновлює data.js з товарного фіду Hotline.

Запуск:  python3 update_feed.py            (завантажує фід з сайту)
         python3 update_feed.py hotline.xml (бере локальний файл)

У data.js потрапляють лише товари зі статусом «В наявності».
Поставте скрипт у cron (наприклад, щогодини), щоб підбір завжди був актуальним.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED_URL = "https://wondertech.ua/components/com_jshopping/files/importexport/imaudexporthot/hotline.xml"
OUT = Path(__file__).with_name("data.js")


def load(src=None):
    if src:
        return Path(src).read_bytes()
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (feed-updater)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    root = ET.fromstring(load(sys.argv[1] if len(sys.argv) > 1 else None))
    cats = {}
    for c in root.find("categories"):
        cats[c.findtext("id")] = {"name": clean(c.findtext("name")), "parent": c.findtext("parentId")}

    items = []
    for it in root.find("items"):
        if "наявн" not in (it.findtext("stock") or "").lower():
            continue
        params = {p.get("name"): clean(p.text) for p in it.findall("param")}
        price = float(it.findtext("priceRUAH") or 0)
        if price <= 0:
            continue
        old = float(it.findtext("oldprice") or 0)
        cid = it.findtext("categoryId")
        items.append({
            "id": it.findtext("id"),
            "cat": int(cid),
            "catName": cats.get(cid, {}).get("name", ""),
            "vendor": clean(it.findtext("vendor")),
            "name": clean(it.findtext("name")),
            "desc": clean(it.findtext("description")),
            "url": clean(it.findtext("url")),
            "img": clean(it.findtext("image")),
            "price": round(price),
            "old": round(old) if old > price else 0,
            "color": params.get("Колір", ""),
            "guarantee": params.get("Гарантія", ""),
            "inst": any(p.get("type") == "installment" for p in it.findall("payment")),
        })

    if not items:
        sys.exit("Фід порожній або без товарів в наявності — data.js не змінено")

    data = {"date": clean(root.findtext("date")), "firm": clean(root.findtext("firmName")), "items": items}
    OUT.write_text("window.WT_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"OK: {len(items)} товарів в наявності → {OUT.name} (фід від {data['date']})")


if __name__ == "__main__":
    main()

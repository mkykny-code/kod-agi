"""Proje kaydını okur, doğrular ve kataloğa çevirir."""

import json
import re
from pathlib import Path

METIN_ALANLARI = ("ad", "repo", "aciklama", "dil", "durum")
DURUMLAR = ("aktif", "deneysel", "arsiv")
REPO_DESENI = re.compile(r"[A-Za-z0-9_-]+/[A-Za-z0-9._-]+")


def oku(yol):
    return json.loads(Path(yol).read_text(encoding="utf-8"))


def dogrula(projeler):
    """Bulunan hataların listesini döndürür. Boş liste kayıt geçerli demektir."""
    if not isinstance(projeler, list):
        return ["Kayıt bir liste olmalı"]

    hatalar = []
    gecerli = {}
    for sira, proje in enumerate(projeler, 1):
        if not isinstance(proje, dict):
            hatalar.append(f"{sira}. kayıt bir nesne olmalı")
            continue

        etiket = proje.get("ad") or f"{sira}. kayıt"
        eksik = [
            alan
            for alan in METIN_ALANLARI
            if not isinstance(proje.get(alan), str) or not proje[alan].strip()
        ]
        if eksik:
            hatalar.append(f"{etiket}: eksik veya hatalı alan: {', '.join(eksik)}")
            continue

        if proje["ad"] in gecerli:
            hatalar.append(f"{etiket}: bu ad birden fazla kullanılmış")
            continue
        if not REPO_DESENI.fullmatch(proje["repo"]):
            hatalar.append(f"{etiket}: repo 'sahip/ad' biçiminde olmalı")
        if proje["durum"] not in DURUMLAR:
            hatalar.append(f"{etiket}: durum şunlardan biri olmalı: {', '.join(DURUMLAR)}")

        bagimliliklar = proje.get("bagimliliklar", [])
        if not isinstance(bagimliliklar, list) or not all(
            isinstance(b, str) for b in bagimliliklar
        ):
            hatalar.append(f"{etiket}: bagimliliklar bir metin listesi olmalı")
            bagimliliklar = []
        gecerli[proje["ad"]] = bagimliliklar

    for ad, bagimliliklar in gecerli.items():
        for bagimlilik in bagimliliklar:
            if bagimlilik not in gecerli:
                hatalar.append(f"{ad}: ağda olmayan bağımlılık: {bagimlilik}")

    dongu = _dongu_bul(gecerli)
    if dongu:
        hatalar.append(f"Bağımlılık döngüsü: {' -> '.join(dongu)}")
    return hatalar


def _dongu_bul(graf):
    biten = set()

    def gez(ad, yol):
        if ad in yol:
            return yol[yol.index(ad):] + [ad]
        if ad in biten or ad not in graf:
            return None
        for sonraki in graf[ad]:
            dongu = gez(sonraki, yol + [ad])
            if dongu:
                return dongu
        biten.add(ad)
        return None

    for ad in graf:
        dongu = gez(ad, [])
        if dongu:
            return dongu
    return None


def _hucre(metin):
    return " ".join(metin.split()).replace("|", "\\|")


def katalog(projeler, dil=None):
    satirlar = [
        "# Proje kataloğu",
        "",
        "Bu dosya `projects.json` kaydından üretilir. Elle düzenleme.",
        "",
        "| Proje | Açıklama | Dil | Durum | Bağımlılıklar |",
        "| --- | --- | --- | --- | --- |",
    ]
    if dil is not None:
        projeler = [p for p in projeler if p["dil"].casefold() == dil.casefold()]
    for p in sorted(projeler, key=lambda p: p["ad"].casefold()):
        bagimliliklar = ", ".join(p.get("bagimliliklar", [])) or "yok"
        satirlar.append(
            f"| [{_hucre(p['ad'])}](https://github.com/{p['repo']}) "
            f"| {_hucre(p['aciklama'])} | {_hucre(p['dil'])} "
            f"| {p['durum']} | {_hucre(bagimliliklar)} |"
        )
    return "\n".join(satirlar) + "\n"

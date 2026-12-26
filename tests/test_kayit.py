import json

import pytest

from kodagi.__main__ import main
from kodagi.kayit import dogrula, katalog


def proje(ad="a", **degisen):
    return {
        "ad": ad,
        "repo": f"org/{ad}",
        "aciklama": "Deneme",
        "dil": "Python",
        "durum": "aktif",
        "bagimliliklar": [],
        **degisen,
    }


def test_gecerli_kayit():
    assert dogrula([proje("a"), proje("b", bagimliliklar=["a"])]) == []


@pytest.mark.parametrize(
    "projeler, beklenen",
    [
        ({}, "liste olmalı"),
        (["metin"], "nesne olmalı"),
        ([proje(dil="")], "eksik veya hatalı alan: dil"),
        ([proje(), proje()], "birden fazla"),
        ([proje(repo="https://github.com/org/a")], "sahip/ad"),
        ([proje(durum="bitti")], "durum"),
        ([proje(bagimliliklar="b")], "metin listesi"),
        ([proje(bagimliliklar=["yok"])], "ağda olmayan"),
        ([proje(bagimliliklar=["a"])], "a -> a"),
        (
            [proje("a", bagimliliklar=["b"]), proje("b", bagimliliklar=["a"])],
            "a -> b -> a",
        ),
    ],
)
def test_hatalar(projeler, beklenen):
    hatalar = dogrula(projeler)
    assert len(hatalar) == 1
    assert beklenen in hatalar[0]


def test_katalog_siralar_ve_kacirir():
    metin = katalog([proje("b"), proje("a", aciklama="x | y\nz")])
    assert metin.index("[a]") < metin.index("[b]")
    assert "x \\| y z" in metin


def test_komutlar(tmp_path):
    kayit, cikti = tmp_path / "p.json", tmp_path / "K.md"
    secenek = ["--kayit", str(kayit), "--cikti", str(cikti)]
    assert main(["dogrula", *secenek]) == 1

    kayit.write_text(json.dumps([proje()]), encoding="utf-8")
    assert main(["dogrula", *secenek]) == 0
    assert main(["kontrol", *secenek]) == 1
    assert main(["katalog", *secenek]) == 0
    assert main(["kontrol", *secenek]) == 0

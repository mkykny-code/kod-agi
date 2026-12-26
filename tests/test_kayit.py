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


def test_katalog_dil_filtresi():
    projeler = [
        proje("a", dil="Python"),
        proje("b", dil="JavaScript"),
        proje("c", dil="python"),
    ]
    metin = katalog(projeler, dil="Python")
    assert "[a]" in metin
    assert "[c]" in metin
    assert "[b]" not in metin


def test_katalog_dil_yoksa_tum_projeler():
    projeler = [proje("a", dil="Python"), proje("b", dil="JavaScript")]
    metin = katalog(projeler)
    assert "[a]" in metin
    assert "[b]" in metin


def test_katalog_dil_bulunamazsa_bos_tablo():
    projeler = [proje("a", dil="Python")]
    metin = katalog(projeler, dil="Java")
    assert "| Proje |" in metin
    assert "[a]" not in metin


def test_komutlar(tmp_path):
    kayit, cikti = tmp_path / "p.json", tmp_path / "K.md"
    secenek = ["--kayit", str(kayit), "--cikti", str(cikti)]
    assert main(["dogrula", *secenek]) == 1

    kayit.write_text(json.dumps([proje()]), encoding="utf-8")
    assert main(["dogrula", *secenek]) == 0
    assert main(["kontrol", *secenek]) == 1
    assert main(["katalog", *secenek]) == 0
    assert main(["kontrol", *secenek]) == 0


def test_dil_secenegi_sadece_katalog_ile(tmp_path):
    kayit, cikti = tmp_path / "p.json", tmp_path / "K.md"
    secenek = ["--kayit", str(kayit), "--cikti", str(cikti), "--dil", "Python"]
    kayit.write_text(json.dumps([proje()]), encoding="utf-8")

    assert main(["dogrula", *secenek]) == 1
    assert main(["kontrol", *secenek]) == 1
    assert main(["katalog", *secenek]) == 0

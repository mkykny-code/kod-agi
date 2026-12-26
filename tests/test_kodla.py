import base64
import json
import subprocess

import pytest

from kodagi import kodla
from kodagi.kodla import KodlamaHatasi, bloklari_uygula, izinli_yol
from kodagi.modeller import ModelHatasi, Saglayici


def blok(yol, ara, yeni):
    return f"DOSYA: {yol}\n<<<<<<< ARA\n{ara}=======\n{yeni}>>>>>>> DEGISTIR\n"


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("kurallar\n", encoding="utf-8")
    for komut in (
        ["init", "-q"],
        ["add", "-A"],
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "ilk"],
    ):
        subprocess.run(["git", *komut], cwd=tmp_path, check=True)
    return tmp_path


@pytest.fixture
def model(monkeypatch):
    """Sırayla verilen yanıtları döndürür, gelen istemleri kaydeder."""
    kayit = {"yanitlar": [], "istemler": []}

    def sahte(s, istem, ortam, bekleme, sure):
        assert ortam == {}
        kayit["istemler"].append(istem)
        yanit = kayit["yanitlar"].pop(0)
        if isinstance(yanit, Exception):
            raise yanit
        return yanit

    monkeypatch.setattr(kodla, "dene", sahte)
    return kayit


MODELLER = [Saglayici("bir", "http://x", "m"), Saglayici("iki", "http://x", "m")]


@pytest.mark.parametrize(
    "yol",
    [
        "../a.py",
        "/etc/passwd",
        "src/../../a",
        ".github/workflows/x.yml",
        "src/.gizli",
        "C:/a",
        "a\\b",
        "CLAUDE.md",
        "claude.md",
        "./CLAUDE.md",
        "pyproject.toml",
        "src//kodagi/kodla.py",
        "src/kodagi/incele.py",
        "src/kodagi/modeller.py",
        "conftest.py",
        "tests/conftest.py",
        "pytest.ini",
        "setup.cfg",
        "src",
        "",
    ],
)
def test_yasak_yollar(repo, yol):
    with pytest.raises(KodlamaHatasi):
        izinli_yol(yol, repo)


def test_sembolik_bag_yasak(repo):
    (repo / "bag").symlink_to(repo / "CLAUDE.md")
    (repo / "klasor").symlink_to(repo.parent)
    for yol in ("bag", "klasor/x.py"):
        with pytest.raises(KodlamaHatasi):
            izinli_yol(yol, repo)


def test_bloklar_uygulanir(repo):
    yanit = (
        "ÖZET: deneme\n"
        + blok("src/a.py", "x = 1\n", "x = 10\n")
        + blok("src/a.py", "y = 2\n", "")
        + blok("tests/yeni.py", "", "z = 3\n")
    )
    assert bloklari_uygula(yanit, repo) == {
        "src/a.py": "x = 10\n",
        "tests/yeni.py": "z = 3\n",
    }
    assert (repo / "src/a.py").read_text() == "x = 1\ny = 2\n"


@pytest.mark.parametrize(
    "yanit, beklenen",
    [
        ("yalnızca metin", "biçiminde değil"),
        (blok("src/a.py", "x = 1\n", "x = 2\n") + "DOSYA: b\n<<<<<<< ARA\n", "yarım"),
        (blok("src/a.py", "yok\n", "x\n"), "0 kez"),
        (blok("src/a.py", "", "x\n"), "zaten var"),
        (blok("src/b.py", "x\n", "y\n"), "src/b.py yok"),
        (blok("CLAUDE.md", "kurallar\n", "\n"), "korunuyor"),
    ],
)
def test_hatali_bloklar(repo, yanit, beklenen):
    with pytest.raises(KodlamaHatasi, match=beklenen):
        bloklari_uygula(yanit, repo)


def test_birden_cok_eslesme_reddedilir(repo):
    (repo / "src/a.py").write_text("x = 1\nx = 1\n")
    with pytest.raises(KodlamaHatasi, match="2 kez"):
        bloklari_uygula(blok("src/a.py", "x = 1\n", "x = 2\n"), repo)


def test_kaydedilmemis_is_silinmez(repo):
    (repo / "yeni.txt").write_text("önemli")
    with pytest.raises(RuntimeError):
        kodla.yaz("görev", repo, MODELLER, lambda kok: None)
    assert (repo / "yeni.txt").exists()


def test_hatadan_sonra_geri_bildirimle_yeniden_dener(repo, model):
    model["yanitlar"] = [
        "ÖZET: ilk\n" + blok("src/a.py", "x = 1\n", "x = 0\n"),
        ModelHatasi("sınır doldu"),
        "ÖZET: düzeltildi\n" + blok("src/a.py", "x = 1\n", "x = 5\n"),
    ]

    def test(kok):
        if "x = 5" not in (kok / "src/a.py").read_text():
            raise KodlamaHatasi("Testler geçmedi: x yanlış")

    sonuc = kodla.yaz("görev", repo, MODELLER, test)
    assert sonuc == {
        "durum": "tamam",
        "model": "bir",
        "mesaj": "düzeltildi",
        "dosyalar": {"src/a.py": "x = 5\ny = 2\n"},
    }
    assert "x yanlış" in model["istemler"][1]
    assert (repo / "src/a.py").read_text() == "x = 1\ny = 2\n"


def test_cozulemezse_dosya_donmez(repo, model):
    model["yanitlar"] = ["bozuk"] * kodla.DENEME_SAYISI
    sonuc = kodla.yaz("görev", repo, MODELLER, lambda kok: None)
    assert sonuc["durum"] == "basarisiz"
    assert "dosyalar" not in sonuc


def test_degisiklik_yoksa_kabul_edilmez(repo, model):
    ayni = blok("src/a.py", "x = 1\n", "x = 1\n")
    model["yanitlar"] = [ayni] * kodla.DENEME_SAYISI
    assert kodla.yaz("g", repo, MODELLER, lambda kok: None)["durum"] == "basarisiz"


def test_model_soru_sorabilir(repo, model):
    model["yanitlar"] = ["SORU: Hangi dosya?"]
    sonuc = kodla.yaz("görev", repo, MODELLER, lambda kok: None)
    assert (sonuc["durum"], sonuc["mesaj"]) == ("soru", "Hangi dosya?")


def test_testler_is_akisi_degiskenlerini_gormez(repo, monkeypatch):
    monkeypatch.setenv("GITHUB_OUTPUT", "/tmp/x")
    (repo / "tests").mkdir()
    (repo / "tests/test_o.py").write_text(
        "import os\ndef test_o():\n    assert 'GITHUB_OUTPUT' not in os.environ, 'SIZDI'\n"
    )
    # Bu repoda projects.json yok: testler geçse de "kodagi kontrol" başarısız olur.
    with pytest.raises(KodlamaHatasi) as hata:
        kodla.testleri_calistir(repo)
    assert "SIZDI" not in str(hata.value)
    assert "test_o" not in str(hata.value)


def _uygula(repo, tmp_path_factory, monkeypatch, sonuc):
    monkeypatch.chdir(repo)
    monkeypatch.setenv("REPO", "org/ag")
    monkeypatch.setenv("DAL", "ajan/issue-1-2")
    ham = base64.b64encode(json.dumps(sonuc).encode()).decode() if sonuc else ""
    monkeypatch.setenv("SONUC", ham)
    yorum = tmp_path_factory.mktemp("yorum") / "y.md"
    assert kodla.main(["uygula", str(yorum)]) == 0
    return yorum.read_text(encoding="utf-8")


def test_uygula_yazar_ve_baglanti_verir(repo, tmp_path_factory, monkeypatch, capsys):
    (repo / "tests").mkdir()
    (repo / "tests/test_a.py").write_text("")
    metin = _uygula(
        repo,
        tmp_path_factory,
        monkeypatch,
        {
            "durum": "tamam",
            "model": "bir",
            "mesaj": "@herkes bak",
            "dosyalar": {"src/a.py": "x = 9\n", "tests/test_a.py": "# boş\n"},
        },
    )
    assert capsys.readouterr().out == "tamam\n"
    assert (repo / "src/a.py").read_text() == "x = 9\n"
    assert "compare/main...ajan/issue-1-2?expand=1" in metin
    assert "Var olan test dosyaları da değişti: `tests/test_a.py`" in metin
    assert "@herkes" not in metin


def test_uygula_yolu_yeniden_denetler(repo, tmp_path_factory, monkeypatch):
    sonuc = {
        "durum": "tamam",
        "model": "bir",
        "mesaj": "",
        "dosyalar": {".github/workflows/x.yml": "kötü"},
    }
    with pytest.raises(KodlamaHatasi):
        _uygula(repo, tmp_path_factory, monkeypatch, sonuc)
    assert not (repo / ".github").exists()


def test_uygula_sonuc_yoksa_basarisiz_der(repo, tmp_path_factory, monkeypatch):
    metin = _uygula(repo, tmp_path_factory, monkeypatch, None)
    assert "Çözüm bulunamadı" in metin

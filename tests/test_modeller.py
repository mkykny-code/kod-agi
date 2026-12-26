import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from kodagi.modeller import (
    SAGLAYICILAR,
    ModelHatasi,
    Saglayici,
    hazir_olanlar,
    karsilastir,
    sor,
)


@pytest.fixture
def sunucu():
    """/iyi yanıt verir, /dolu 429 döndürür, /bozuk geçersiz JSON döndürür.

    /birkez ilk istekte 429 döndürür, sonra yanıt verir.
    """
    gelen = []

    class Isleyici(BaseHTTPRequestHandler):
        def do_POST(self):
            govde = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            gelen.append((self.path, self.headers["Authorization"], govde))
            ilk = [yol for yol, *_ in gelen].count(self.path) == 1
            dolu = self.path.startswith("/dolu") or (
                self.path.startswith("/birkez") and ilk
            )
            self.send_response(429 if dolu else 200)
            self.end_headers()
            if self.path.startswith("/bozuk"):
                self.wfile.write(b"<html>")
            else:
                yanit = {"choices": [{"message": {"content": "merhaba"}}]}
                self.wfile.write(json.dumps(yanit).encode())

        def log_message(self, *_):
            pass

    s = HTTPServer(("127.0.0.1", 0), Isleyici)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}", gelen
    s.shutdown()
    s.server_close()


ORTAM = {"A": "gizli-a", "B": "gizli-b", "C": "gizli-c"}


def test_sinir_dolunca_siradakine_gecer(sunucu):
    adres, gelen = sunucu
    liste = [
        Saglayici("bir", f"{adres}/dolu", "m1", "A"),
        Saglayici("iki", f"{adres}/bozuk", "m2", "B"),
        Saglayici("uc", f"{adres}/iyi", "m3", "C"),
    ]
    ad, metin, hatalar = sor("selam", ORTAM, liste)
    assert (ad, metin) == ("uc", "merhaba")
    assert hatalar == ["bir: sınır doldu (HTTP 429)", "iki: beklenmeyen yanıt"]
    yol, yetki, govde = gelen[-1]
    assert yol == "/iyi/chat/completions"
    assert yetki == "Bearer gizli-c"
    assert govde["model"] == "m3"


def test_karsilastir_hatayi_ayri_gosterir(sunucu):
    adres, _ = sunucu
    liste = [
        Saglayici("bir", f"{adres}/iyi", "m", "A"),
        Saglayici("iki", f"{adres}/dolu", "m", "B"),
    ]
    assert karsilastir("selam", ORTAM, liste, bekleme=0) == [
        ("bir", "merhaba"),
        ("iki", "[HATA] sınır doldu (HTTP 429)"),
    ]


def test_sinir_dolunca_bekleyip_bir_kez_daha_dener(sunucu, monkeypatch):
    adres, gelen = sunucu
    beklenen = []
    monkeypatch.setattr("kodagi.modeller.time.sleep", beklenen.append)
    liste = [
        Saglayici("bir", f"{adres}/birkez", "m", "A"),
        Saglayici("iki", f"{adres}/dolu", "m", "B"),
        Saglayici("uc", f"{adres}/bozuk", "m", "C"),
    ]
    assert karsilastir("selam", ORTAM, liste, bekleme=7) == [
        ("bir", "merhaba"),
        ("iki", "[HATA] sınır doldu (HTTP 429)"),
        ("uc", "[HATA] beklenmeyen yanıt"),
    ]
    assert beklenen == [7, 7]
    yollar = [yol.split("/")[1] for yol, *_ in gelen]
    assert sorted(yollar) == ["birkez", "birkez", "bozuk", "dolu", "dolu"]


def test_baglanti_hatasi():
    liste = [Saglayici("bir", "http://127.0.0.1:1", "m", "A")]
    with pytest.raises(ModelHatasi, match="bağlanılamadı"):
        sor("selam", ORTAM, liste)


def test_yalniz_ayarli_olanlar_hazir():
    def adlar(ortam):
        return [s.ad for s in hazir_olanlar(ortam)]

    anahtarsiz = ["ovhcloud", "ovhqwen", "ovhllama", "kilo"]
    assert adlar({}) == anahtarsiz
    assert adlar({"NVIDIA_API_KEY": "x", "CLOUDFLARE_API_TOKEN": "x"}) == [
        "nvidia",
        *anahtarsiz,
    ]
    assert adlar({"KODAGI_OLLAMA_MODEL": "x"}) == [*anahtarsiz, "ollama"]
    with pytest.raises(ModelHatasi, match="servis yok"):
        sor("selam", {}, [])


def test_model_degistirilebilir():
    nvidia = SAGLAYICILAR[0]
    assert nvidia.secili_model({"KODAGI_NVIDIA_MODEL": "yeni"}) == "yeni"

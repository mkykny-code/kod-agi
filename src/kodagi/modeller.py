"""Ücretsiz yapay zekâ servislerini tek arayüzde toplar.

Hepsi OpenAI uyumlu /chat/completions ucunu kullanır. Yalnızca anahtarı
tanımlı veya anahtar istemeyen servisler çağrılır. Bir servis hata verirse sıradaki denenir.
"""

import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass


@dataclass(frozen=True)
class Saglayici:
    ad: str
    adres: str
    model: str
    anahtar: str = ""  # anahtarın okunduğu ortam değişkeni
    hesap: str = ""  # adresteki {hesap} için ortam değişkeni
    not_: str = ""

    def hazir(self, ortam):
        if self.ad == "ollama":
            return bool(ortam.get("KODAGI_OLLAMA_MODEL"))
        return all(ortam.get(d) for d in (self.anahtar, self.hesap) if d)

    def secili_model(self, ortam):
        return ortam.get(f"KODAGI_{self.ad.upper()}_MODEL") or self.model


# Aralık 2026 itibarıyla kart istemeyen ücretsiz kullanım sunanlar.
# Modeller sık değişir: KODAGI_<AD>_MODEL ile başka model seçilebilir.
SAGLAYICILAR = (
    Saglayici(
        "nvidia",
        "https://integrate.api.nvidia.com/v1",
        "nvidia/nemotron-3-ultra-550b-a55b",
        "NVIDIA_API_KEY",
        not_="yalnızca deneme ve geliştirme için",
    ),
    Saglayici(
        "groq",
        "https://api.groq.com/openai/v1",
        "openai/gpt-oss-120b",
        "GROQ_API_KEY",
    ),
    Saglayici(
        "openrouter",
        "https://openrouter.ai/api/v1",
        "openrouter/free",
        "OPENROUTER_API_KEY",
        not_="veri kullanımı modeli sunan şirkete bağlı",
    ),
    Saglayici(
        "cloudflare",
        "https://api.cloudflare.com/client/v4/accounts/{hesap}/ai/v1",
        "@cf/openai/gpt-oss-120b",
        "CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_ACCOUNT_ID",
    ),
    Saglayici(
        "gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "gemini-flash-lite-latest",
        "GEMINI_API_KEY",
        not_="yazdıkların Google ürünlerini geliştirmekte kullanılabilir",
    ),
    Saglayici(
        "ovhcloud",
        "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "gpt-oss-120b",
        not_="anahtarsız, dakikada 2 istek",
    ),
    Saglayici(
        "ovhqwen",
        "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "Qwen3.5-397B-A17B",
        not_="anahtarsız, dakikada 2 istek",
    ),
    Saglayici(
        "ovhllama",
        "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
        "Meta-Llama-3_3-70B-Instruct",
        not_="anahtarsız, dakikada 2 istek",
    ),
    Saglayici(
        "kilo",
        "https://ai-gateway.kilo.ai/api/v1",
        "kilo-auto/free",
        not_="anahtarsız, saatte 200 istek, yazdıkların kaydedilebilir",
    ),
    Saglayici(
        "ollama",
        "http://localhost:11434/v1",
        "",
        not_="kendi bilgisayarında çalışır",
    ),
)


class ModelHatasi(Exception):
    def __init__(self, mesaj, sinir_doldu=False):
        super().__init__(mesaj)
        self.sinir_doldu = sinir_doldu


# Anahtarsız servislerin çoğu dakikalık sınır koyar.
SINIR_BEKLEMESI = 40  # saniye


def hazir_olanlar(ortam=None, saglayicilar=SAGLAYICILAR):
    ortam = os.environ if ortam is None else ortam
    return [s for s in saglayicilar if s.hazir(ortam)]


def cagir(saglayici, soru, ortam=None, sure=120):
    ortam = os.environ if ortam is None else ortam
    basliklar = {"Content-Type": "application/json", "User-Agent": "kodagi/0.1"}
    if saglayici.anahtar:
        basliklar["Authorization"] = f"Bearer {ortam[saglayici.anahtar]}"
    istek = urllib.request.Request(
        saglayici.adres.format(hesap=ortam.get(saglayici.hesap, ""))
        + "/chat/completions",
        data=json.dumps(
            {
                "model": saglayici.secili_model(ortam),
                "messages": [{"role": "user", "content": soru}],
            }
        ).encode(),
        headers=basliklar,
    )
    try:
        with urllib.request.urlopen(istek, timeout=sure) as yanit:
            metin = json.load(yanit)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as hata:
        neden = {
            401: "anahtar geçersiz",
            402: "ücretsiz kullanım kapalı",
            403: "erişim reddedildi",
            404: "model bulunamadı",
            429: "sınır doldu",
        }.get(hata.code, "servis hatası")
        raise ModelHatasi(
            f"{neden} (HTTP {hata.code})", sinir_doldu=hata.code == 429
        ) from None
    except OSError as hata:
        raise ModelHatasi(f"bağlanılamadı: {hata}") from None
    except (ValueError, KeyError, IndexError, TypeError):
        raise ModelHatasi("beklenmeyen yanıt") from None
    if not metin:
        raise ModelHatasi("boş yanıt")
    return metin


def dene(saglayici, soru, ortam=None, bekleme=SINIR_BEKLEMESI, sure=120):
    """Servisi çağırır, sınırı doluysa bekleyip bir kez daha dener."""
    try:
        return cagir(saglayici, soru, ortam, sure)
    except ModelHatasi as hata:
        if not hata.sinir_doldu:
            raise
    time.sleep(bekleme)
    return cagir(saglayici, soru, ortam, sure)


def sor(soru, ortam=None, saglayicilar=SAGLAYICILAR):
    """İlk başarılı yanıtı döndürür: (servis adı, metin, önceki hatalar)."""
    hatalar = []
    for s in hazir_olanlar(ortam, saglayicilar):
        try:
            return s.ad, cagir(s, soru, ortam), hatalar
        except ModelHatasi as hata:
            hatalar.append(f"{s.ad}: {hata}")
    raise ModelHatasi("; ".join(hatalar) or "kullanılabilir servis yok")


def karsilastir(
    soru, ortam=None, saglayicilar=SAGLAYICILAR, bekleme=SINIR_BEKLEMESI
):
    """Aynı soruyu hazır olan bütün servislere aynı anda sorar.

    Sınırı dolan servis, bekleme süresinden sonra bir kez daha denenir.
    """
    hazir = hazir_olanlar(ortam, saglayicilar)
    if not hazir:
        raise ModelHatasi("kullanılabilir servis yok")

    def tek(s):
        try:
            return s.ad, dene(s, soru, ortam, bekleme)
        except ModelHatasi as hata:
            return s.ad, f"[HATA] {hata}"

    with ThreadPoolExecutor(len(hazir)) as havuz:
        return list(havuz.map(tek, hazir))


def main(argv):
    """python -m kodagi.modeller durum | sor "..." | karsilastir "..." """
    import argparse
    import sys

    a = argparse.ArgumentParser(prog="python -m kodagi.modeller")
    a.add_argument("komut", choices=("durum", "sor", "karsilastir"))
    a.add_argument("soru", nargs="?")
    secenek = a.parse_args(argv)

    if secenek.komut == "durum":
        for s in SAGLAYICILAR:
            isaret = "hazır" if s.hazir(os.environ) else "ayar yok"
            print(f"{s.ad:<11} {isaret:<12} {s.not_}".rstrip())
        return 0
    if not secenek.soru:
        a.error("soru gerekli")
    try:
        if secenek.komut == "sor":
            ad, metin, hatalar = sor(secenek.soru)
            for hata in hatalar:
                print(hata, file=sys.stderr)
            print(f"[{ad}]\n{metin}")
        else:
            sonuclar = karsilastir(secenek.soru)
            for ad, metin in sonuclar:
                print(f"=== {ad} ===\n{metin}\n")
            if all(metin.startswith("[HATA]") for _, metin in sonuclar):
                return 1
    except ModelHatasi as hata:
        print(f"Yanıt alınamadı: {hata}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))

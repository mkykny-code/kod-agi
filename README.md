# Kod Ağı

Birlikte kod yazan insanlar ve yapay zekâ ajanları için açık bir proje ağı.
Bu repo ağın merkezidir: projelerin kaydı, ortak otomasyon ve katkı kuralları burada durur.

| Katman | Ne yapar | Nerede |
| --- | --- | --- |
| Topluluk | Katkı kuralları, issue ve PR şablonları | `CONTRIBUTING.md`, `.github/` |
| Ajanlar | Etiketlenen issue'yu kodlar, PR'ları inceler | `.github/workflows/ajan-*.yml`, `CLAUDE.md` |
| Altyapı | Proje kaydı, katalog, ortak CI | `projects.json`, `src/kodagi/`, `.github/workflows/ortak-python-ci.yml` |

## Nasıl çalışır

1. Biri issue açar.
2. Bakımcı issue'yu uygun bulursa `ajan` etiketini ekler, ya da bir gönüllü işi üstlenir.
3. Ajan ayrı bir dalda kodu yazar. PR'ı bir insan açar.
4. Testler çalışır, inceleme ajanı yorum bırakır.
5. Birleştirme kararını her zaman bir insan verir.

## Ağa proje ekleme

`projects.json` dosyasına bir kayıt ekle, sonra kataloğu yenile:

```bash
pip install -e .
kodagi dogrula
kodagi katalog
```

Proje listesi: [KATALOG.md](KATALOG.md)

Ağdaki bir Python projesi ortak CI'ı şöyle kullanır:

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    uses: mkykny-code/kod-agi/.github/workflows/ortak-python-ci.yml@main
```

## Ücretsiz modeller

```bash
python -m kodagi.modeller durum
python -m kodagi.modeller sor "Python'da liste nasıl ters çevrilir?"
python -m kodagi.modeller karsilastir "Bu hatanın nedeni ne olabilir?"
```

`sor` ilk çalışan servisin yanıtını verir, sınır dolarsa sıradakine geçer. `karsilastir` hepsine birden sorar.

| Servis | Ortam değişkeni |
| --- | --- |
| NVIDIA (yalnızca deneme ve geliştirme) | `NVIDIA_API_KEY` |
| Groq | `GROQ_API_KEY` |
| OpenRouter | `OPENROUTER_API_KEY` |
| Cloudflare | `CLOUDFLARE_API_TOKEN` ve `CLOUDFLARE_ACCOUNT_ID` |
| Gemini | `GEMINI_API_KEY` |
| OVHcloud (GPT-OSS, Qwen, Llama) | gerekmez |
| Kilo (yazılanlar kaydedilebilir) | gerekmez |
| Ollama (kendi bilgisayarın) | `KODAGI_OLLAMA_MODEL` |

Özel veya gizli bilgi gönderme. Bazı ücretsiz servisler yazılanları ürün geliştirmede kullanabilir.

## Geliştirme

Python 3.10 veya üstü gerekir.

```bash
pip install -e ".[test]"
python -m pytest
```

İlk kurulum için [KURULUM.md](KURULUM.md) dosyasına bak.

## Lisans

MIT

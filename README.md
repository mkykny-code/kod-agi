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

## Geliştirme

Python 3.10 veya üstü gerekir.

```bash
pip install -e ".[test]"
python -m pytest
```

İlk kurulum için [KURULUM.md](KURULUM.md) dosyasına bak.

## Lisans

MIT

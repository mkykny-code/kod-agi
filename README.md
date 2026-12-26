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

## Ücretsiz kod incelemesi

Her PR'ı anahtarsız modeller okur ve bulduklarını tek yorumda toplar. PR güncellenince yorum da güncellenir.

- Kod değiştirmez, onay vermez, birleştirmez.
- PR'daki kodu çalıştırmaz, yalnızca değişikliği metin olarak okur.
- Taslak PR'larda ve gizli repolarda çalışmaz.
- Fork'lardan gelen PR'lara yorum yazamaz. İnceleme, Actions sekmesindeki çalışma özetinde görünür.

Kendi değişikliğini PR açmadan da inceletebilirsin:

```bash
git diff | python -m kodagi.incele
```

Bu komut değişikliğini dış servislere gönderir. Gizli kodda kullanma.

## Ücretsiz kod yazan ajan

Bir issue'ya `ajan` etiketi eklenince anahtarsız modeller çözümü yazar. Testler geçerse kod ayrı bir dala yüklenir ve issue'ya PR açma bağlantısı yazılır.

- Etiketi yalnızca repoda yetkisi olanlar ekleyebilir. Eklemeden önce issue'nun tamamını oku.
- `main` dalına dokunmaz, PR açmaz, birleştirmez.
- `.github/`, `CLAUDE.md`, `pyproject.toml`, `LICENSE`, test ayar dosyaları ve ajanların kodunu değiştiremez.
- Testlerden geçen bir çözüm bulamazsa kod yüklemez, nedenini issue'ya yazar.
- Küçük ve açık yazılmış görevlerde iyi çalışır. Yeniden denemek için etiketi kaldırıp tekrar ekle.

## Geliştirme

Python 3.10 veya üstü gerekir.

```bash
pip install -e ".[test]"
python -m pytest
```

İlk kurulum için [KURULUM.md](KURULUM.md) dosyasına bak.

## Lisans

MIT

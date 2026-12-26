# Kurulum

## 1. Bilgisayarına al

```bash
git clone https://github.com/mkykny-code/kod-agi.git
```

Repoyu sonradan bir organizasyona taşımak için **Settings > General > Transfer ownership** yolunu kullan. Taşıdıktan sonra `README.md` ve `projects.json` içindeki `mkykny-code` adını değiştir ve `kodagi katalog` çalıştır.

## 2. Repo ayarları

- **Settings > General**: Discussions'ı aç.
- **Settings > Rules**: `main` için PR ve en az bir insan onayı zorunlu olsun, `test` kontrolleri geçmeden birleştirme kapansın.
- **Issues > Labels**: `ajan` ve `ilk-katkı` etiketlerini oluştur.
- **Settings > Security**: Private vulnerability reporting'i aç.

## 3. Ajanlar (isteğe bağlı)

Ajanlar Claude Code Action ile çalışır ve **API kullanımı ücretlidir**. Önce Anthropic Console'da harcama sınırı koy.

1. Claude GitHub uygulamasını repoya kur: https://github.com/apps/claude
2. **Settings > Secrets and variables > Actions > Secrets** altına `ANTHROPIC_API_KEY` ekle.
3. Aynı yerde **Variables** sekmesine `AJANLAR_ACIK` = `true` ekle.

Bu değişken `true` olmadıkça ajanlar hiç çalışmaz. Durdurmak için değeri `false` yap.

API anahtarını asla bir dosyaya, issue'ya veya sohbete yazma.

"""Komut satırı: kodagi dogrula | katalog | kontrol"""

import argparse
import sys
from pathlib import Path

from . import kayit


def main(argv=None):
    ayristirici = argparse.ArgumentParser(prog="kodagi")
    ayristirici.add_argument(
        "komut",
        choices=("dogrula", "katalog", "kontrol"),
        help="dogrula: kaydı denetle, katalog: KATALOG.md üret, "
        "kontrol: kaydı ve kataloğun güncelliğini denetle",
    )
    ayristirici.add_argument("--kayit", default="projects.json")
    ayristirici.add_argument("--cikti", default="KATALOG.md")
    ayristirici.add_argument("--dil", default=None)
    secenek = ayristirici.parse_args(argv)

    if secenek.dil is not None and secenek.komut != "katalog":
        print(
            f"--dil seçeneği yalnızca 'katalog' komutuyla kullanılabilir",
            file=sys.stderr,
        )
        return 1

    try:
        projeler = kayit.oku(secenek.kayit)
    except (OSError, ValueError) as hata:
        print(f"Kayıt okunamadı: {hata}", file=sys.stderr)
        return 1

    hatalar = kayit.dogrula(projeler)
    if hatalar:
        print("\n".join(hatalar), file=sys.stderr)
        return 1

    cikti = Path(secenek.cikti)
    if secenek.komut == "katalog":
        cikti.write_text(kayit.katalog(projeler, secenek.dil), encoding="utf-8")
        print(f"{cikti} yazıldı")
    elif secenek.komut == "kontrol":
        mevcut = cikti.read_text(encoding="utf-8") if cikti.exists() else ""
        if mevcut != kayit.katalog(projeler):
            print("Katalog güncel değil. Çalıştır: kodagi katalog", file=sys.stderr)
            return 1
        print("Kayıt ve katalog güncel")
    else:
        print(f"{len(projeler)} proje geçerli")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""6 ligde oran düşüş/çıkışlarını bulur, site/index.html sayfasının üstüne ekler.
Oran = sitelerin ortalaması; karşılaştırma ilk kaydedilen orana göredir."""
import html, json, os, urllib.request
from datetime import datetime, timezone
from pathlib import Path

LIGLER = ["soccer_epl", "soccer_spain_la_liga", "soccer_italy_serie_a",
          "soccer_germany_bundesliga", "soccer_france_ligue_one",
          "soccer_turkey_super_league"]
ESIK = 5.0  # yüzde
KAYIT = Path("oranlar.json")


def cek(lig, anahtar):
    onbellek = Path("api.json")  # bülten adımında indirilen veri, kredi harcamaz
    if onbellek.exists():
        veri = json.loads(onbellek.read_text())
        if lig in veri:
            return veri[lig]
    url = (f"https://api.the-odds-api.com/v4/sports/{lig}/odds?apiKey={anahtar}"
           "&regions=eu&markets=h2h&oddsFormat=decimal")
    with urllib.request.urlopen(url, timeout=30) as c:
        print(lig, "kalan kredi:", c.headers.get("x-requests-remaining"))
        return json.load(c)


def incele(maclar, eski, yeni):
    satirlar = []
    for m in maclar:
        baslama = datetime.fromisoformat(m["commence_time"].replace("Z", "+00:00"))
        if baslama <= datetime.now(timezone.utc):
            continue
        fiyatlar = {}
        for site in m["bookmakers"]:
            for pazar in site["markets"]:
                for s in pazar["outcomes"]:
                    fiyatlar.setdefault(s["name"], []).append(s["price"])
        simdi = {ad: round(sum(v) / len(v), 2) for ad, v in fiyatlar.items()}
        ilk = eski.get(m["id"], simdi)
        yeni[m["id"]] = ilk
        for ad, oran in simdi.items():
            if ad not in ilk:
                continue
            fark = (oran - ilk[ad]) / ilk[ad] * 100
            if abs(fark) >= ESIK:
                secim = {"Draw": "Beraberlik"}.get(ad, ad)
                satirlar.append((abs(fark),
                    f'{"▼" if fark < 0 else "▲"} %{abs(fark):.0f}  {m["home_team"]} - '
                    f'{m["away_team"]}\n{secim}: {ilk[ad]} → {oran}'))
    return satirlar


def main():
    anahtar = os.getenv("ODDS_API_KEY")
    eski = json.loads(KAYIT.read_text()) if KAYIT.exists() else {}
    yeni, satirlar, hatalar = {}, [], 0
    for lig in LIGLER if anahtar else []:
        try:
            satirlar += incele(cek(lig, anahtar), eski, yeni)
        except Exception as hata:
            hatalar += 1
            print(lig, "alınamadı:", hata)
    if not anahtar:
        metin = "ODDS_API_KEY eklenmemiş."
    else:
        metin = "\n\n".join(s for _, s in sorted(satirlar, reverse=True)) or "Büyük değişim yok."
        if hatalar:
            metin += f"\n\n{hatalar} lig alınamadı."
    KAYIT.write_text(json.dumps(yeni if yeni and not hatalar else {**eski, **yeni}))
    sayfa = Path("site/index.html")
    blok = f"<h3>Oran hareketleri</h3><pre>{html.escape(metin)}</pre><h3>Benzer oranlar</h3>"
    sayfa.write_text(sayfa.read_text(encoding="utf-8").replace("<input", blok + "<input", 1),
                     encoding="utf-8")


if __name__ == "__main__":
    main()

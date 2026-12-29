#!/usr/bin/env python3
"""Yaklaşan maçları, geçmişte benzer Bet365 oranıyla açılan maçlarla karşılaştırır.
Kaynak: football-data.co.uk"""
import csv, html, io, os, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

LIGLER = {"E0": "İngiltere", "SP1": "İspanya", "I1": "İtalya", "D1": "Almanya",
          "F1": "Fransa", "T1": "Türkiye", "N1": "Hollanda", "P1": "Portekiz",
          "B1": "Belçika", "SC0": "İskoçya", "G1": "Yunanistan"}
# 10 tam sezon + devam eden sezon
SEZONLAR = [f"{y % 100:02d}{(y + 1) % 100:02d}" for y in range(2016, 2027)]
TOLERANS = 0.05       # 1-X-2 oranlarında izin verilen fark
TOLERANS_UST = 0.10   # 2.5 üst oranında izin verilen fark
KOK = "https://www.football-data.co.uk/"


def csv_indir(yol):
    istek = urllib.request.Request(KOK + yol, headers={"User-Agent": "Mozilla/5.0"})
    for deneme in (1, 2):
        try:
            with urllib.request.urlopen(istek, timeout=60) as c:
                metin = c.read().decode("utf-8-sig", errors="replace")
            return list(csv.DictReader(io.StringIO(metin)))
        except Exception as hata:
            print("İndirilemedi:", yol, hata)
    if yol == "fixtures.csv":
        raise SystemExit("Fikstür indirilemedi.")
    return []


def sayi(m, anahtar):
    try:
        return float(m[anahtar])
    except (KeyError, TypeError, ValueError):
        return None


def oran(m, ek=""):
    o = tuple(sayi(m, f"B365{ek}{k}") for k in "HDA")
    return None if None in o else o


def tarih(m):
    g = m["Date"]
    return datetime.strptime(g, "%d/%m/%Y" if len(g) == 10 else "%d/%m/%y")


def baslama(m):
    saat, dakika = (m.get("Time") or "23:59").split(":")[:2]
    return tarih(m).replace(hour=int(saat), minute=int(dakika))


def yuzde(liste, kosul):
    x = sum(1 for m in liste if kosul(m))
    return f"{x} (%{100 * x / len(liste):.0f})"


def toplam_ort(liste, a, b):
    v = [sayi(m, a) + sayi(m, b) for m in liste
         if sayi(m, a) is not None and sayi(m, b) is not None]
    return f"{sum(v) / len(v):.1f}" if v else "yok"


def gol(m):
    return int(m["FTHG"]), int(m["FTAG"])


def ozet(mac, gecmis):
    hedef, ust = oran(mac), sayi(mac, "B365>2.5")
    benzer = [m for m in gecmis
              if all(abs(a - b) <= TOLERANS + 1e-9 for a, b in zip(oran(m), hedef))]
    satir = [f'{LIGLER[mac["Div"]]} {mac["Date"]}',
             f'{mac["HomeTeam"]} - {mac["AwayTeam"]}',
             f"Oran: {hedef[0]} / {hedef[1]} / {hedef[2]}"]
    if ust:
        satir.append(f'2.5 Üst/Alt oranı: {ust} / {mac.get("B365<2.5") or "-"}')
    n = len(benzer)
    if not n:
        return "\n".join(satir + ["Benzer oranlı geçmiş maç yok."])
    satir += [f"Benzer maç: {n}" + (" (çok az!)" if n < 20 else ""),
              "MS1: " + yuzde(benzer, lambda m: m["FTR"] == "H"),
              "MSX: " + yuzde(benzer, lambda m: m["FTR"] == "D"),
              "MS2: " + yuzde(benzer, lambda m: m["FTR"] == "A"),
              "2.5 Üst: " + yuzde(benzer, lambda m: sum(gol(m)) > 2),
              "KG Var: " + yuzde(benzer, lambda m: min(gol(m)) > 0),
              "Maç başı korner: " + toplam_ort(benzer, "HC", "AC"),
              "Maç başı sarı kart: " + toplam_ort(benzer, "HY", "AY")]

    if ust:
        ikili = [m for m in benzer if sayi(m, "B365>2.5")
                 and abs(sayi(m, "B365>2.5") - ust) <= TOLERANS_UST + 1e-9]
        satir += ["", f"2.5 ÜST ORANI DA BENZER: {len(ikili)} maç"]
        if ikili:
            satir += ["MS1: " + yuzde(ikili, lambda m: m["FTR"] == "H"),
                      "MSX: " + yuzde(ikili, lambda m: m["FTR"] == "D"),
                      "MS2: " + yuzde(ikili, lambda m: m["FTR"] == "A"),
                      "2.5 Üst: " + yuzde(ikili, lambda m: sum(gol(m)) > 2)]

    kapanisli = [m for m in benzer if oran(m, "C")]
    if kapanisli:
        satir += ["", f"KAPANIŞ ORANI ({len(kapanisli)} maçta var)"]
        for i, (ad, sonuc) in enumerate((("MS1", "H"), ("MS2", "A"))):
            k = 0 if sonuc == "H" else 2
            dusen = [m for m in kapanisli if oran(m, "C")[k] < oran(m)[k]]
            if dusen:
                satir.append(f"{ad} oranı düşen {len(dusen)} maçta {ad}: "
                             + yuzde(dusen, lambda m: m["FTR"] == sonuc))

    satir.append("")
    satir += [f'• {m["Date"]} {m["HomeTeam"]} {m["FTHG"]}-{m["FTAG"]} {m["AwayTeam"]}'
              for m in benzer[-5:]]
    return "\n".join(satir)


SAYFA = """<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oran Karşılaştır</title>
<style>:root{color-scheme:light dark}body{font:16px system-ui;margin:12px}
input{width:100%;box-sizing:border-box;padding:10px;font:inherit}
pre{white-space:pre-wrap;font:inherit;border:1px solid #8886;border-radius:10px;padding:12px}</style>
<h2>Oran Karşılaştır</h2><p>Son güncelleme: TARIH</p>
<input placeholder="Takım veya lig ara" oninput="for(const p of document.querySelectorAll('pre'))p.hidden=!p.textContent.toLocaleLowerCase('tr').includes(this.value.toLocaleLowerCase('tr'))">
KARTLAR</html>"""


def sayfa_yaz(kartlar):
    simdi = datetime.now(timezone(timedelta(hours=3))).strftime("%d.%m.%Y %H:%M")
    govde = "".join(f"<pre>{html.escape(k)}</pre>" for k in kartlar)
    os.makedirs("site", exist_ok=True)
    with open("site/index.html", "w", encoding="utf-8") as f:
        f.write(SAYFA.replace("TARIH", simdi).replace("KARTLAR", govde))


def main():
    gecmis = [m for s in SEZONLAR for lig in LIGLER
              for m in csv_indir(f"mmz4281/{s}/{lig}.csv")
              if m.get("Date") and oran(m) and m.get("FTR") and m.get("FTHG") and m.get("FTAG")]
    gecmis.sort(key=tarih)
    gelecek = [m for m in csv_indir("fixtures.csv")
               if m.get("Div") in LIGLER and oran(m) and not m.get("FTR")]
    # Başlamış maçları çıkar (fikstür saatleri İngiltere saatidir)
    simdi = datetime.now(ZoneInfo("Europe/London")).replace(tzinfo=None)
    gelecek = [m for m in gelecek if baslama(m) > simdi]
    import oran_bulten
    gelecek += oran_bulten.ekle(gelecek, gecmis)
    gelecek.sort(key=baslama)
    print("Geçmiş maç:", len(gecmis), "| yaklaşan:", len(gelecek))
    kartlar = [ozet(mac, gecmis) for mac in gelecek]
    if not kartlar:
        kartlar = ["Listede oranı açıklanmış maç yok."]
    sayfa_yaz([f"Veri tabanı: {len(gecmis)} geçmiş maç"] + kartlar)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Yaklaşan maçların açılışa yakın 1-X-2 oranlarını (Bet365) geçmişte
aynı oranla açılan maçlarla karşılaştırır. Kaynak: football-data.co.uk"""
import csv, html, io, os, urllib.request
from datetime import datetime, timedelta, timezone

LIGLER = {"E0": "İngiltere", "SP1": "İspanya", "I1": "İtalya",
          "D1": "Almanya", "F1": "Fransa", "T1": "Türkiye",
          "N1": "Hollanda", "P1": "Portekiz"}
SEZONLAR = ["2122", "2223", "2324", "2425", "2526", "2627"]  # son 5 + bu sezon
TOLERANS = 0.05  # 0 = birebir aynı; az sonuç çıkarsa 0.05 yapın
KOK = "https://www.football-data.co.uk/"


def csv_indir(yol):
    istek = urllib.request.Request(KOK + yol, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=60) as c:
        metin = c.read().decode("utf-8-sig", errors="replace")
    return list(csv.DictReader(io.StringIO(metin)))


def oran(satir):
    try:
        return tuple(float(satir[k]) for k in ("B365H", "B365D", "B365A"))
    except (KeyError, TypeError, ValueError):
        return None


def ozet(mac, gecmis):
    hedef = oran(mac)
    benzer = [m for m in gecmis
              if all(abs(a - b) <= TOLERANS + 1e-9 for a, b in zip(oran(m), hedef))]
    baslik = (f'{LIGLER[mac["Div"]]} {mac["Date"]}\n{mac["HomeTeam"]} - {mac["AwayTeam"]}\n'
              f'Oran: {hedef[0]} / {hedef[1]} / {hedef[2]}\n')
    n = len(benzer)
    if not n:
        return baslik + "Aynı oranlı geçmiş maç yok."
    say = lambda kosul: sum(1 for m in benzer if kosul(m))
    gol = lambda m: (int(m["FTHG"]), int(m["FTAG"]))
    olcu = [("MS1", say(lambda m: m["FTR"] == "H")),
            ("MSX", say(lambda m: m["FTR"] == "D")),
            ("MS2", say(lambda m: m["FTR"] == "A")),
            ("2.5 Üst", say(lambda m: sum(gol(m)) > 2)),
            ("KG Var", say(lambda m: min(gol(m)) > 0))]
    metin = baslik + f"Benzer maç: {n}" + (" (çok az!)" if n < 20 else "") + "\n"
    metin += "\n".join(f"{ad}: {x} (%{100 * x / n:.0f})" for ad, x in olcu)
    for m in benzer[-5:]:
        metin += f'\n• {m["Date"]} {m["HomeTeam"]} {m["FTHG"]}-{m["FTAG"]} {m["AwayTeam"]}'
    return metin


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
              if oran(m) and m.get("FTR") and m.get("FTHG") and m.get("FTAG")]
    gelecek = [m for m in csv_indir("fixtures.csv")
               if m.get("Div") in LIGLER and oran(m) and not m.get("FTR")]
    kartlar = [ozet(mac, gecmis) for mac in gelecek]
    sayfa_yaz(kartlar or ["Listede bu 6 ligden oranı açıklanmış maç yok."])


if __name__ == "__main__":
    main()

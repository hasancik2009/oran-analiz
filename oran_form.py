#!/usr/bin/env python3
"""Sayfadaki her maç kartına form, gol ortalaması ve aralarındaki maçları ekler.
oran_karsilastir.py dosyasından hemen sonra çalışır."""
import html, re
from datetime import datetime
from pathlib import Path

import oran_karsilastir as ok

SON = 20  # form ve ortalamalar için maç sayısı


def tarih(m):
    g = m["Date"]
    return datetime.strptime(g, "%d/%m/%Y" if len(g) == 10 else "%d/%m/%y")


def takim_ozeti(takim, maclar):
    son = [m for m in maclar if takim in (m["HomeTeam"], m["AwayTeam"])][-SON:]
    if not son:
        return f"{takim}: bu ligde kayıt yok"
    form, atti, yedi, iy = "", 0, 0, 0
    for m in son:
        ev = m["HomeTeam"] == takim
        a, y = int(m["FTHG" if ev else "FTAG"]), int(m["FTAG" if ev else "FTHG"])
        atti, yedi = atti + a, yedi + y
        form += "G" if a > y else "B" if a == y else "M"
        iy += (int(m.get("HTHG") or 0) + int(m.get("HTAG") or 0)) > 0
    n = len(son)
    return (f"{takim}: {form}\n  attığı {atti / n:.1f} · yediği {yedi / n:.1f} · "
            f"ilk yarıda gol {iy}/{n}")


def sut_korner(takim, maclar):
    son = [m for m in maclar if takim in (m["HomeTeam"], m["AwayTeam"])][-SON:]
    parca = []
    for ad, e, d in (("şut", "HS", "AS"), ("isabetli", "HST", "AST"), ("korner", "HC", "AC"), ("sarı kart", "HY", "AY")):
        v = [int(m[e if m["HomeTeam"] == takim else d]) for m in son if m.get(e) and m.get(d)]
        parca.append(f"{ad} {sum(v) / len(v):.1f}" if v else f"{ad} yok")
    return f"{takim}: " + " · ".join(parca)


def puan_tablosu(maclar):
    """[(takım, oynanan, averaj, atılan, puan)] listesi, sıralı."""
    t = {}
    for m in maclar:
        a, y = int(m["FTHG"]), int(m["FTAG"])
        for ad, at, ye in ((m["HomeTeam"], a, y), (m["AwayTeam"], y, a)):
            r = t.setdefault(ad, [0, 0, 0, 0])
            r[0] += 1
            r[1] += at - ye
            r[2] += at
            r[3] += 3 if at > ye else 1 if at == ye else 0
    return sorted(((k, *v) for k, v in t.items()), key=lambda x: (-x[4], -x[2], -x[3], x[0]))


def sira(takim, tablolar):
    for tablo in tablolar.values():
        for i, (ad, o, av, _, p) in enumerate(tablo, 1):
            if ad == takim:
                return f"{takim}: {i}. sıra · {p} puan · {o} maç · averaj {av:+d}"
    return f"{takim}: tabloda yok"


def ek_bilgi(ev, dep, maclar, tablolar):
    ara = [m for m in maclar if {m["HomeTeam"], m["AwayTeam"]} == {ev, dep}][-5:]
    satir = ["", "", f"SON {SON} LİG MAÇI (eskiden yeniye)",
             takim_ozeti(ev, maclar), takim_ozeti(dep, maclar), "", "ARALARINDA"]
    satir[2:2] = ["PUAN DURUMU", sira(ev, tablolar), sira(dep, tablolar), ""]
    satir[-1:-1] = [f"ŞUT, KORNER, SARI KART (son {SON} ortalaması)",
                    sut_korner(ev, maclar), sut_korner(dep, maclar), ""]
    satir += [f'{m["Date"]} {m["HomeTeam"]} {m["FTHG"]}-{m["FTAG"]} {m["AwayTeam"]}'
              for m in reversed(ara)] or ["Kayıt yok."]
    return "\n".join(satir)


def main():
    maclar, tablolar = [], {}
    for sezon in ok.SEZONLAR:
        for lig in ok.LIGLER:
            liste = [m for m in ok.csv_indir(f"mmz4281/{sezon}/{lig}.csv")
                     if m.get("Date") and m.get("FTHG") and m.get("FTAG")]
            maclar += liste
            if sezon == ok.SEZONLAR[-1]:
                tablolar[lig] = puan_tablosu(liste)
    maclar.sort(key=tarih)

    def kart(eslesme):
        satirlar = html.unescape(eslesme.group(1)).split("\n")
        if len(satirlar) < 2 or " - " not in satirlar[1]:
            return eslesme.group(0)
        ev, dep = satirlar[1].split(" - ", 1)
        return f"<pre>{eslesme.group(1)}{html.escape(ek_bilgi(ev, dep, maclar, tablolar))}</pre>"

    sayfa = Path("site/index.html")
    metin = re.sub(r"<pre>(.*?)</pre>", kart, sayfa.read_text(encoding="utf-8"), flags=re.S)
    kartlar = ""
    for lig, tablo in tablolar.items():
        satirlar = [f"{ok.LIGLER[lig]} puan durumu (sıra, takım, maç, averaj, puan)"]
        satirlar += [f"{i}. {ad}  {o}  {av:+d}  {p}" for i, (ad, o, av, _, p) in enumerate(tablo, 1)]
        kartlar += f"<pre>{html.escape(chr(10).join(satirlar))}</pre>"
    sayfa.write_text(metin.replace("</html>", kartlar + "</html>"), encoding="utf-8")


if __name__ == "__main__":
    main()

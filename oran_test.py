#!/usr/bin/env python3
"""Geçmiş testi: her maç yalnızca KENDİSİNDEN ÖNCEKİ benzer oranlı maçlarla tahmin edilir.
Sonuç test_sonucu.txt dosyasına yazılır."""
import math
from itertools import groupby
from pathlib import Path

import oran_karsilastir as ok

TEST_SEZONLARI = ok.SEZONLAR[-6:]   # son 5 tam sezon + bu sezon
EN_AZ = 30                          # en az bu kadar benzer maç
FARKLAR = (0.03, 0.05, 0.10)        # geçmiş yüzdesi - oranın söylediği
T = ok.TOLERANS + 1e-9


def benzerler(dizin, o):
    merkez, adim = round(o[0] * 100), int(round(ok.TOLERANS * 100))
    return [s for k in range(merkez - adim, merkez + adim + 1) for h, s in dizin.get(k, [])
            if all(abs(a - b) <= T for a, b in zip(h, o))]


def paysiz(oranlar):
    ters = [1 / x for x in oranlar]
    return [t / sum(ters) for t in ters]


def roi(kazanclar):
    """Her bahis 1 birim. Ortalama getiri ve yaklaşık %95 aralığı."""
    n = len(kazanclar)
    if n < 2:
        return f"{n} bahis (yetersiz)"
    ort = sum(kazanclar) / n
    sapma = math.sqrt(sum((x - ort) ** 2 for x in kazanclar) / (n - 1))
    pay = 1.96 * sapma / math.sqrt(n)
    return f"{n} bahis · getiri %{100 * ort:+.1f} (aralık %{100 * (ort - pay):+.1f} .. %{100 * (ort + pay):+.1f})"


def calistir(maclar):
    """maclar: tarihe göre sıralı (tarih, test_mi, maç) listesi."""
    dizin, n = {}, 0
    hata = {"oran": 0.0, "gecmis": 0.0}
    bahis = {(t, f): [] for t in ("1-X-2", "2.5 Üst") for f in FARKLAR}
    kalibre = {}
    for _, gun in groupby(maclar, key=lambda x: x[0]):
        gun = list(gun)
        for _, test, m in gun:
            if not test:
                continue
            o = ok.oran(m)
            benzer = benzerler(dizin, o)
            if len(benzer) < EN_AZ:
                continue
            n += 1
            piyasa = paysiz(o)
            gecmis = [sum(s[0] == k for s in benzer) / len(benzer) for k in "HDA"]
            gercek = [m["FTR"] == k for k in "HDA"]
            hata["oran"] += sum((p - g) ** 2 for p, g in zip(piyasa, gercek))
            hata["gecmis"] += sum((p - g) ** 2 for p, g in zip(gecmis, gercek))
            for p, g in zip(gecmis, gercek):
                k = kalibre.setdefault(min(int(p * 10), 9), [0, 0, 0.0])
                k[0] += 1
                k[1] += g
                k[2] += p
            for f in FARKLAR:
                for i in range(3):
                    if gecmis[i] - piyasa[i] >= f:
                        bahis["1-X-2", f].append(o[i] - 1 if gercek[i] else -1)
            ust, alt = ok.sayi(m, "B365>2.5"), ok.sayi(m, "B365<2.5")
            if ust and alt:
                p = sum(s[1] for s in benzer) / len(benzer)
                for f in FARKLAR:
                    if p - paysiz((ust, alt))[0] >= f:
                        tuttu = sum(ok.gol(m)) > 2
                        bahis["2.5 Üst", f].append(ust - 1 if tuttu else -1)
        for _, _, m in gun:  # aynı günün maçları birbirini görmez
            o = ok.oran(m)
            dizin.setdefault(round(o[0] * 100), []).append((o, (m["FTR"], sum(ok.gol(m)) > 2)))
    return n, hata, bahis, kalibre


def rapor(n, hata, bahis, kalibre):
    if not n:
        return "Test edilecek maç bulunamadı."
    s = [f"Test edilen maç: {n} (en az {EN_AZ} benzeri olanlar)", "",
         "TAHMİN HATASI (küçük olan daha iyi)",
         f"  Oranın söylediği : {hata['oran'] / n:.4f}",
         f"  Benzer maçlar    : {hata['gecmis'] / n:.4f}", "",
         "BENZER MAÇLAR ORANDAN YÜKSEK DEDİĞİNDE OYNASAYDIK"]
    for (tur, f), k in bahis.items():
        s.append(f"  {tur}, fark ≥ {f * 100:.0f} puan: {roi(k)}")
    s += ["", "SÖYLENEN YÜZDE -> GERÇEKLEŞEN"]
    for d, (adet, tuttu, toplam) in sorted(kalibre.items()):
        s.append(f"  %{d * 10}-{d * 10 + 10}: ortalama %{100 * toplam / adet:.1f} dedi, "
                 f"%{100 * tuttu / adet:.1f} oldu ({adet} tahmin)")
    return "\n".join(s)


def main():
    maclar = [(ok.tarih(m), s in TEST_SEZONLARI, m)
              for s in ok.SEZONLAR for lig in ok.LIGLER
              for m in ok.csv_indir(f"mmz4281/{s}/{lig}.csv")
              if m.get("Date") and ok.oran(m) and m.get("FTR") and m.get("FTHG") and m.get("FTAG")]
    maclar.sort(key=lambda x: x[0])
    metin = rapor(*calistir(maclar))
    print(metin)
    Path("test_sonucu.txt").write_text(metin + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

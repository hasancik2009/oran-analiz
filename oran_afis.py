#!/usr/bin/env python3
"""Sayfadaki oran hareketlerini afişe çevirip Telegram'a gönderir.
oran_hareket.py dosyasından sonra çalışır."""
import hashlib, html, io, os, re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

SON = Path("afis_son.txt")  # aynı afişi iki kez göndermemek için
YOL = "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf"


def yazi(boy, kalin=True):
    return ImageFont.truetype(YOL.format("-Bold" if kalin else ""), boy)


def sigdir(d, metin, font, genislik):
    if d.textlength(metin, font=font) <= genislik:
        return metin
    while d.textlength(metin + "…", font=font) > genislik:
        metin = metin[:-1]
    return metin + "…"


def hareketler():
    sayfa = Path("site/index.html").read_text(encoding="utf-8")
    blok = re.search(r"<h3>Oran hareketleri</h3><pre>(.*?)</pre>", sayfa, re.S)
    if not blok:
        return []
    sonuc = []
    for parca in html.unescape(blok.group(1)).split("\n\n"):
        satir = parca.split("\n")
        if len(satir) == 2 and satir[0][:1] in "▼▲":
            yon, yuzde, mac = satir[0].split(maxsplit=2)
            sonuc.append((yon, yuzde, mac, satir[1]))
    return sonuc


def afis(liste):
    im = Image.new("RGB", (1080, 250 + 170 * len(liste) + 70), "#0d1512")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1080, 14), fill="#f5c542")
    d.text((50, 55), "ORAN HAREKETLERİ", font=yazi(68), fill="#ffffff")
    simdi = datetime.now(timezone(timedelta(hours=3))).strftime("%d.%m.%Y  %H:%M")
    d.text((52, 150), simdi, font=yazi(34, False), fill="#f5c542")
    for i, (yon, yuzde, mac, ayrinti) in enumerate(liste):
        y = 230 + 170 * i
        renk = "#ff5c6c" if yon == "▼" else "#3ddc84"
        d.rounded_rectangle((40, y, 1040, y + 150), 24, fill="#18241f")
        d.rounded_rectangle((60, y + 20, 290, y + 130), 18, fill=renk)
        d.text((175, y + 75), f"{yon} {yuzde}", font=yazi(46), fill="#0d1512", anchor="mm")
        boy = 40
        while boy > 26 and d.textlength(mac, font=yazi(boy)) > 700:
            boy -= 2  # uzun takım adları kesilmesin
        d.text((320, y + 30), sigdir(d, mac, yazi(boy), 700), font=yazi(boy), fill="#ffffff")
        d.text((320, y + 90), sigdir(d, ayrinti, yazi(34, False), 700),
               font=yazi(34, False), fill="#b7c7bf")
    d.text((540, im.height - 35), "▼ oran düştü   ▲ oran yükseldi · İddaa oranı değildir",
           font=yazi(26, False), fill="#7f948a", anchor="mm")
    return im


def main():
    token, kime = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    liste = hareketler()[:8]  # en büyük 8 değişim
    imza = hashlib.sha256(repr(liste).encode()).hexdigest()
    if not (token and kime and liste) or (SON.exists() and SON.read_text() == imza):
        print("Gönderilecek yeni afiş yok.")
        return
    resim = io.BytesIO()
    afis(liste).save(resim, "PNG")
    cevap = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto",
                          data={"chat_id": kime},
                          files={"photo": ("afis.png", resim.getvalue())}, timeout=60)
    if not cevap.ok:  # adresi (token) günlüğe yazma
        raise SystemExit(f"Telegram hatası: {cevap.status_code} {cevap.json().get('description')}")
    SON.write_text(imza)
    print("Afiş gönderildi.")


if __name__ == "__main__":
    main()

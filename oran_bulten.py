"""Fikstür dosyasında olmayan yaklaşan maçları The Odds API'den ekler (7 lig)."""
import difflib, json, os, re, statistics, unicodedata, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

LIGLER = {"E0": "soccer_epl", "SP1": "soccer_spain_la_liga", "I1": "soccer_italy_serie_a",
          "D1": "soccer_germany_bundesliga", "F1": "soccer_france_ligue_one",
          "T1": "soccer_turkey_super_league",
          "P1": "soccer_portugal_primeira_liga"}
ADLAR = {"manchestercity": "Man City", "manchesterunited": "Man United",
         "nottinghamforest": "Nott'm Forest", "wolverhamptonwanderers": "Wolves",
         "atleticomadrid": "Ath Madrid", "athleticbilbao": "Ath Bilbao",
         "athleticclub": "Ath Bilbao", "realsociedad": "Sociedad", "realbetis": "Betis",
         "rayovallecano": "Vallecano", "espanyol": "Espanol", "intermilan": "Inter",
         "acmilan": "Milan", "borussiamonchengladbach": "M'gladbach",
         "eintrachtfrankfurt": "Ein Frankfurt", "parissaintgermain": "Paris SG",
         "saintetienne": "St Etienne", "istanbulbasaksehir": "Buyuksehyr",
         "basaksehir": "Buyuksehyr", "1fckoln": "FC Koln",
         "sportinglisbon": "Sp Lisbon", "sportingcp": "Sp Lisbon", "braga": "Sp Braga",
         "scbraga": "Sp Braga", "vitoriasc": "Guimaraes", "vitoriaguimaraes": "Guimaraes"}


def sade(ad):
    ad = unicodedata.normalize("NFKD", ad).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", ad)


def esle(ad, takimlar):
    """API takım adını geçmiş verideki ada çevirir; emin değilse aynen bırakır."""
    a = sade(ad)
    if a in ADLAR:
        return ADLAR[a]
    harita = {sade(t): t for t in takimlar}
    if a in harita:
        return harita[a]
    icinde = [k for k in harita if len(k) >= 4 and k in a]
    if icinde:
        return harita[max(icinde, key=len)]
    yakin = difflib.get_close_matches(a, list(harita), 1, 0.8)
    return harita[yakin[0]] if yakin else ad


def ekle(gelecek, gecmis):
    anahtar = os.getenv("ODDS_API_KEY")
    if not anahtar:
        return []
    ham, yeni = {}, []
    simdi = datetime.now(ZoneInfo("Europe/London"))
    var = {(m["Div"], m["HomeTeam"]) for m in gelecek}
    for div, lig in LIGLER.items():
        url = (f"https://api.the-odds-api.com/v4/sports/{lig}/odds?apiKey={anahtar}"
               "&regions=eu&markets=h2h&oddsFormat=decimal")
        try:
            with urllib.request.urlopen(url, timeout=30) as c:
                ham[lig] = json.load(c)
        except Exception as hata:
            print(lig, "alınamadı:", hata)
            continue
        takimlar = {m["HomeTeam"] for m in gecmis[-8000:] if m.get("Div") == div}
        for m in ham[lig]:
            z = datetime.fromisoformat(m["commence_time"].replace("Z", "+00:00"))
            z = z.astimezone(ZoneInfo("Europe/London"))
            if not simdi < z < simdi + timedelta(days=4):
                continue
            ev, dep = esle(m["home_team"], takimlar), esle(m["away_team"], takimlar)
            if (div, ev) in var:
                continue
            f = {}
            for site in m["bookmakers"]:
                for pazar in site["markets"]:
                    for s in pazar["outcomes"]:
                        f.setdefault(s["name"], []).append(s["price"])
            try:
                o = [round(statistics.median(f[k]), 2)
                     for k in (m["home_team"], "Draw", m["away_team"])]
            except KeyError:
                continue
            yeni.append({"Div": div, "Date": z.strftime("%d/%m/%Y"), "Time": z.strftime("%H:%M"),
                         "HomeTeam": ev, "AwayTeam": dep,
                         "B365H": o[0], "B365D": o[1], "B365A": o[2]})
    Path("api.json").write_text(json.dumps(ham))
    Path("bulten.json").write_text(json.dumps(yeni))
    return yeni

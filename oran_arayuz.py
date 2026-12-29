#!/usr/bin/env python3
"""Sayfayı özet kartlara çevirir ve sanal bahis defteri ekler. En son çalışır."""
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import oran_karsilastir as ok

JS = r"""
<style>
.ozet{border:1px solid #8886;border-radius:12px;padding:12px;margin:12px 0}
.ozet table{width:100%;border-collapse:collapse;margin:8px 0}
.ozet td,.ozet th{text-align:right;padding:4px}.ozet td:first-child{text-align:left}
.az{opacity:.5}.ozet button{font:inherit;padding:8px 12px;margin:4px 4px 0 0}
.uyari{border:1px solid #d9a400;border-radius:12px;padding:10px;margin:12px 0}
</style>
<script>
(()=>{
const V=__VERI__, AD=['MS1','MSX','MS2','2.5 Üst'];
const el=(t,m,c)=>{const e=document.createElement(t);if(m!=null)e.textContent=m;if(c)e.className=c;return e};
let defter=[];try{defter=JSON.parse(localStorage.getItem('defter'))||[]}catch(e){}
const sakla=()=>{try{localStorage.setItem('defter',JSON.stringify(defter))}catch(e){}};
const paysiz=o=>{const t=o.map(x=>1/x),s=t.reduce((a,b)=>a+b);return t.map(x=>x/s)};
const kutu=el('details',null,'ozet');
function defterCiz(){
  let kar=0,biten=0,tutan=0;
  const satirlar=defter.map((b,i)=>{
    const s=V.sonuc[b.tarih+'|'+b.mac];let durum='bekliyor';
    if(s||b.el!=null){const ok=s?(b.i==3?s[1]>2:s[0]=='HDA'[b.i]):b.el;const k=ok?100*(b.oran-1):-100;
      kar+=k;biten++;tutan+=ok;durum=(ok?'✓ +':'✗ ')+k.toFixed(0)+' TL'}
    const p=el('p',`${b.tarih} ${b.mac.replace('|',' - ')} · ${AD[b.i]} @ ${b.oran} · ${durum} `);
    if(!s){for(const [ad,v] of [['Tuttu',true],['Tutmadı',false]]){const y=el('button',ad);y.onclick=()=>{b.el=v;sakla();defterCiz()};p.append(y)}}
    if(!s){const x=el('button','Sil');x.onclick=()=>{defter.splice(i,1);sakla();defterCiz()};p.append(x)}
    return p;
  });
  const bas=`Sanal defter: ${defter.length} bahis · ${biten} sonuçlandı, ${tutan} tuttu · ${kar>=0?'+':''}${kar.toFixed(0)} TL`;
  kutu.replaceChildren(el('summary',bas),...satirlar.reverse());
}
const kartlar=[];
for(const pre of [...document.querySelectorAll('pre')]){
  const s=pre.textContent.split('\n');
  const bas=/^(.+) (\d\d)\/(\d\d)\/(\d{4})$/.exec(s[0]);
  if(!bas||!(s[1]||'').includes(' - ')||!(s[2]||'').startsWith('Oran:'))continue;
  const tarih=s[0].slice(-10),[ev,dep]=s[1].split(' - '),mac=ev+'|'+dep;
  const zaman=V.saat[tarih+'|'+mac];
  if(zaman&&Date.parse(zaman)<=Date.now()){pre.remove();continue}
  const oran=s[2].slice(5).split('/').map(Number);
  const u=/2\.5 Üst\/Alt oranı: ([\d.]+) \/ ([\d.]+)/.exec(pre.textContent);
  const ilk=pre.textContent.split('2.5 ÜST ORANI')[0];
  const n=+(/Benzer maç: (\d+)/.exec(ilk)||[0,0])[1];
  const gec=AD.map(a=>(new RegExp('^'+a.replace('.','\\.')+': \\d+ \\(%(\\d+)\\)','m').exec(ilk)||[])[1]);
  const piyasa=paysiz(oran).map(x=>Math.round(100*x));
  const oranlar=[...oran];
  if(u){piyasa[3]=Math.round(100*paysiz([+u[1],+u[2]])[0]);oranlar[3]=+u[1]}
  const d=el('div',null,'ozet'),t=el('table'),az=n<30?'az':'';
  d.append(el('div',`${bas[1]} · ${bas[2]}.${bas[3]}`+(zaman?' '+new Date(zaman).toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'}):'')),el('b',s[1]));
  const h=el('tr');['Sonuç','Oran','Oran diyor','Geçmiş'].forEach(x=>h.append(el('th',x)));t.append(h);
  oranlar.forEach((o,i)=>{const r=el('tr');r.append(el('td',AD[i]),el('td',o),el('td','%'+piyasa[i]),el('td',gec[i]?'%'+gec[i]:'-',az));t.append(r)});
  d.append(t,el('div',n+' benzer maç'+(az?' (az, güvenmeyin)':'')),el('div','Sanal deftere 100 TL:'));
  oranlar.forEach((o,i)=>{const b=el('button',AD[i]);b.onclick=()=>{
    if(zaman&&Date.parse(zaman)<=Date.now()){b.textContent='Maç başladı';return}
    if(!defter.some(x=>x.mac==mac&&x.tarih==tarih&&x.i==i)){defter.push({tarih,mac,i,oran:o});sakla();defterCiz()}
    b.textContent=AD[i]+' ✓'};d.append(b)});
  const ay=el('details');pre.replaceWith(d);ay.append(el('summary','Ayrıntılar'),pre);d.append(ay);
  kartlar.push({d,sira:zaman?Date.parse(zaman):Date.parse(`${bas[4]}-${bas[3]}-${bas[2]}`),metin:(s[0]+' '+s[1]).toLocaleLowerCase('tr')});
}
const ara=document.querySelector('input');
if(kartlar.length){
  const yer=document.createComment('kartlar');kartlar[0].d.before(yer);
  kartlar.sort((a,b)=>a.sira-b.sira).forEach(k=>yer.before(k.d));
}
ara.removeAttribute('oninput');
ara.addEventListener('input',()=>{const q=ara.value.toLocaleLowerCase('tr');
  kartlar.forEach(k=>k.d.hidden=!k.metin.includes(q))});
const uyari=el('div','10.985 maçlık testte benzer oran yöntemi oranın kendisinden iyi tahmin etmedi ve kâr ettirmedi. Bilgi amaçlıdır.','uyari');
document.querySelector('h2').after(uyari,kutu);defterCiz();
})();
</script>
"""


def main():
    saat, sonuc = {}, {}
    for m in ok.csv_indir("fixtures.csv"):
        if m.get("Div") in ok.LIGLER and m.get("Date"):
            zaman = ok.baslama(m).replace(tzinfo=ZoneInfo("Europe/London"))
            saat[f'{m["Date"]}|{m["HomeTeam"]}|{m["AwayTeam"]}'] = zaman.isoformat()
    for lig in ok.LIGLER:
        for m in ok.csv_indir(f"mmz4281/{ok.SEZONLAR[-1]}/{lig}.csv"):
            if m.get("Date") and m.get("FTR") and m.get("FTHG") and m.get("FTAG"):
                sonuc[f'{m["Date"]}|{m["HomeTeam"]}|{m["AwayTeam"]}'] = [m["FTR"], sum(ok.gol(m))]
    ek = Path("bulten.json")
    for m in json.loads(ek.read_text()) if ek.exists() else []:
        zaman = ok.baslama(m).replace(tzinfo=ZoneInfo("Europe/London"))
        saat[f'{m["Date"]}|{m["HomeTeam"]}|{m["AwayTeam"]}'] = zaman.isoformat()
    veri = json.dumps({"saat": saat, "sonuc": sonuc}).replace("<", "\\u003c")
    sayfa = Path("site/index.html")
    sayfa.write_text(sayfa.read_text(encoding="utf-8").replace("</html>", JS.replace("__VERI__", veri) + "</html>"),
                     encoding="utf-8")


if __name__ == "__main__":
    main()

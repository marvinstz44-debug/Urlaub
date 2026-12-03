#!/usr/bin/env python3
"""Kurztrips (Flug+Hotel) von urlaubstracker.de: nur Abflug ab FRA/HHN/LUX/SCN/CGN/DUS/FKB,
nur Deals, die laut Seite hoechstens ~3 Wochen alt geprueft wurden. Ausgabe JSON (DEALS-Format)."""
import re,html,json,sys,datetime,urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT=sys.argv[1] if len(sys.argv)>1 else "/tmp/ut.json"
TODAY=datetime.date.today();V=TODAY.strftime("%d.%m.%Y")
AP=[("Frankfurt-Hahn","HHN","Frankfurt-Hahn"),("Hahn","HHN","Frankfurt-Hahn"),("Frankfurt","FRA","Frankfurt"),("Köln","CGN","Köln/Bonn"),("Düsseldorf","DUS","Düsseldorf"),("Luxemburg","LUX","Luxemburg"),("Saarbrücken","SCN","Saarbrücken"),("Karlsruhe","FKB","Karlsruhe/Baden-Baden"),("Baden-Baden","FKB","Karlsruhe/Baden-Baden")]
MON={"jan":1,"feb":2,"mär":3,"mar":3,"apr":4,"mai":5,"jun":6,"jul":7,"aug":8,"sep":9,"okt":10,"nov":11,"dez":12}
SKIP=re.compile(r"tipps|gutschein|kreditkarte|black-friday|family-friday|single-sunday|brueckentage|urlaubsziele|freizeitparks|musical|feed|wp-json|sehenswuerdigkeiten|erleben|/reisen/|/page/|impressum|datenschutz|newsletter|ueber-uns|kontakt")
CC={"england":"England","london":"England","schottland":"Schottland","edinburgh":"Schottland","frankreich":"Frankreich","paris":"Frankreich","italien":"Italien","rom":"Italien","venedig":"Italien","mailand":"Italien","spanien":"Spanien","barcelona":"Spanien","madrid":"Spanien","mallorca":"Spanien","portugal":"Portugal","lissabon":"Portugal","porto":"Portugal","ungarn":"Ungarn","budapest":"Ungarn","tschechien":"Tschechien","prag":"Tschechien","polen":"Polen","krakau":"Polen","danzig":"Polen","oesterreich":"Österreich","wien":"Österreich","niederlande":"Niederlande","amsterdam":"Niederlande","irland":"Irland","dublin":"Irland","griechenland":"Griechenland","athen":"Griechenland","kroatien":"Kroatien","malta":"Malta","daenemark":"Dänemark","kopenhagen":"Dänemark","schweden":"Schweden","stockholm":"Schweden","norwegen":"Norwegen","belgien":"Belgien","bruessel":"Belgien","tuerkei":"Türkei","istanbul":"Türkei","marokko":"Marokko","marrakesch":"Marokko","bulgarien":"Bulgarien","rumaenien":"Rumänien","lettland":"Lettland","riga":"Lettland","litauen":"Litauen","estland":"Estland","finnland":"Finnland","island":"Island","zypern":"Zypern","slowakei":"Slowakei","albanien":"Albanien","montenegro":"Montenegro","serbien":"Serbien","bosnien":"Bosnien und Herzegowina","georgien":"Georgien","jordanien":"Jordanien","aegypten":"Ägypten","tunesien":"Tunesien","schweiz":"Schweiz","deutschland":"Deutschland"}
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read().decode("utf-8","ignore")
    except Exception: return ""
def text(s):
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',s,flags=re.S)
    t=html.unescape(re.sub(r'<[^>]+>','\n',t));return [l.strip() for l in t.split("\n") if l.strip()]
def fresh(lines):
    for l in lines:
        m=re.match(r'Zuletzt geprüft vor (\d+|einer|einem|1)?\s*(Minute|Stunde|Tag|Woche|Monat|Jahr)',l)
        if m:
            n=m.group(1);n=1 if n in (None,"einer","einem") else int(n);u=m.group(2)
            return u in("Minute","Stunde") or (u=="Tag" and n<=21) or (u=="Woche" and n<=3)
    return False
def years(lines):
    for i,l in enumerate(lines):
        if l=="Reisezeitraum" and i>0:
            m=re.match(r'([A-Za-zä]{3})\w*\.? (\d{4}) - ([A-Za-zä]{3})\w*\.? (\d{4})',lines[i-1])
            if m:
                a=datetime.date(int(m.group(2)),MON.get(m.group(1).lower()[:3],1),1);b=datetime.date(int(m.group(4)),MON.get(m.group(3).lower()[:3],12),28)
                return a,b
    return None
def mkdate(dm,rng):
    d,m=[int(x) for x in dm.split(".")[:2]]
    for y in ([rng[0].year,rng[1].year] if rng else [TODAY.year,TODAY.year+1]):
        try: x=datetime.date(y,m,d)
        except ValueError: continue
        if not rng or (datetime.date(rng[0].year,rng[0].month,1)<=x<=rng[1]+datetime.timedelta(days=40)): return x
    return None
def parse(u):
    s=get(u)
    if not s: return []
    L=text(s)
    if not fresh(L): return []
    rng=years(L)
    title=""
    m=re.search(r'<h1[^>]*>(.*?)</h1>',s,re.S)
    if m: title=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',m.group(1)))).strip()
    hotel="";ort="";land=""
    for l in L:
        mm=re.match(r'Hotel:\s*(.+)',l)
        if mm and not hotel: hotel=mm.group(1).strip()
        mm=re.match(r'Ort:\s*(.+)',l)
        if mm and not ort: ort=mm.group(1).strip()
    if "," in ort: ort,land=[x.strip() for x in ort.split(",",1)]
    slug=u.rstrip("/").split("/")[-1]
    if not land:
        for tok in slug.split("-"):
            if tok in CC: land=CC[tok];break
    if land=="Deutschland" or not land: return []
    if re.search(r"(-flug|-fluege)$",slug) or re.search(r"Hin- (&|&amp;|und) Rückfl",title): return []
    if not ort:
        try: i=L.index("Ort");ort=L[i-1]
        except ValueError: ort=""
    out=[];cur=None;days=None;i=0
    while i<len(L):
        l=L[i]
        mm=re.match(r'Ab (.+?) nach (.+)$',l)
        if mm:
            cur=None
            for k,c,n in AP:
                if k in mm.group(1): cur=(c,n);break
            if i+1<len(L) and re.match(r'(\d+) Tage',L[i+1]): days=int(L[i+1].split()[0])
        dm=re.match(r'^(\d\d\.\d\d)\.?\s*[–-]\s*(\d\d\.\d\d)\.?$',l)
        if dm and cur and i+4<len(L) and L[i+1]=="Reisezeitraum" and L[i+3]=="Preis p.P." and L[i+4]=="Deal öffnen":
            pm=re.match(r'([\d.]+)\s*€',L[i+2])
            a=mkdate(dm.group(1),rng);b=mkdate(dm.group(2),rng)
            if pm and a and b and a>TODAY:
                if b<a: b=b.replace(year=b.year+1)
                n=(b-a).days
                out.append(dict(c=land,s="Urlaubstracker",h=(hotel+" + Flug") if hotel else title[:90],z=f"{ort or title}, {land}",a=f"{cur[1]} ({cur[0]})",t=f"{a:%d.%m.%Y}–{b:%d.%m.%Y}",d=f"{n+1} Tage / {n} Nächte",b="",x="Flug und Hotel getrennt buchen, ohne Transfer und Koffer",p=int(pm.group(1).replace(".","")),u=u,v=V))
            i+=5;continue
        i+=1
    # gleiche Termine nur einmal (billigster)
    best={}
    for d in out:
        k=(d["a"],d["t"])
        if k not in best or d["p"]<best[k]["p"]: best[k]=d
    return list(best.values())
if __name__=="__main__":
    links=set()
    for cat in ["kurztrip","lastminute"]:
        for p in range(1,16):
            u=f"https://www.urlaubstracker.de/reisen/{cat}/"+("" if p==1 else f"page/{p}/")
            s=get(u)
            if not s: break
            new={l for l in re.findall(r'href="(https://www\.urlaubstracker\.de/[a-z0-9-]+/)"',s) if not SKIP.search(l)}
            if not new-links and p>1: break
            links|=new
    print("Deal-Seiten",len(links),file=sys.stderr)
    with ThreadPoolExecutor(6) as ex: R=list(ex.map(parse,sorted(links)))
    D=[d for r in R for d in r]
    json.dump(D,open(OUT,"w"),ensure_ascii=False);print("Kurztrips",len(D),"aus",sum(1 for r in R if r),"Deals")

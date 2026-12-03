#!/usr/bin/env python3
"""Sammelt automatisch Angebote fuer die Urlaubs-Seite.
Lidl Reisen (Hotels + Pauschalreisen, gerendert mit Playwright) und fluege.de (Flugkatalog).
Ausgabe: JSON-Liste im DEALS-Format nach argv[1] (Standard /tmp/auto.json)."""
import sys,os,subprocess,json,re,html,datetime,collections,asyncio,urllib.request,unicodedata
from concurrent.futures import ThreadPoolExecutor
for m in ["airportsdata","babel"]:
    try: __import__(m)
    except ImportError: subprocess.run([sys.executable,"-m","pip","install","-q","--break-system-packages",m])
import airportsdata
from babel import Locale
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
OUT=sys.argv[1] if len(sys.argv)>1 else "/tmp/auto.json"
TODAY=datetime.date.today();V=TODAY.strftime("%d.%m.%Y")
NEAR={"FRA","HHN","LUX","SCN","CGN","DUS","FKB"}
ON={"FRA":"Frankfurt","HHN":"Frankfurt-Hahn","LUX":"Luxemburg","SCN":"Saarbrücken","CGN":"Köln/Bonn","DUS":"Düsseldorf","FKB":"Karlsruhe/Baden-Baden"}
def q(s): return (s or "").replace('"',"“").replace("'","’").replace("\\","")
def dd(x): d,m,y=x.split(".");return datetime.date(int(y),int(m),int(d))
SLUG={'aegypten':'Ägypten','albanien':'Albanien','argentinien':'Argentinien','australien':'Australien','belgien':'Belgien','brasilien':'Brasilien','bulgarien':'Bulgarien','cabo-verde':'Kap Verde','china':'China','costa-rica':'Costa Rica','daenemark':'Dänemark','deutschland':'Deutschland','dominikanische-republik':'Dominikanische Republik','estland':'Estland','finnland':'Finnland','frankreich':'Frankreich','griechenland':'Griechenland','grossbritannien':'GB','indien':'Indien','indonesien':'Indonesien','irland':'Irland','island':'Island','italien':'Italien','japan':'Japan','jordanien':'Jordanien','kanada':'Kanada','katar':'Katar','kenia':'Kenia','kroatien':'Kroatien','kuba':'Kuba','lettland':'Lettland','litauen':'Litauen','luxemburg':'Luxemburg','malaysia':'Malaysia','malediven':'Malediven','malta':'Malta','marokko':'Marokko','mauritius':'Mauritius','mexiko':'Mexiko','montenegro':'Montenegro','neuseeland':'Neuseeland','niederlande':'Niederlande','norwegen':'Norwegen','oesterreich':'Österreich','oman':'Oman','philippinen':'Philippinen','polen':'Polen','portugal':'Portugal','rumaenien':'Rumänien','schweden':'Schweden','schweiz':'Schweiz','serbien':'Serbien','singapur':'Singapur','slowakei':'Slowakei','slowenien':'Slowenien','spanien':'Spanien','sri-lanka':'Sri Lanka','suedafrika':'Südafrika','suedkorea':'Südkorea','tansania':'Tansania','thailand':'Thailand','tschechien':'Tschechien','tuerkei':'Türkei','tunesien':'Tunesien','ungarn':'Ungarn','vereinigte-arabische-emirate':'VAE','vereinigte-staaten':'USA','vietnam':'Vietnam','zypern':'Zypern','schottland':'Schottland','london':'England'}
HOTEL_SLUGS=[k for k in SLUG if k not in ('schottland','london')]+['grossbritannien/schottland','grossbritannien/london']
PAUSCH_SLUGS=['aegypten','albanien','bulgarien','cabo-verde','daenemark','dominikanische-republik','finnland','frankreich','griechenland','grossbritannien','indien','indonesien','irland','island','italien','japan','jordanien','kanada','kroatien','kuba','malediven','malta','marokko','mauritius','mexiko','montenegro','niederlande','norwegen','oesterreich','oman','portugal','schweden','spanien','sri-lanka','suedafrika','tansania','thailand','tuerkei','tunesien','vereinigte-arabische-emirate','vereinigte-staaten','vietnam','zypern','kenia','costa-rica','brasilien']
def gb(text):
    return "Schottland" if "Schottland" in text else ("Nordirland" if "Nordirland" in text else ("Wales" if "Wales" in text else "England"))
def board(r):
    for k,v in [("Ultra All","AI+"),("All-Inclusive","AI"),("All Inclusive","AI"),("Halbpension plus","HP+"),("Halbpension","HP"),("Vollpension","VP"),("Frühstück","FR"),("Ohne Verpflegung","OV"),("Selbstverpflegung","OV")]:
        if k.lower() in r.lower(): return v
    return ""
async def render(urls,par=4):
    from playwright.async_api import async_playwright
    res={}
    async with async_playwright() as p:
        b=await p.chromium.launch()
        sem=asyncio.Semaphore(par)
        async def one(u):
            async with sem:
                pg=await b.new_page(locale="de-DE",viewport={'width':1300,'height':2000})
                try:
                    await pg.goto(u,timeout=45000,wait_until="domcontentloaded");await pg.wait_for_timeout(6000)
                    for _ in range(4): await pg.mouse.wheel(0,3000);await pg.wait_for_timeout(700)
                    res[u]=await pg.evaluate('''()=>[...document.querySelectorAll('a[href*="/product/"]')].filter(a=>!/search/.test(a.href)).map(a=>{let el=a;for(let i=0;i<6&&el.parentElement&&el.innerText.length<60;i++)el=el.parentElement;return {u:a.href,t:el.innerText.replace(/\\s+/g," ").slice(0,400)}})''')
                except Exception as e: print("Lidl-Fehler",u,str(e)[:80],file=sys.stderr);res[u]=[]
                await pg.close()
        await asyncio.gather(*[one(u) for u in urls]);await b.close()
    return res
LOC_H=re.compile(r'^(?P<pre>.*?)\s+(?:\d{1,3}%\s+)?(?P<l1>[A-ZÄÖÜ][^\d]{1,40}?) - (?P<l2>[^\d]{1,70}?) - (?P<city>[^\d]+?)\s+(?P<a>\d\d\.\d\d\.\d{4})\s*-\s*(?P<b>\d\d\.\d\d\.\d{4})\s+(?P<room>.+?)\s+p\.P\.\s*ab\s*(?P<p>[\d.]+)\.-\s*(?P<pers>\d+)\s*Pers\.\s*/\s*(?P<n>\d+)\s*N(?:acht|ächte)')
LOC_P=re.compile(r'^(?P<pre>.*?)\s+(?:\d{1,3}%\s+)?(?P<l1>[A-ZÄÖÜ][^\d]{1,40}?) - (?P<l2>[^\d]{1,70}?) - (?P<city>[^\d]+?)\s+(?:(?P<desc>.*?)\s+)?(?P<a>\d\d\.\d\d\.\d{4})\s*-\s*(?P<b>\d\d\.\d\d\.\d{4})\s+(?P<room>.+?)\s+p\.P\.\s*ab\s*(?P<p>[\d.]+)\.-\s*(?P<pers>\d+)\s*Pers\.\s*/\s*(?P<n>\d+)\s*N(?:acht|ächte)')
def lidl(kind,slugs,per_country):
    urls=[f"https://www.lidl-reisen.de/{'hotel' if kind=='hotel' else 'pauschalreisen'}/{s}" for s in slugs]
    R=asyncio.run(render(urls));out=[]
    for u,items in R.items():
        slug=u.rstrip("/").split("/")[-1];seen=set();L=[]
        for it in items:
            k=it["u"].split("?")[0]
            if k in seen: continue
            seen.add(k);m=(LOC_H if kind=='hotel' else LOC_P).search(it["t"])
            if not m or m.group("pers")!="2": continue
            try: a=dd(m.group("a"))
            except: continue
            if a<=TODAY: continue
            pre=re.sub(r'^\s*(Top-Angebot\s+)?(Hotel|Pauschalreise|Rundreise|Städtereise)?\s*','',m.group("pre"))
            pre=re.sub(r'(©\S+\s*)+','',pre).strip(" -–")
            c=SLUG[slug];c=gb(m.group("l1")+m.group("l2")+pre) if c=="GB" else c
            city=m.group("city").split(",")[0].strip()
            if "!" in city or len(city)>40: continue
            if kind=="hotel" and (" - " in pre or not pre): continue
            if len(pre)>90: pre=pre[:88]+"…"
            n=int(m.group("n"));p=int(m.group("p").replace(".",""));room=m.group("room")
            if kind=="hotel":
                d=dict(y="hotel",c=c,s="Lidl Reisen",h=q(pre),z=f"{q(city)}, {c}",t=f'{m.group("a")}–{m.group("b")}',d=f"{n} Nacht" if n==1 else f"{n} Nächte",b=board(room),x=q("nur Hotel, ohne Flug · "+re.sub(r'\s+(Frühstück|Halbpension|Vollpension|All-?\s?Inclusive|Ohne Verpflegung).*','',room).strip())[:90],p=p,u=it["u"],v=V,_r=p/n)
            else:
                if "Flug" not in room: continue
                d=dict(c=c,s="Lidl Reisen",h=q(pre),z=f"{q(city)}, {c}",a="",t=f'{m.group("a")}–{m.group("b")}',d=f"{n+1} Tage / {n} Nächte",b=board(room),x=q(("inkl. Flug"+(" und Transfer" if "Transfer" in room else ""))+" · "+re.sub(r'\s*Inkl\..*$','',room).strip())[:90],p=p,u=it["u"],v=V,_r=p)
            L.append(d)
        L.sort(key=lambda d:d["_r"]);out+=L[:per_country]
    for d in out: d.pop("_r",None)
    print(kind,len(out),file=sys.stderr);return out
# ---------- fluege.de ----------
RX=re.compile(r'Route</label>\s*([^<]+?)\s*</td>\s*<td>\s*<label[^>]*>Datum</label>\s*([0-9.]+\s*-\s*[0-9.]+)\s*</td>\s*<td>\s*<label[^>]*>Airline</label>\s*([^<]*?)\s*</td>.*?ab(?:&nbsp;|\s)*([0-9.]+,[0-9]{2})',re.S)
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=25).read().decode("utf-8","ignore")
    except Exception: return ""
AL={"FR":"Ryanair","U2":"easyJet","EW":"Eurowings","LH":"Lufthansa","W6":"Wizz Air","DE":"Condor","TK":"Turkish Airlines","PC":"Pegasus","XQ":"SunExpress","VY":"Vueling","LX":"Swiss","KL":"KLM","AF":"Air France","BA":"British Airways","LG":"Luxair","IB":"Iberia","TP":"TAP Air Portugal","OS":"Austrian","LO":"LOT","SK":"SAS","AY":"Finnair","EK":"Emirates","QR":"Qatar Airways","EY":"Etihad","UA":"United","AA":"American Airlines","DL":"Delta","AC":"Air Canada","ET":"Ethiopian","MS":"EgyptAir","A3":"Aegean","AZ":"ITA Airways","SN":"Brussels Airlines","HV":"Transavia","X3":"TUIfly","WK":"Edelweiss","SQ":"Singapore Airlines","TG":"Thai Airways","KE":"Korean Air","NH":"ANA","JL":"Japan Airlines","BT":"airBaltic","FI":"Icelandair","EI":"Aer Lingus","DY":"Norwegian","D8":"Norwegian","V7":"Volotea","SM":"Air Cairo","LS":"Jet2","BY":"TUI Airways","2W":"World2fly","PK":"PIA","AI":"Air India","CA":"Air China","MU":"China Eastern","CZ":"China Southern"}
WARN={"SY","AF","IQ","YE","LY","SD","SS","SO","ML","BF","NE","BY","RU","UA","HT","VE","IR","CF","KP","LB","IL","PS","CD","ER","MM","NG","CM","TD"}
SCOT={"EDI","GLA","ABZ","INV","PIK"}
def flights():
    A=airportsdata.load('IATA');L=Locale('de')
    SPEC={"AE":"VAE","US":"USA","KR":"Südkorea","CZ":"Tschechien","DO":"Dominikanische Republik","CV":"Kap Verde","MO":"Macau","HK":"Hongkong"}
    seen=set();pages={}
    lvl=["https://www.fluege.de/Katalog/Europa/Flug-292","https://www.fluege.de/Katalog/Flug-und-Fluege/Sitemap-2435"]
    for depth in range(3):
        todo=[u for u in lvl if u not in seen]
        with ThreadPoolExecutor(6) as ex: res=list(ex.map(get,todo))
        nxt=set()
        for u,s in zip(todo,res):
            seen.add(u);pages[u]=s
            for l in set(re.findall(r'href="(https://www\.fluege\.de/Katalog/[^"/]+/Flug-(?:von-nach-)?\d+)"',s)):
                if "von-nach" in l:
                    if re.search(r'/Katalog/(Frankfurt|Duesseldorf|Koeln|Luxemburg|Saarbruecken|Karlsruhe|Hahn)-',l): nxt.add(l)
                else: nxt.add(l)
        lvl=[u for u in nxt if u not in seen][:600]
    rows=[]
    for u,s in pages.items():
        for m in RX.finditer(s):
            r=html.unescape(m.group(1)).replace("\xa0"," ");c=re.findall(r'\(([A-Z]{3})\)',r)
            if len(c)!=2 or c[0] not in NEAR: continue
            try:
                a,b=m.group(2).replace(" ","").split("-");da,db=dd(a),dd(b)
            except: continue
            if da<=TODAY or db<=da: continue
            p=float(m.group(4).replace(".","").replace(",","."))
            if p>1500 or p<15: continue
            ap=A.get(c[1])
            if not ap or ap["country"]=="DE" or ap["country"] in WARN or ap["country"]=="LU": continue
            iso=ap["country"]
            cn=("Schottland" if c[1] in SCOT else ("Nordirland" if c[1] in {"BFS","BHD"} else "England")) if iso=="GB" else (SPEC.get(iso) or L.territories.get(iso,iso))
            dcity=re.sub(r'\s*\(.*','',re.split(r'\)\s*-\s*',r,maxsplit=1)[1]).strip()
            rows.append(dict(o=c[0],dst=c[1],c=cn,city=dcity,a=a,b=b,al=m.group(3).strip(),p=int(round(p)),u=u))
    uniq={};[uniq.setdefault((r["o"],r["dst"],r["a"],r["b"]),r) for r in rows]
    by=collections.defaultdict(list)
    for r in uniq.values(): by[(r["o"],r["dst"])].append(r)
    routes={k:sorted(v,key=lambda r:r["p"])[:2] for k,v in by.items()}
    bycity=collections.defaultdict(list)
    for (o,d),v in routes.items(): bycity[d].append((v[0]["p"],o,v))
    out=[]
    for d,L2 in bycity.items():
        for _,o,v in sorted(L2)[:2]:
            for r in v:
                aln=", ".join(AL.get(x.strip(),x.strip()) for x in r["al"].split(",") if x.strip()) or "Airline siehe Anbieter"
                out.append(dict(y="flug",o=r["o"],dst=r["dst"],cab="economy",c=r["c"],s="fluege.de",h=f'{ON[r["o"]]} → {q(r["city"])}',z=f'{q(r["city"])}, {r["c"]}',a=f'{ON[r["o"]]} ({r["o"]})',t=f'{r["a"]}–{r["b"]}',d="Hin- und Rückflug, Economy",x=f'{aln} (über fluege.de)',p=r["p"],u=r["u"],v=V))
    print("flug",len(out),file=sys.stderr);return out
if __name__=="__main__":
    D=[]
    try: D+=flights()
    except Exception as e: print("fluege.de fehlgeschlagen",e,file=sys.stderr)
    try: D+=lidl("hotel",HOTEL_SLUGS,10)
    except Exception as e: print("Lidl Hotels fehlgeschlagen",e,file=sys.stderr)
    try: D+=lidl("pauschal",PAUSCH_SLUGS,10)
    except Exception as e: print("Lidl Pauschal fehlgeschlagen",e,file=sys.stderr)
    try:
        import urlaubstracker as UT,re as _re
        links=set()
        for cat in ["kurztrip","lastminute"]:
            for p in range(1,16):
                u=f"https://www.urlaubstracker.de/reisen/{cat}/"+("" if p==1 else f"page/{p}/")
                s=UT.get(u)
                if not s: break
                new={l for l in _re.findall(r'href="(https://www\.urlaubstracker\.de/[a-z0-9-]+/)"',s) if not UT.SKIP.search(l)}
                if not new-links and p>1: break
                links|=new
        with ThreadPoolExecutor(6) as ex: R=list(ex.map(UT.parse,sorted(links)))
        ut=[d for r in R for d in r];print("urlaubstracker",len(ut),file=sys.stderr);D+=ut
    except Exception as e: print("Urlaubstracker fehlgeschlagen",e,file=sys.stderr)
    json.dump(D,open(OUT,"w"),ensure_ascii=False);print("gesamt",len(D))

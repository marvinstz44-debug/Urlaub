// node build_block.js <index.html> <auto.json> <manual.json> <out_block.txt> <STAND>
// auto.json: Ergebnis von scrape.py; manual.json: von Hand (WebFetch) gesammelte Angebote im selben Format.
const fs=require("fs");const [,,html,autoF,manF,outF,stand]=process.argv;
const s=fs.readFileSync(html,"utf8");
const phs=s.indexOf("const PH=[");const PH=eval(s.slice(phs+9,s.indexOf("];",phs)+1));
const CM=JSON.parse(fs.readFileSync(__dirname+"/country_photos.json","utf8"));
const A=JSON.parse(fs.readFileSync(autoF,"utf8"));const M=fs.existsSync(manF)?JSON.parse(fs.readFileSync(manF,"utf8")):[];
const key=d=>d.y==="flug"?[d.o,d.dst,d.t].join("|"):(d.u||d.k||"")+"|"+d.t;
const seen=new Set();const D=[];for(const d of [...M,...A]){const k=key(d);if(seen.has(k))continue;seen.add(k);D.push(d)}
for(const d of D){if(d.f||PH.some(([r,f])=>f&&r.test(d.z+" "+d.h)))continue;if(CM[d.c]){d.f=CM[d.c];d.fc="Symbolfoto "+d.c}}
const ord=["y","o","dst","cab","c","s","h","z","a","t","d","b","x","p","g","u","k","v","f","fc"];
const ser=d=>"{"+ord.filter(k=>d[k]!==undefined&&d[k]!==null&&d[k]!=="").map(k=>k+":"+(typeof d[k]==="number"?d[k]:JSON.stringify(d[k]))).join(",")+"}";
fs.writeFileSync(outF,"/*DEALS_START*/\nconst STAND = \""+stand+"\";\nconst DEALS = [\n"+D.map(ser).join(",\n")+"\n];\n/*DEALS_END*/");
console.log("Angebote",D.length);

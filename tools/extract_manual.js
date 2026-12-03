// node extract_manual.js <index.html> <out.json>  -> alle Angebote, die NICHT automatisch (fluege.de / Lidl Reisen) kommen
const fs=require("fs");const s=fs.readFileSync(process.argv[2],"utf8");
const b=s.slice(s.indexOf("/*DEALS_START*/"),s.indexOf("/*DEALS_END*/"));
const D=eval(b.slice(b.indexOf("const DEALS")+13).replace(/;\s*$/,""));
const M=D.filter(d=>d.s!=="fluege.de"&&d.s!=="Lidl Reisen"&&!(d.s==="Urlaubstracker"&&d.y!=="hotel"));
fs.writeFileSync(process.argv[3],JSON.stringify(M,null,0));console.log("manuell",M.length,"von",D.length);

// Tools pages: stock search, watchlist, events, calculators, mutual funds, learn.
function gk(o){for(var i=1;i<arguments.length;i++){var v=o[arguments[i]];if(v!==undefined&&v!==null&&v!=="")return v}return""}

function num(v){return isNaN(v)||v===""?v:f(v,0)}
// ---------- Stocks: search + detail ----------
function stocksPage(){app.innerHTML='<div class="c"><h2>Stock search</h2><input class="i" id="q" placeholder="Company ka naam likhein (jaise Reliance)"><div id="res" style="margin-top:8px"></div></div>';var t;
 $("q").oninput=function(){clearTimeout(t);var q=this.value.trim();if(q.length<2){$("res").innerHTML="";return}t=setTimeout(function(){get("/api/search?q="+encodeURIComponent(q)).then(function(r){$("res").innerHTML=Array.isArray(r)&&r.length?r.map(function(x){return'<div class="row"><a class="l" href="#/stock/'+encodeURIComponent(x.symbol)+'">'+x.name+'</a><span class="m">'+x.symbol+'</span></div>'}).join(""):'<div class="m">Kuch nahi mila.</div>'})},350)}}
async function wlPage(){const top=H1("Watchlist","Apne stocks save karo aur ek jagah unke prices dekho. Prices delayed hai.");
 if(!user)return app.innerHTML=top+'<div class="card mut">Watchlist ke liye Google se login karein.</div>';
 const r=await sb.from("watchlist").select("*").order("id",{ascending:false});
 if(r.error)return app.innerHTML=top+`<div class="card mut">Watchlist load nahi hui: ${esc(r.error.message)}</div>`;
 const rows=r.data||[];app.innerHTML=top+'<div class="card"><input class="i" id="wq" placeholder="Stock add karne ke liye naam likhein (jaise Reliance)" style="max-width:420px"><div id="wr"></div></div><div class="card" id="wl"><div class="mut">Loading…</div></div>';
 let tm;$("wq").oninput=function(){clearTimeout(tm);const q=this.value.trim();if(q.length<2){$("wr").innerHTML="";return}tm=setTimeout(()=>get("/api/search?q="+encodeURIComponent(q)).then(l=>{$("wr").innerHTML=Array.isArray(l)&&l.length?l.slice(0,6).map(x=>`<div class="kv"><span><b>${esc(x.name)}</b> <span class="mut s">${esc(x.symbol)}</span></span><button class="chip" data-a="${encodeURIComponent(x.symbol)}" data-n="${encodeURIComponent(x.name)}">+ Add</button></div>`).join(""):'<div class="mut s">Kuch nahi mila.</div>';
  $("wr").querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>sb.from("watchlist").insert({symbol:decodeURIComponent(b.dataset.a),name:decodeURIComponent(b.dataset.n)}).then(x=>x.error&&x.error.code!="23505"?alert(x.error.message):wlPage()))}),350)};
 if(!rows.length)return $("wl").innerHTML='<div class="mut">Abhi khali hai. Upar se stock search karke add karein.</div>';
 const q=await get("/api/quotes?symbols="+rows.map(x=>encodeURIComponent(x.symbol)).join(","));
 $("wl").innerHTML=tbl(["Stock","Price","Change",""],rows.map(x=>{const d=q&&q[x.symbol];return[`<a class="l" href="#/stock/${encodeURIComponent(x.symbol)}"><b>${esc(x.name||x.symbol)}</b></a><small>${esc(x.symbol)}</small>`,d?"₹"+f(d.v):"-",d?`<span class="${cl(d.p)}">${sg(d.p)}%</span>`:"-",`<button class="chip" data-d="${x.id}">✕</button>`]}),[1,2])+'<div class="mut s" style="margin-top:8px">Delayed prices, Yahoo Finance.</div>';
 $("wl").querySelectorAll("[data-d]").forEach(b=>b.onclick=()=>sb.from("watchlist").delete().eq("id",b.dataset.d).then(wlPage))}
// ---------- Events: holidays / results / corporate actions ----------
function evPage(){let CT="All",RG="upcoming",SQ="";
 app.innerHTML=H1("Corporate actions, results and holidays","Dividend, bonus, split and rights issue dates, upcoming results and market holidays, from NSE.")+'<div class="card"><div class="tabs" id="et"></div><div id="ef"></div><div id="eb"><div class="m">Loading…</div></div></div>';
 const ca=async()=>{$("ef").innerHTML=`<div class="chips" style="margin:8px 0">${[["upcoming","Upcoming 45 days"],["past","Last 30 days"]].map(r=>`<button class="chip ${r[0]==RG?"on":""}" data-rg="${r[0]}">${r[1]}</button>`).join("")}<input class="i" id="cq" placeholder="Company ya symbol" style="max-width:220px" value="${esc(SQ)}"></div><div class="tabs" id="ct"></div>`;
  $("ef").querySelectorAll("[data-rg]").forEach(b=>b.onclick=()=>{RG=b.dataset.rg;ca()});$("eb").innerHTML='<div class="m">Loading…</div>';
  let a;try{a=await get("/api/actions?range="+RG)}catch(e){a=null}
  const rows=()=>{const q=SQ.trim().toLowerCase(),L=(Array.isArray(a)?a:[]).filter(x=>(CT=="All"||x.type==CT)&&(!q||(x.symbol+" "+x.company).toLowerCase().includes(q)));
   $("eb").innerHTML=!Array.isArray(a)||!a.length?'<div class="m">Data abhi available nahi hai.</div>':(L.length?tbl(["Company","Action","Ex-date","Record date"],L.slice(0,150).map(x=>[`<a class="l" href="#/stock/${encodeURIComponent(x.symbol+".NS")}"><b>${esc(x.symbol)}</b></a><small>${esc(x.company)}</small>`,`<span class="pill u">${esc(x.type)}</span> ${esc(x.subject)}`,dfmt(x.ex),dfmt(x.rec)]),[2,3]):'<div class="m">Kuch nahi mila.</div>')+`<div class="mut s" style="margin-top:8px">Source: NSE. ${RG=="past"?"Ex-dates in the last 30 days, latest first.":"Ex-dates in the next 45 days, earliest first."} Showing ${Math.min(150,L.length)} of ${L.length}. Dividend ya bonus ke liye shares ex-date se pehle khareedne padte hai.</div>`};
  tabs($("ct"),["All","Dividend","Bonus","Split","Rights","Buyback","Merger","Demerger","Other"],z=>{CT=z;rows()},CT);$("cq").oninput=function(){SQ=this.value;rows()};rows()};
 const show=async k=>{$("ef").innerHTML="";if(k=="Corporate actions")return ca();$("eb").innerHTML='<div class="m">Loading…</div>';let a;try{a=await get(k=="Holidays"?"/api/holidays":"/api/results")}catch(e){a=null}
  if(!Array.isArray(a)||!a.length)return $("eb").innerHTML='<div class="m">Data abhi available nahi hai.</div>';
  $("eb").innerHTML=k=="Holidays"?tbl(["Holiday","Date","Day"],a.map(x=>[esc(gk(x,"description")),esc(gk(x,"tradingDate")),esc(gk(x,"weekDay"))])):tbl(["Company","Board meeting"],a.slice(0,80).map(x=>[`<b>${esc(gk(x,"symbol"))}</b><small>${esc(gk(x,"company"))}</small>`,esc(gk(x,"date"))]),[1])+'<div class="mut s" style="margin-top:8px">Source: NSE board meeting calendar.</div>'};
 tabs($("et"),["Corporate actions","Results","Holidays"],show);show("Corporate actions")}
// ---------- Calculators ----------
var CALCS={
"SIP":{f:[["a","Monthly SIP (₹)",10000],["r","Expected return (% / year)",12],["y","Years",10]],c:function(v){var i=v.r/1200,n=v.y*12,fv=v.a*((Math.pow(1+i,n)-1)/i)*(1+i);return[["Invested",v.a*n],["Gains",fv-v.a*n],["Future value",fv]]}},
"Lumpsum":{f:[["a","Amount (₹)",100000],["r","Expected return (% / year)",12],["y","Years",10]],c:function(v){var fv=v.a*Math.pow(1+v.r/100,v.y);return[["Invested",v.a],["Gains",fv-v.a],["Future value",fv]]}},
"CAGR":{f:[["i","Initial value (₹)",100000],["e","Final value (₹)",200000],["y","Years",5]],c:function(v){return[["CAGR (%)",(Math.pow(v.e/v.i,1/v.y)-1)*100]]}},
"Brokerage":{f:[["b","Buy price (₹)",100],["s","Sell price (₹)",105],["q","Quantity",100],["t","Type",0,["Delivery","Intraday"]],["k","Brokerage per order (₹)",20]],c:function(v){var I=v.t==1,tb=v.b*v.q,ts=v.s*v.q,tu=tb+ts,br=2*v.k,stt=I?ts*0.00025:tu*0.001,tx=tu*0.0000297,se=tu*0.000001,st=tb*(I?0.00003:0.00015),gst=(br+tx+se)*0.18,tot=br+stt+tx+se+st+gst;return[["Brokerage",br],["STT",stt],["Exchange + SEBI",tx+se],["Stamp duty",st],["GST",gst],["Total charges",tot],["Net profit / loss",(ts-tb)-tot]]},note:"Approx. rates (NSE equity). Charges badalte rehte hai, apne broker ka contract note final maanein."},
"Margin":{f:[["p","Price (₹)",1000],["q","Quantity",100],["l","Leverage (x)",5]],c:function(v){var e=v.p*v.q;return[["Total value",e],["Margin required",e/v.l]]},note:"Leverage aapke broker aur stock pe depend karta hai."}};
function calcPage(){app.innerHTML='<div class="c"><div class="tabs" id="ct"></div><div id="cb"></div></div>';
 function show(k){if(k=="SIP")return sipView();var C=CALCS[k];$("cb").innerHTML=C.f.map(function(x){return'<div class="fld"><label>'+x[1]+'</label>'+(x[3]?'<select class="i" id="f_'+x[0]+'">'+x[3].map(function(o,n){return'<option value="'+n+'">'+o+'</option>'}).join("")+'</select>':'<input class="i" type="number" id="f_'+x[0]+'" value="'+x[2]+'">')+'</div>'}).join("")+'<div id="out"></div>'+(C.note?'<div class="m">'+C.note+'</div>':"");
  function run(){var v={};C.f.forEach(function(x){v[x[0]]=+$("f_"+x[0]).value});$("out").innerHTML=C.c(v).map(function(r){return'<div class="row"><span>'+r[0]+'</span><b>'+(r[0].indexOf("%")>0?f(r[1])+"%":"₹"+f(r[1],0))+'</b></div>'}).join("")}
  [].forEach.call($("cb").querySelectorAll(".i"),function(e){e.oninput=run;e.onchange=run});run()}
 tabs($("ct"),Object.keys(CALCS),show);show("SIP")}
// ---------- Learn ----------
var ART=[["Demat account kya hai?","Demat account me aapke shares electronic form me rehte hai, jaise bank account me paise. Isse shares kharidne, bechne aur rakhne ke liye PAN, Aadhaar aur bank account chahiye. Account kholna online hota hai (e-KYC)."],
["SIP kya hai?","SIP (Systematic Investment Plan) me aap har mahine ek tay raqam mutual fund me lagate ho. Isse market ke upar-neeche ka average mil jata hai aur investment ki aadat banti hai. Calculators page pe SIP ka estimate dekh sakte ho."],
["IPO me apply kaise karein?","IPO ka matlab company ke shares pehli baar public ko bechna. Apne broker app me UPI ID ke saath bid lagate hai (ASBA), paisa tab tak sirf block rehta hai. Allotment ke baad shares demat me aate hai, warna paisa unblock ho jata hai. Price band aur lot size pehle check karein."],
["Nifty aur Sensex kya hai?","Nifty 50 NSE ki top 50 badi companies ka index hai, aur Sensex BSE ki top 30 companies ka. Ye batate hai ki market ka overall mood kaisa hai."],
["Investment me risk","Shares aur mutual funds ka daam upar-neeche hota hai aur paisa doobne ka risk hota hai. Sirf wahi paisa lagayein jo aapko kuch saalon tak chahiye na ho, aur ek hi jagah sab paisa na lagayein."]];
function learnPage(){app.innerHTML='<div class="c"><h2>Learn</h2>'+ART.map(function(a){return'<details><summary>'+a[0]+'</summary><p class="m" style="font-size:14px">'+a[1]+'</p></details>'}).join("")+'<div class="m">Sirf educational jaankari, investment salah nahi.</div></div>'}

// ---------- Better SIP calculator ----------
function sipView(){const B=$("cb"),F=[["a","Monthly SIP (₹)",10000,500,200000,500],["r","Expected return (% per year)",12,1,30,.5],["y","Time period (years)",10,1,40,1],["s","Yearly step-up (%)",0,0,25,1],["i","Inflation (% per year)",0,0,10,.5]];
 B.innerHTML='<div class="grid e2" style="margin:0"><div>'+F.map(x=>`<div class="fld"><label style="display:flex;justify-content:space-between;align-items:center;gap:8px"><span>${x[1]}</span><input class="i" type="number" id="n_${x[0]}" value="${x[2]}" style="width:120px;min-width:0;padding:5px 8px"></label><input type="range" id="g_${x[0]}" min="${x[3]}" max="${x[4]}" step="${x[5]}" value="${x[2]}"></div>`).join("")+'</div><div id="sr"></div></div>';
 const v=k=>+$("n_"+k).value||0;
 const run=()=>{let sip=v("a"),n=Math.round(v("y")*12),i=v("r")/1200,bal=0,inv=0;const Y=[];
  for(let m=1;m<=n;m++){if(m>1&&(m-1)%12==0)sip*=1+v("s")/100;bal=(bal+sip)*(1+i);inv+=sip;if(m%12==0)Y.push([m/12,inv,bal])}
  const gain=bal-inv,real=bal/Math.pow(1+v("i")/100,v("y")),mx=Math.max(...Y.map(y=>y[2]),1),w=600/Math.max(1,Y.length),
  bars=Y.map((y,k)=>{const h1=y[1]/mx*165,h2=(y[2]-y[1])/mx*165;return`<rect x="${(k*w+w*.15).toFixed(1)}" y="${(175-h1).toFixed(1)}" width="${(w*.7).toFixed(1)}" height="${h1.toFixed(1)}" fill="var(--ac)" opacity=".55"/><rect x="${(k*w+w*.15).toFixed(1)}" y="${(175-h1-h2).toFixed(1)}" width="${(w*.7).toFixed(1)}" height="${h2.toFixed(1)}" fill="var(--up)"/>`}).join("");
  $("sr").innerHTML=`<div class="mut s">Total value after ${v("y")} years</div><div class="big">₹${f(bal,0)}</div>
   <div class="kv"><span><span class="dot" style="background:var(--ac);opacity:.55"></span>Invested amount</span><b>₹${f(inv,0)}</b></div><div class="kv"><span><span class="dot" style="background:var(--up)"></span>Estimated returns</span><b>₹${f(gain,0)}</b></div>
   ${v("i")>0?`<div class="kv"><span>Value in today's money (after inflation)</span><b>₹${f(real,0)}</b></div>`:""}
   <svg viewBox="0 0 600 180" preserveAspectRatio="none" class="ch" style="height:180px;margin-top:10px">${bars}</svg><div class="kv" style="border:0;padding:2px 0"><span class="mut s">Year 1</span><span class="mut s">Year ${v("y")}</span></div>
   <details><summary>Year by year</summary>${tbl(["Year","Invested","Value"],Y.map(y=>[y[0],"₹"+f(y[1],0),"₹"+f(y[2],0)]),[1,2])}</details><div class="mut s" style="margin-top:8px">Illustration only. Returns are not guaranteed; actual returns vary with the market. Taxes and fund charges are not included.</div>`};
 F.forEach(x=>{const nI=$("n_"+x[0]),g=$("g_"+x[0]);nI.oninput=()=>{g.value=nI.value;run()};g.oninput=()=>{nI.value=g.value;run()}});run()}
// ---------- Full disclaimer ----------
function disclaimerPage(){app.innerHTML=H1("Disclaimer","Please read this before using the website.")+`<div class="card">${[
 ["Not investment advice","Bhati Investment is an Authorised Person of Angel One Ltd. (AP code: ______). It is not a SEBI-registered investment adviser or research analyst. Everything on this website is general market information and tools. Nothing here is investment advice, research, or a recommendation or solicitation to buy, sell or hold any security."],
 ["Market risk","Investments in securities markets, mutual funds and derivatives are subject to market risks. You can lose some or all of your money. Past performance is not a guide to future returns. Read all scheme-related and offer documents carefully. Take your own decision or speak to a SEBI-registered adviser."],
 ["Futures and options","Trading futures and options is high risk. Selling options can lose far more than the premium received. SEBI's own study of FY2022 to FY2024 found that about 9 in 10 individual traders in equity F&O made a net loss."],
 ["Data","Prices and data are delayed and come from public sources (NSE, Yahoo Finance, RSS feeds, mutual fund NAV data) without any warranty of accuracy, completeness or timeliness. They may be wrong or late. Always check the official exchange or company filings before you act. Headlines belong to their publishers."],
 ["Calculators and strategy builder","These are illustrations based on the numbers you enter. They leave out brokerage, taxes, charges and slippage, and are not forecasts or recommendations."],
 ["IPOs","Allotment, refund and listing dates marked as expected follow SEBI's T+3 timeline and may change. Confirm the final dates with the issuer, the registrar and the exchange."],
 ["Third parties","Account opening, trading and related services are provided by Angel One Ltd. under its own terms. Links to other websites are for convenience; we do not control or endorse their content."]
 ].map(x=>`<h2>${x[0]}</h2><p class="mut">${x[1]}</p>`).join("")}</div>`}

// ---- SETUP: apni values yaha daalein ----
var SUPA_URL="https://amzzfyqyrrniiuebistx.supabase.co", SUPA_KEY="sb_publishable_R57nAE9c3An_B-Q9TIZWIA_B3aN4gQT";          // Supabase: Project Settings > API
var WA="917742411438";                 // apna WhatsApp number (country code ke saath, bina +)
// -----------------------------------------
var sb=SUPA_URL?supabase.createClient(SUPA_URL,SUPA_KEY,{auth:{flowType:"pkce"}}):null,user=null,cache={},app=document.getElementById("app");
function $(i){return document.getElementById(i)}
function f(n,d){return Number(n).toLocaleString("en-IN",{minimumFractionDigits:d==null?2:d,maximumFractionDigits:d==null?2:d})}
function cl(n){return n<0?"dn":"up"}
function sg(n){return(n>0?"+":"")+f(n)}
function err(){return'<div class="card mut">Data abhi available nahi hai. Thodi der baad refresh karein (ya /api/health kholkar dekhein).</div>'}
function get(u){var c=cache[u];if(c&&Date.now()-c.t<300000)return Promise.resolve(c.d);return fetch(u).then(function(r){return r.json()}).then(function(d){cache[u]={t:Date.now(),d:d};return d})}
function pd(s){if(!s)return null;var M={jan:0,feb:1,mar:2,apr:3,may:4,jun:5,jul:6,aug:7,sep:8,oct:9,nov:10,dec:11},p=String(s).split(/[-\/ ]/);if(p[0].length==4)return new Date(+p[0],+p[1]-1,+p[2]);var m=isNaN(p[1])?M[p[1].toLowerCase().slice(0,3)]:+p[1]-1;return new Date(+p[2],m,+p[0])}
function tabs(el,names,cb,def){el.innerHTML=names.map(function(n,i){return'<button class="'+((def?n==def:i==0)?"on":"")+'">'+n+'</button>'}).join("");[].forEach.call(el.children,function(b){b.onclick=function(){[].forEach.call(el.children,function(x){x.className=""});b.className="on";cb(b.textContent)}})}
var NAV=[["#/markets","Markets"],["#/ipo","IPO"],["#/ipo/sme","SME IPO"],["#/index/%5ENSEI","Nifty today"],["#/index/%5ENSEBANK","Bank Nifty"],["#/index/%5EBSESN","Sensex today"],["https://directmate.in","Trading Journal"],["#/options","Option chain"],["#/screener","Screener"],["#/fii","FII & DII"],["#/trendlyne","Trendlyne"],["#/stocks","Stocks"],["#/watchlist","Watchlist"],["#/events","Corporate actions"],["#/calculators","Calculators"],["#/funds","Mutual funds"],["#/learn","Learn"]];
function navUI(h){$("nav").innerHTML=NAV.map(function(n){var on=h==n[0]||(n[0]=="#/ipo"&&h.indexOf("#/ipo")==0&&h!="#/ipo/sme")||(n[0]=="#/stocks"&&h.indexOf("#/stock/")==0)||(n[0]=="#/options"&&h.indexOf("#/options")==0);return'<a href="'+n[0]+'"'+(n[0].indexOf("http")==0?' target="_blank" rel="noopener"':'')+' class="'+(on?"on":"")+'">'+n[1]+(n[0].indexOf("http")==0?' ↗':'')+'</a>'}).join("")}
function route(){var h=location.hash||"#/",p=h.slice(2).split("/"),arg=decodeURIComponent(p.slice(1).join("/"));scrollTo(0,0);navUI(h);app.innerHTML='<div class="card mut">Loading…</div>';
 var R={"":home,markets:markets,index:function(){return indexPage(arg)},stock:function(){return stockPage(arg)},ipo:function(){return ipoPage(arg)},stocks:stocksPage,watchlist:wlPage,events:evPage,calculators:calcPage,funds:fundsPage,fund:function(){return fundPage(arg)},learn:learnPage,admin:adminPage,options:function(){return optionsPage(arg)},disclaimer:disclaimerPage,screener:screenerPage,fii:fiiPage,trendlyne:function(){return trendlynePage(arg)},about:aboutPage,privacy:privacyPage,terms:termsPage,contact:contactPage};
 Promise.resolve().then(R[p[0]]||home).catch(function(){app.innerHTML=err()})}
var isAdm=false;
function initials(n){var p=String(n||"").trim().split(/\s+/);return((p[0]||"?")[0]+(p.length>1?p[p.length-1][0]:"")).toUpperCase()}
function login(){if(!sb)return alert("Pehle app.js me SUPA_URL aur SUPA_KEY daalein (README dekhein).");sb.auth.signInWithOAuth({provider:"google",options:{redirectTo:location.href.split("#")[0]}}).then(function(r){if(r.error)alert("Login error: "+r.error.message)})}
function chkAdmin(){isAdm=false;if(sb&&user)sb.rpc("is_admin").then(function(r){if(r.data){isAdm=true;authUI()}})}
function authUI(){if(!user){$("auth").innerHTML='<button class="btn" id="li">Log in</button>';$("li").onclick=login;return}
 var m=user.user_metadata||{},nm=m.full_name||m.name||(user.email||"").split("@")[0];
 $("auth").innerHTML='<div class="um" id="um"><button class="ub" id="ub"><span class="av">'+esc(initials(nm))+'</span><span class="un">'+esc(nm.split(" ")[0])+'</span></button><div class="umenu"><div class="uh"><b>'+esc(nm)+'</b><div class="mut s">'+esc(user.email||"")+'</div></div><a href="#/watchlist">My watchlist</a><a href="#/ipo/allotment">My IPOs</a>'+(isAdm?'<a href="#/admin">Admin dashboard</a>':'')+'<a href="#" id="lo">Logout</a></div></div>';
 $("ub").onclick=function(e){e.stopPropagation();$("um").classList.toggle("open")};$("um").onclick=function(e){if(e.target.tagName=="A")$("um").classList.remove("open")};
 $("lo").onclick=function(e){e.preventDefault();sb.auth.signOut().then(function(){user=null;isAdm=false;authUI();route()})}}
document.addEventListener("click",function(){var u=document.getElementById("um");if(u)u.classList.remove("open")});
function start(){
 var T=localStorage.getItem("th")||(matchMedia("(prefers-color-scheme:dark)").matches?"dark":"light");document.documentElement.setAttribute("data-theme",T);
 $("th").onclick=function(){T=T=="dark"?"light":"dark";localStorage.setItem("th",T);document.documentElement.setAttribute("data-theme",T)};
 var t,gs=$("gs"),r=$("gsr");gs.oninput=function(){clearTimeout(t);var q=gs.value.trim();if(q.length<2){r.style.display="none";return}t=setTimeout(function(){get("/api/search?q="+encodeURIComponent(q)).then(function(a){r.innerHTML=Array.isArray(a)&&a.length?a.map(function(x){return'<a href="#/stock/'+encodeURIComponent(x.symbol)+'"><b>'+x.name+'</b><span class="mut s">'+x.symbol+'</span></a>'}).join(""):'<a><span class="mut">Kuch nahi mila</span></a>';r.style.display="block"})},350)};
 document.addEventListener("click",function(e){if(!r.contains(e.target)&&e.target!=gs)r.style.display="none"});r.onclick=function(){r.style.display="none";gs.value=""};
 document.addEventListener("keydown",function(e){if(e.key=="/"&&document.activeElement.tagName!="INPUT"){e.preventDefault();gs.focus()}});
 if(sb)sb.from("announcements").select("text").eq("active",true).order("created_at",{ascending:false}).limit(1).then(function(r){if(r.data&&r.data[0]){$("bn").textContent=r.data[0].text;$("bn").style.display="block"}});
 window.onhashchange=route;authUI();
 siteInit().then(function(){if(sb){sb.auth.getSession().then(function(x){user=x.data.session?x.data.session.user:null;authUI();chkAdmin();route()});sb.auth.onAuthStateChange(function(_,s){user=s?s.user:null;authUI();chkAdmin()})}else route()})}

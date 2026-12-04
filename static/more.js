// Site settings, lead form, company pages (about / contact / privacy / terms) and IPO analysis reports.
var SITE={};
const ap=()=>esc(SITE.apcode||"______"),brand=()=>esc(SITE.brand||"Bhati Investment"),wan=()=>String(SITE.whatsapp||WA).replace(/\D/g,""),cinfo=k=>esc(SITE[k]||"______");
async function siteInit(){try{if(sb){const r=await sb.from("settings").select("value").eq("key","site");if(r.data&&r.data[0])SITE=r.data[0].value||{}}}catch(e){}
 document.querySelectorAll(".apc").forEach(e=>e.textContent=SITE.apcode||"______");
 if(SITE.whatsapp){const w=document.createElement("a");w.className="waf";w.target="_blank";w.rel="noopener";w.href="https://wa.me/"+wan()+"?text="+encodeURIComponent("Namaste, mujhe aapki site ke baare me jaankari chahiye.");w.textContent="💬 WhatsApp";document.body.appendChild(w)}
 initLead()}
function initLead(){const m=$("lm");if(!$("lf"))return;
 const go=async wa=>{const n=$("ln").value.trim(),p=$("lp").value.replace(/\D/g,""),c=$("lc").value.trim(),t=$("lt").value,bad=x=>(m.textContent=x,m.className="s erm");
  if(n.length<2)return bad("Apna naam daalein.");if(!/^[6-9]\d{9}$/.test(p))return bad("10 digit ka sahi mobile number daalein.");if(!$("lk").checked)return bad("Call ya WhatsApp ke liye sahmati (tick) zaruri hai.");
  if(sb){const r=await sb.from("leads").insert({name:n,phone:p,city:c,interest:t+(wa?"":" (call back)")});if(r.error&&!wa)return bad("Abhi save nahi hua. WhatsApp button try karein.")}
  m.textContent=wa?"Dhanyavaad! WhatsApp khul raha hai…":"Dhanyavaad "+n+"! Hamari team jaldi aapko call karegi.";m.className="s okm";
  if(wa)window.open("https://wa.me/"+wan()+"?text="+encodeURIComponent("Namaste, "+t+".\nNaam: "+n+"\nMobile: "+p+(c?"\nCity: "+c:"")))};
 $("lb").onclick=()=>go(true);$("lcb").onclick=()=>go(false)}
const cpage=(t,d,secs)=>{app.innerHTML=H1(t,d)+'<div class="card">'+secs.map(s=>`<h2>${s[0]}</h2><p class="mut">${s[1]}</p>`).join("")+'</div>'};
function aboutPage(){cpage("About us","Markets, IPOs and tools in one place.",[
 ["Who we are",SITE.about?esc(SITE.about):`${brand()} is an Authorised Person of Angel One Ltd. (AP code: ${ap()}). We help investors open demat accounts and follow the Indian markets, IPOs and stocks with simple, free tools.`],
 ["What this website offers","Delayed index and stock prices, FII and DII data, the IPO calendar and listing performance, option chain, corporate actions, a screener, financial statements of listed companies, calculators and learning articles."],
 ["What we are not","We are not a SEBI-registered investment adviser or research analyst. This website shares market information and tools only. Nothing here is a recommendation to buy, sell or hold any security."],
 ["Your account with Angel One","If you open an account through us, the account, trading and related services are provided by Angel One Ltd. under its own terms and conditions."]])}
function contactPage(){cpage("Contact us","We are happy to help with account opening and questions about this website.",[
 ["Phone",cinfo("phone")],["Email",cinfo("email")],["Address",cinfo("address")],["WhatsApp",`<a class="l" target="_blank" rel="noopener" href="https://wa.me/${wan()}">Chat on WhatsApp</a>`],
 ["Authorised Person details",`Authorised Person of Angel One Ltd. AP code: ${ap()}.`],["Grievances","Write to us at the email above. If your issue is about your Angel One account, you can also contact Angel One Ltd. and the stock exchange or SEBI complaint channels."]])}
function privacyPage(){cpage("Privacy policy","How we handle your information. Last updated: December 2026.",[
 ["What we collect","If you log in with Google: your name, email address and profile name. If you fill the account-opening form: your name, mobile number, city and what you are interested in. If you use the watchlist or IPO tracker: the stocks and IPOs you save. Our host also keeps basic technical logs (such as IP address and browser type). Your light or dark theme choice is stored in your browser."],
 ["Why we use it","To run the features you ask for, to call or message you when you ask us to, to keep the website secure, and to understand how it is used."],
 ["Who handles it",`Your data is stored with our service providers: Supabase (database and login), Render (hosting) and Google (sign-in). If you ask us to open a demat account, we share your details with Angel One Ltd. to process your request. If you choose to load the Trendlyne widgets, Trendlyne receives your visit. We do not sell your personal data.`],
 ["How long we keep it","We keep it for as long as it is needed for the purpose above, or until you ask us to delete it."],
 ["Your choices",`You can ask us to show, correct or delete your data, or to withdraw your consent to be contacted, by writing to ${cinfo("email")}. We handle requests as required by Indian law, including the Digital Personal Data Protection Act, 2023.`],
 ["Cookies and storage","We use only what the website needs to work: your login session and your theme choice. We do not use advertising trackers."],
 ["Security","We use reasonable safeguards, such as access rules on our database. No system is completely secure, so please do not share sensitive details such as passwords, OTPs or card numbers with us."],
 ["Children","This website is meant for adults and is not for people under 18."],
 ["Changes and contact",`We may update this policy and will change the date above. Questions: ${cinfo("email")}.`]])}
function termsPage(){cpage("Terms and conditions","By using this website you agree to these terms. Last updated: December 2026.",[
 ["Information only",`${brand()} is an Authorised Person of Angel One Ltd. (AP code: ${ap()}) and is not a SEBI-registered investment adviser or research analyst. Everything on this website is general information and tools. It is not investment advice or a recommendation to buy, sell or hold any security. Read the full <a class="l" href="#/disclaimer">disclaimer</a>.`],
 ["Data and accuracy","Prices and other data are delayed, come from public sources and may be wrong or late. We do not guarantee their accuracy, completeness or timeliness. Check the official exchange or company filings before you act."],
 ["Using the website","Use it only for lawful, personal purposes. Do not copy the data in bulk, scrape the website, attack or overload it, or try to access other people's data."],
 ["Your account","If you log in, you are responsible for what happens in your account. Tell us if you think someone else has used it."],
 ["Third parties","The website links to and uses services from others, such as Angel One, NSE, Yahoo Finance, Trendlyne and Google. Their content and terms are their own, and we do not control them."],
 ["Ownership","The design and our own content belong to us. Market data, headlines and third-party widgets belong to their owners."],
 ["Limit of liability","To the extent the law allows, we are not liable for any loss or damage from using this website or relying on its data, including trading losses."],
 ["Changes","We may change the website or these terms at any time. Continuing to use the website means you accept the changes."],
 ["Governing law",`These terms follow the laws of India. Courts in ${cinfo("city")} have jurisdiction. Contact: ${cinfo("email")}.`]])}
async function ipoAnalysis(B){if(!sb)return B.innerHTML='<div class="card mut">Reports abhi available nahi hai.</div>';
 const r=await sb.from("ipo_reports").select("*").order("created_at",{ascending:false});if(r.error)return B.innerHTML=`<div class="card mut">Reports load nahi hui: ${esc(r.error.message)}</div>`;
 const L=r.data||[],u=(p,d)=>sb.storage.from("ipo-analysis").getPublicUrl(p,d?{download:true}:undefined).data.publicUrl;
 B.innerHTML='<div class="mut s" style="margin-bottom:12px">Ye reports sirf jaankari ke liye hai: company, financials aur risks. Ye IPO me apply karne ya na karne ki salah nahi hai.</div>'+(L.length?`<div class="cards">${L.map(x=>`<div class="card" style="margin:0;border:1px solid var(--ln)"><span class="pill u">${esc(x.ipo_name)}</span><h2 style="margin:10px 0 6px;display:block">${esc(x.title)}</h2><div class="mut s">${dfmt(String(x.created_at).slice(0,10))}</div><p class="mut s">${esc(x.summary)}</p><a class="btn" target="_blank" rel="noopener" href="${u(x.file_path)}">View PDF</a> <a class="btn2" href="${u(x.file_path,1)}">Download</a></div>`).join("")}</div>`:'<div class="card mut">Abhi koi IPO analysis report nahi hai.</div>')}

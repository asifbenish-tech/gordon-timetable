// לוח שמירות גורדון - הקוד המשותף לשני הדפים: shmira.html (צוות) ו-shmira_manage.html (ניהול).
"use strict";
// ================= הגדרות =================
// USERS_API, DUTY_API, LABEL - ב-shmira_cfg.js (משותף לכרטיס בפורטל הצוות).
const {USERS_API,DUTY_API,LABEL}=window.SHMIRA_CFG;
// מי נכנס ל"סידור הלוח": צוות ההנהלה (תפקיד admin ברשימת הנכנסים / בעמוד המשתמשים) + רכז הביטחון.
const EDIT_ROLES=["admin"], EDIT_NAMES=["חסן"];
// שני דפים, קוד אחד: shmira.html = הצוות רואה את השמירות; shmira_manage.html = ניהול הלוח (SHMIRA_MODE="manage").
const MANAGE=window.SHMIRA_MODE==="manage";
const DAYS=["ראשון","שני","שלישי","רביעי","חמישי","שישי"];
// שם כפי שנכתב באקסל / הוקלד ידנית -> שם איש הצוות במערכת (כמו במערכת השעות וברשימת הנכנסים)
const ALIAS={"אורנה לוי":"אורנה","אלי מור":"אלי","עדי אבן טוב":"עדי שם טוב","גלית ז":"גלית זינגר","גלית ב":"גלית",
  "גלית בצלאל":"גלית","נועה חמו":"נועה","הילית שטרן":"הילית","סימה דוד":"סימה","הדר קורצויל":"הדר","חגית אבידן":"חגית",
  "שחר ש":"שחר","שחר שלייסר":"שחר","ליאור שפירא":"לי-אור","ליאור":"לי-אור","נעמי קציר":"נעמי","טלי ברינברג":"טלי",
  "מירי קריימר":"מירי","מירי קרימר":"מירי","דניאל צאל":"דניאל","חסאן":"חסן","שיר אופיר":"שיר"};

// הלוח ההתחלתי (מהאקסל "תורנות שמירה תשפ"ז 26/27") נמצא ב-shmira_board.json - אותו קובץ קורא גם
// כרטיס "השמירה הקרובה" בפורטל הצוות (shmira_next.js). אחרי שיש שרת, הלוח השמור בשרת גובר.
// מבנה: zones [{id,name,need}], breaks [{id,name,time,after,days[6],zones[]}], a {"הפסקה|אזור|יום": [שמות]}.
let DEFAULT=null;

// ================= עזרים =================
const $=id=>document.getElementById(id);
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const LS=(k,v)=>{try{return v===undefined?localStorage.getItem(k):(v===null?localStorage.removeItem(k):localStorage.setItem(k,v));}catch(e){return null;}};
const clone=o=>JSON.parse(JSON.stringify(o));
const clean=s=>String(s||"").replace(/[<>"`\\|]/g,"").replace(/\s+/g," ").trim().slice(0,40);
const canon=p=>ALIAS[p]||p;
const disp=p=>LABEL[p]||p;
const he=(a,b)=>a.localeCompare(b,"he");
const newId=p=>p+Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const today=()=>new Date().getDay();   // 0=ראשון … 5=שישי, 6=שבת
const tStart=t=>{ const m=/(\d{1,2})[:.](\d{2})/.exec(t||""); return m?(+m[1])*60+(+m[2]):0; };
function jsonp(api,params,ms){
  return new Promise((res,rej)=>{
    const cb="__gs"+Date.now().toString(36)+Math.random().toString(36).slice(2,7), sc=document.createElement("script");
    const done=()=>{try{delete window[cb];}catch(e){window[cb]=undefined;} sc.remove(); clearTimeout(t);};
    const t=setTimeout(()=>{done();rej(new Error("השרת לא ענה"));},ms||10000);
    window[cb]=d=>{done();res(d);};
    const q=Object.entries(Object.assign({},params,{callback:cb})).map(([k,v])=>encodeURIComponent(k)+"="+encodeURIComponent(v)).join("&");
    sc.src=api+(api.includes("?")?"&":"?")+q; sc.onerror=()=>{done();rej(new Error("אין חיבור לשרת"));};
    document.head.appendChild(sc);
  });
}

// ================= הזדהות - אותה רשימה ואותו גיבוב כמו לוח המערכות =================
let ACCESS_BASE={}, ACCESS={}, USER=null, USER_H=null, USERS_LIVE=null;
(function(){   // קישור העריכה מהמייל: ?skey=... נשמר במכשיר ונמחק מהכתובת
  try{const u=new URL(location.href),k=u.searchParams.get("skey");
    if(k){LS("gordon_skey",k);u.searchParams.delete("skey");history.replaceState(null,"",u.pathname+u.search+u.hash);}}catch(e){}
})();
async function loadAccess(){
  try{ ACCESS_BASE=await (await fetch("access_map.json?v="+Date.now(),{cache:"no-store"})).json(); }catch(e){ ACCESS_BASE={}; }
  ACCESS=Object.assign({},ACCESS_BASE);
}
const usersReady=(async()=>{
  if(!USERS_API) return;
  await null;
  try{ const d=await jsonp(USERS_API,{});
    if(d&&d.ok){ const a=Object.assign({},ACCESS_BASE); Object.keys(d.removed||{}).forEach(h=>{delete a[h];}); Object.assign(a,d.users||{}); USERS_LIVE=a; }
  }catch(e){}
})();
const waitUsers=()=>Promise.race([usersReady,new Promise(r=>setTimeout(r,6000))]).then(()=>{ if(USERS_LIVE) ACCESS=Object.assign({},ACCESS_BASE,USERS_LIVE); });
async function idHash(raw){
  const id=(raw||"").replace(/\D/g,"").padStart(9,"0"), enc=new TextEncoder();
  const key=await crypto.subtle.importKey("raw",enc.encode(id),"PBKDF2",false,["deriveBits"]);
  const bits=await crypto.subtle.deriveBits({name:"PBKDF2",hash:"SHA-256",salt:enc.encode("gordon-lohot-2026"),iterations:100000},key,256);
  return [...new Uint8Array(bits)].map(b=>b.toString(16).padStart(2,"0")).join("");
}
function setUser(h){ USER_H=h||null; USER=h?ACCESS[h]:null; LS("gordon_auth",h||null); }
function showLogin(msg){
  let ov=$("loginov");
  if(!ov){
    ov=document.createElement("div"); ov.id="loginov";
    ov.style.cssText="position:fixed;inset:0;z-index:99;background:var(--bg);display:flex;align-items:center;justify-content:center;padding:1rem";
    ov.innerHTML='<div style="background:var(--surface);border:1px solid var(--line);border-radius:1rem;padding:2rem 2.2rem;max-width:22rem;text-align:center;box-shadow:0 10px 40px rgba(0,0,0,.12)">'
      +'<div style="font-size:2.4rem">'+(MANAGE?"🧩":"🛡️")+'</div><h2 style="margin:.4rem 0">'+(MANAGE?"ניהול לוח השמירות":"לוח שמירות · גורדון")+'</h2>'
      +'<div style="color:var(--muted);font-size:.95rem;margin-bottom:1rem">'+(MANAGE?"לצוות ההנהלה ולאחראי הביטחון. הזינו תעודת זהות.":"הזינו תעודת זהות כדי לראות איפה ומתי אתם שומרים")+'</div>'
      +'<input id="loginid" type="text" inputmode="numeric" autocomplete="off" placeholder="תעודת זהות" style="width:100%;padding:.55rem .8rem;font-size:1.05rem;text-align:center;letter-spacing:.1em">'
      +'<button id="loginbtn" class="btn pri" style="width:100%;margin-top:.8rem;padding:.55rem;border-radius:.5rem;font-weight:700;font-size:1rem">כניסה</button>'
      +'<div id="loginerr" class="err" style="font-size:.85rem;margin-top:.6rem;min-height:1.2em"></div></div>';
    document.body.appendChild(ov);
    const go=async()=>{
      const btn=$("loginbtn"); btn.textContent="בודק…"; btn.disabled=true;
      try{
        const hsh=await idHash($("loginid").value); await waitUsers();
        if(ACCESS[hsh]){ setUser(hsh); ov.remove(); start(); }
        else $("loginerr").textContent="תעודת זהות לא מוכרת - פנו למנהל/ת";
      }catch(err){ $("loginerr").textContent="שגיאה בהזדהות: "+err; }
      btn.textContent="כניסה"; btn.disabled=false;
    };
    $("loginbtn").onclick=go; $("loginid").onkeydown=e=>{if(e.key==="Enter")go();};
  }
  if(msg) $("loginerr").textContent=msg;
  $("loginid").focus();
}

// ================= נתוני הלוח =================
let BOARD=null, REV=0, SRC="embedded", LOADERR="";
let VIEW="mine", VIEWAS=null, EDIT=false, ETAB="asg", DRAFT=null, DIRTY=false, SAVING=false, BARMSG="", SEL=null;
const NOT_STAFF=["אבי קרן צבי","אופיר"];   // שמות במערכת השעות שאינם אנשי צוות לשיבוץ (צירוף שמות / מורה חיצוני)
let TT=null, TTERR="";
const MQ=window.matchMedia("(max-width:700px)"); let DAY=null;   // טלפון: יום אחד בכל פעם    // מערכות המורים (מי בבית הספר באיזה יום ושעה) - נטען רק במסך הסידור
const canEdit=()=>!!(USER&&(EDIT_ROLES.includes(USER.r)||EDIT_NAMES.includes(USER.n)));
const hasKey=()=>!!LS("gordon_skey");
function valid(b){ return !!(b&&b.v===2&&Array.isArray(b.zones)&&Array.isArray(b.breaks)&&b.a&&typeof b.a==="object"
  &&b.zones.every(z=>z&&z.id)&&b.breaks.every(k=>k&&k.id&&Array.isArray(k.days)&&k.days.length===6&&Array.isArray(k.zones))); }
async function loadDefault(){
  if(DEFAULT) return;
  try{ const d=await (await fetch("shmira_board.json?v="+Date.now(),{cache:"no-store"})).json(); if(valid(d)) DEFAULT=d; }catch(e){}
  if(!DEFAULT){ DEFAULT={v:2,title:"לוח שמירות",zones:[],breaks:[],a:{}}; LOADERR="לא הצלחתי לטעון את הלוח"; }
}
async function loadBoard(){
  await loadDefault(); if(!BOARD) BOARD=clone(DEFAULT);
  if(DUTY_API){
    try{ const d=await jsonp(DUTY_API,{});
      if(d&&d.ok){ LOADERR=""; REV=d.rev||0; if(valid(d.board)){BOARD=d.board;SRC="server";} else {BOARD=clone(DEFAULT);SRC="embedded";} }
      else LOADERR=(d&&d.error)||"תשובה לא צפויה מהשרת";
    }catch(e){ LOADERR=e.message; }
  } else {
    try{ const l=JSON.parse(LS("gordon_shmira_local2")||"null"); if(valid(l)){BOARD=l;SRC="local";} }catch(e){}
  }
}
const cellOf=(B,b,z,d)=>B.a[b+"|"+z+"|"+d]||[];
const zonesOf=(B,bk)=>B.zones.filter(z=>bk.zones.includes(z.id));
// כל התאים הפעילים בלוח: f({bk,z,d,c})
function eachCell(B,f){ B.breaks.forEach(bk=>zonesOf(B,bk).forEach(z=>{ for(let d=0;d<6;d++) if(bk.days[d]) f({bk,z,d,c:cellOf(B,bk.id,z.id,d)}); })); }
// כל השמירות של אדם: [{d,time,name,spots:[..],with:[..]}]
function dutiesOf(B,name){
  const m={};
  eachCell(B,({bk,z,d,c})=>{ if(!c.includes(name)) return;
    const k=bk.id+"|"+d, x=m[k]||(m[k]={d,time:bk.time,name:bk.name,spots:[],w:new Set()});
    x.spots.push(z.name); c.forEach(p=>{ if(p!==name) x.w.add(disp(p)); }); });
  return Object.values(m).map(x=>({d:x.d,time:x.time,name:x.name,spots:x.spots,with:[...x.w]}));
}
function counts(B){ const s={}; eachCell(B,({bk,d,c})=>c.forEach(p=>{ (s[p]||(s[p]=new Set())).add(bk.id+"|"+d); })); const o={}; for(const p in s) o[p]=s[p].size; return o; }
function people(B){ const s=new Set(); eachCell(B,({c})=>c.forEach(p=>s.add(p))); return s; }
const userNames=()=>[...new Set(Object.values(ACCESS).map(e=>e.n))];
// השמטת שיבוצים של הפסקות/אזורים שנמחקו או שאינם פעילים
function prune(B){
  const zs=new Set(B.zones.map(z=>z.id)), bm={}; B.breaks.forEach(k=>{ k.zones=k.zones.filter(z=>zs.has(z)); bm[k.id]=k; });
  for(const key of Object.keys(B.a)){ const [b,z,d]=key.split("|"), k=bm[b];
    if(!k||!k.zones.includes(z)||!k.days[+d]||!B.a[key].length) delete B.a[key]; }
}

// ---- נוכחות לפי מערכת השעות ----
async function loadTT(){
  if(TT) return;
  try{ const j=await (await fetch("timetable.json?v="+Date.now(),{cache:"no-store"})).json(); const T={};
    for(const n in (j.teachers||{})){ if(NOT_STAFF.includes(n)) continue; const days=[0,1,2,3,4,5].map(()=>new Set()); j.teachers[n].forEach(ev=>{ if(days[ev[1]]) days[ev[1]].add(ev[2]); }); T[n]=days; }
    TT=T; TTERR="";
  }catch(e){ TT={}; TTERR="לא הצלחתי לטעון את מערכת השעות - אין מידע על נוכחות"; }
}
// 2 = מלמד/ת בצמוד להפסקה, 1 = בבית הספר ביום הזה, 0 = לא בבית הספר, -1 = אין מערכת (לא ידוע)
function presence(n,d,after){ const t=TT&&TT[n]; if(!t) return -1; if(!t[d].size) return 0; return (t[d].has(after)||t[d].has(after+1))?2:1; }
function staffList(B){ return [...new Set([...Object.keys(TT||{}),...userNames(),...people(B)])].sort((a,b)=>he(disp(a),disp(b))); }

// ================= תצוגה =================
function render(){
  const B=EDIT?DRAFT:BOARD, m=$("main");
  $("ttl").textContent=B.title||"";
  $("who").innerHTML=esc(USER.n)+(MANAGE?' <a href="shmira.html">איך הצוות רואה</a>':' <a href="viewer.html">מערכת השעות</a>')+'<button id="lo">יציאה</button>';
  $("lo").onclick=()=>{ if(EDIT&&DIRTY&&!confirm("יש שינויים שלא נשמרו. לצאת בכל זאת?")) return; EDIT=false; setUser(null); showLogin(); };
  const nav=$("nav"); nav.innerHTML="";
  const tab=(txt,on,fn,dis)=>{ const b=document.createElement("button"); b.textContent=txt; b.setAttribute("aria-pressed",String(!!on)); b.onclick=fn; b.disabled=!!dis; nav.appendChild(b); return b; };
  if(EDIT){
    tab("👥 מי שומר",ETAB==="asg",()=>{ ETAB="asg"; render(); });
    tab("⚙️ הפסקות ואזורים",ETAB==="def",()=>{ ETAB="def"; SEL=null; render(); });
    const w=tab("📲 וואטסאפ",false,()=>waDialog(DRAFT,DIRTY)); w.className="wa";
  } else {
    tab("השמירות שלי",VIEW==="mine",()=>{ VIEW="mine"; render(); });
    tab("הלוח המלא",VIEW==="all",()=>{ VIEW="all"; render(); });
    if(canEdit()){ const a=document.createElement("a"); a.href="shmira_manage.html"; a.className="navlink"; a.textContent="🧩 ניהול הלוח"; nav.appendChild(a); }
    const p=tab("🖨️ הדפסה",false,()=>{ VIEW="all"; render(); setTimeout(()=>window.print(),50); }); p.className="noprint"; p.style.marginInlineStart="auto";
  }
  m.className=EDIT&&ETAB==="asg"?"wide":"";
  const keep=document.querySelector(".plist"), st=keep?keep.scrollTop:0;
  m.innerHTML=(LOADERR?'<div class="note err">לא הצלחתי לטעון את הלוח המעודכן מהשרת ('+esc(LOADERR)+'). מוצג הלוח האחרון שידוע.</div>':"")
    +(EDIT?(ETAB==="def"?defHtml():asgHtml()):VIEW==="mine"?mineHtml():gridHtml(BOARD,false));
  const pl=document.querySelector(".plist"); if(pl) pl.scrollTop=st;
  document.documentElement.style.setProperty("--hh",document.querySelector("header").offsetHeight+"px");
  const va=$("viewas"); if(va) va.onchange=()=>{ VIEWAS=va.value===USER.n?null:va.value; render(); };
  const q=$("pq"); if(q) q.oninput=()=>{ const v=q.value.trim(); document.querySelectorAll(".plist .prow").forEach(r=>{ r.hidden=!!v&&!r.dataset.nm.includes(v); }); };
  renderBar();
}
function mineHtml(){
  const name=VIEWAS||USER.n, D=dutiesOf(BOARD,name), td=today(), now=new Date().getHours()*60+new Date().getMinutes();
  const names=[...new Set([...people(BOARD),USER.n])].sort((a,b)=>he(disp(a),disp(b)));
  const lbl=b=>(b.name?esc(b.name)+" · ":"")+'<span class="time">'+esc(b.time)+'</span>';
  const other='<details class="other noprint"'+(VIEWAS?" open":"")+'><summary>לראות שמירות של איש צוות אחר</summary><div style="margin-top:.5rem"><select id="viewas">'
    +names.map(n=>'<option value="'+esc(n)+'"'+(n===name?" selected":"")+'>'+esc(disp(n))+'</option>').join("")+'</select></div></details>';
  let h='';
  let nx=null;   // השמירה הקרובה
  for(let i=0;i<7&&!nx;i++){ const d=(td+i)%7; const c=D.filter(x=>x.d===d&&(i>0||tStart(x.time)+25>now)).sort((a,b)=>tStart(a.time)-tStart(b.time)); if(c.length) nx={x:c[0],i}; }
  if(nx){ const when=nx.i===0?"היום":nx.i===1?"מחר":"יום "+DAYS[nx.x.d];
    h+='<section class="card next"><div class="sub">השמירה הקרובה'+(name!==USER.n?" של "+esc(disp(name)):"")+'</div><div class="big">'+when+' · '+lbl(nx.x)+'</div>'
      +'<div>📍 '+nx.x.spots.map(esc).join(" + ")+'</div>'+(nx.x.with.length?'<div class="sub">יחד עם '+nx.x.with.map(esc).join(", ")+'</div>':"")+'</section>'; }
  h+='<section class="card"><h2>'+(name===USER.n?"השמירות שלי":"השמירות של "+esc(disp(name)))+'</h2><div class="sub">'+(D.length?D.length+" שמירות בשבוע":"")+'</div>';
  if(!D.length) h+='<p class="none" style="margin-top:.6rem">לא נמצאו שמירות על השם '+esc(disp(name))+'. אם זו טעות - פנו לחסן.</p>';
  else for(let d=0;d<6;d++){
    const L=D.filter(x=>x.d===d).sort((a,b)=>tStart(a.time)-tStart(b.time));
    h+='<div class="dayrow'+(d===td?" today":"")+'"><div class="dname">'+DAYS[d]+(d===td?'<div class="sub">היום</div>':"")+'</div><div>'
      +(L.length?L.map(x=>'<div class="duty"><span class="time">'+esc(x.time)+'</span><span>'+x.spots.map(esc).join(" + ")+'</span>'
        +(x.with.length?'<span class="with">עם '+x.with.map(esc).join(", ")+'</span>':"")+'</div>').join(""):'<span class="none">אין שמירה</span>')+'</div></div>';
  }
  return h+'</section>'+other;
}
// תוכן תא אחד (הפסקה × אזור × יום). ed=true: לחיץ, עם סימוני חוסר/נוכחות (מסך השיבוץ)
function cellParts(B,bk,z,d,ed,known){
  const me=USER.n, c=cellOf(B,bk.id,z.id,d);
  if(!ed){ const mine=c.includes(me);
    return {cls:mine?"mine":(!MQ.matches&&d===today())?"today":"", attrs:"",
      html:c.length?c.map(p=>'<span class="p'+(p===me?" me":"")+'">'+esc(disp(p))+'</span>').join(""):'<span class="none">—</span>'}; }
  const miss=c.length<(z.need||0), hasSel=SEL&&c.includes(SEL), dim=SEL&&!hasSel&&presence(SEL,d,bk.after)===0;
  return {cls:"ed"+(hasSel?" mine":miss?" miss":"")+(dim?" dim":""),
    attrs:' tabindex="0" role="button" data-act="cell" data-b="'+bk.id+'" data-z="'+z.id+'" data-d="'+d+'" aria-label="'+esc(z.name)+", "+DAYS[d]+" "+esc(bk.time)+'"',
    html:c.map(p=>{ const away=presence(p,d,bk.after)===0, unl=!known.has(p);
        return '<span class="p'+(p===SEL?" me":"")+(away?" away":"")+(unl?" unl":"")+'" title="'+(away?"לא בבית הספר ביום הזה לפי מערכת השעות":unl?"לא ברשימת הנכנסים - לא יראו את השמירה בכניסה":"")+'">'+(away?"⚠ ":"")+esc(disp(p))+'</span>'; }).join("")
      +(miss?'<span class="need">'+(c.length?"חסר/ה עוד "+(z.need-c.length):"חסר שומר/ת")+'</span>':c.length?"":'<span class="none">+ שיבוץ</span>')};
}
const curDay=()=>DAY!=null?DAY:(today()<6?today():0);
function dayChips(){
  return '<div class="daychips" role="group" aria-label="בחירת יום">'+DAYS.map((d,i)=>'<button data-day="'+i+'" aria-pressed="'+(i===curDay())+'">'+d+(i===today()?'<small>היום</small>':"")+'</button>').join("")+'</div>';
}
// לוח לכל הפסקה. במחשב: טבלה של אזור × 6 ימים. בטלפון: יום אחד בכל פעם, אזור בכל שורה.
function gridHtml(B,ed){
  const known=new Set(userNames()), mob=MQ.matches, D=curDay(), td=today();
  const BK=[...B.breaks].sort((a,b)=>tStart(a.time)-tStart(b.time));
  let h=mob?dayChips():"";
  BK.forEach(bk=>{
    const Z=zonesOf(B,bk);
    h+='<section class="card"><div class="bhead"><h2>'+(bk.name?esc(bk.name)+" · ":"הפסקה ")+'<span class="time" style="font-family:Heebo;font-size:1.1rem">'+esc(bk.time)+'</span></h2></div>';
    if(!Z.length){ h+='<p class="none" style="margin-top:.5rem">לא הוגדרו אזורי שמירה להפסקה הזו'+(ed?' - מגדירים בשלב "הגדרת הלוח"':"")+'.</p></section>'; return; }
    if(mob){
      if(!bk.days[D]){ h+='<p class="none" style="margin-top:.4rem">אין הפסקה כזו ביום '+DAYS[D]+'.</p></section>'; return; }
      h+='<div class="mlist">'+Z.map(z=>{ const c=cellParts(B,bk,z,D,ed,known);
        return '<div class="mrow"><div class="mz">'+esc(z.name)+(ed&&z.need>1?' <span class="sub">('+z.need+')</span>':"")+'</div><div class="mc '+c.cls+'"'+c.attrs+'>'+c.html+'</div></div>'; }).join("")+'</div></section>';
      return;
    }
    h+='<div class="tblwrap"><table class="grid"><thead><tr><th>אזור</th>'+DAYS.map((d,i)=>'<th'+(i===td&&!ed?' class="today"':"")+'>'+d+'</th>').join("")+'</tr></thead><tbody>';
    Z.forEach(z=>{
      h+='<tr><th class="spot">'+esc(z.name)+(ed&&z.need>1?' <span class="sub">('+z.need+' שומרים)</span>':"")+'</th>';
      for(let d=0;d<6;d++){
        if(!bk.days[d]){ h+='<td class="off">—</td>'; continue; }
        const c=cellParts(B,bk,z,d,ed,known);
        h+='<td class="'+c.cls+'"'+c.attrs+'>'+(ed||c.html.indexOf('class="none"')<0?c.html:"")+'</td>';
      }
      h+='</tr>';
    });
    h+='</tbody></table></div></section>';
  });
  return BK.length?h:'<p class="none" style="margin-top:1rem">הלוח ריק.</p>';
}

// ================= מסך הסידור: שלב 1 - הגדרת הלוח =================
const tIn=(t,i)=>{ const p=String(t||"").split("-")[i]||"", m=/(\d{1,2})[:.](\d{2})/.exec(p); return m?m[1].padStart(2,"0")+":"+m[2]:""; };
const tOut=v=>v?v.replace(/^0/,""):"";
function defHtml(){
  const B=DRAFT, afterOpts=k=>['<option value="0"'+(k.after===0?" selected":"")+'>לפני תחילת הלימודים</option>']
    .concat([1,2,3,4,5,6,7,8].map(n=>'<option value="'+n+'"'+(k.after===n?" selected":"")+'>אחרי שיעור '+n+'</option>')).join("");
  let h='<div class="note">כאן מגדירים <b>מתי</b> שומרים (ההפסקות) ו<b>איפה</b> (אזורי השמירה). בדרך כלל עושים את זה פעם בשנה. השיבוץ עצמו - בלשונית "👥 מי שומר".</div>'
    +'<section class="card"><label>כותרת הלוח: <input type="text" data-f="title" value="'+esc(B.title||"")+'" style="min-width:15rem"></label></section>';
  // הפסקות
  h+='<section class="card"><h2>מתי - ההפסקות</h2><div class="sub">"מתי ביום הלימודים" עוזר להציע בשיבוץ קודם את מי שמלמד ממש לפני או אחרי ההפסקה.</div><div class="tblwrap"><table class="deft stack"><thead><tr><th>שם (לא חובה)</th><th>מ-</th><th>עד</th><th>מתי ביום הלימודים</th><th>באילו ימים</th><th></th></tr></thead><tbody>';
  B.breaks.forEach((k,i)=>{
    h+='<tr><td class="full" data-l="שם (לא חובה)"><input type="text" data-f="bname" data-i="'+i+'" value="'+esc(k.name||"")+'" placeholder="למשל: הפסקת עשר"></td>'
      +'<td data-l="מ-"><input type="time" data-f="bt0" data-i="'+i+'" value="'+tIn(k.time,0)+'" aria-label="שעת התחלה"></td>'
      +'<td data-l="עד"><input type="time" data-f="bt1" data-i="'+i+'" value="'+tIn(k.time,1)+'" aria-label="שעת סיום"></td>'
      +'<td class="full" data-l="מתי ביום הלימודים"><select data-f="bafter" data-i="'+i+'">'+afterOpts(k)+'</select></td>'
      +'<td class="full" data-l="באילו ימים (לוחצים כדי להוסיף/להוריד)"><div class="dtogs">'+DAYS.map((d,j)=>'<button class="dtog" data-act="bday" data-i="'+i+'" data-j="'+j+'" aria-pressed="'+!!k.days[j]+'" aria-label="'+d+'" title="'+d+'">'+"אבגדהו"[j]+"׳"+'</button>').join("")+'</div></td>'
      +'<td class="full"><button class="ic del" data-act="bdel" data-i="'+i+'" title="מחיקת ההפסקה">🗑<span class="mtxt"> מחיקת ההפסקה</span></button></td></tr>';
  });
  h+='</tbody></table></div><button class="btn" data-act="badd" style="margin-top:.7rem">+ הפסקה</button></section>';
  // אזורים
  h+='<section class="card"><h2>איפה - אזורי השמירה</h2><div class="sub">"כמה שומרים צריך" קובע מתי מקום מסומן "חסר שומר". 0 = לא חובה לאייש.</div><div class="tblwrap"><table class="deft stack"><thead><tr><th>שם האזור</th><th>כמה שומרים צריך</th><th>סדר</th><th></th></tr></thead><tbody>';
  B.zones.forEach((z,i)=>{
    h+='<tr><td class="full" data-l="שם האזור"><input type="text" data-f="zname" data-i="'+i+'" value="'+esc(z.name)+'"></td>'
      +'<td data-l="כמה שומרים צריך"><span class="step"><button class="ic" data-act="zneed" data-i="'+i+'" data-dir="-1" aria-label="פחות">−</button><span class="num">'+(z.need||0)+'</span><button class="ic" data-act="zneed" data-i="'+i+'" data-dir="1" aria-label="יותר">+</button></span></td>'
      +'<td data-l="סדר"><button class="ic" data-act="zmv" data-i="'+i+'" data-dir="-1" title="למעלה">↑</button> <button class="ic" data-act="zmv" data-i="'+i+'" data-dir="1" title="למטה">↓</button></td>'
      +'<td class="full"><button class="ic del" data-act="zdel" data-i="'+i+'" title="מחיקת האזור">🗑<span class="mtxt"> מחיקת האזור</span></button></td></tr>';
  });
  h+='</tbody></table></div><button class="btn" data-act="zadd" style="margin-top:.7rem">+ אזור שמירה</button></section>';
  // מטריצה
  h+='<section class="card"><h2>איפה שומרים בכל הפסקה</h2><div class="sub">מסמנים ✓ באזורים שצריך לשמור בהם בכל הפסקה.</div><div class="tblwrap"><table class="deft"><thead><tr><th>אזור</th>'
    +B.breaks.map(k=>'<th><span class="time">'+esc(k.time)+'</span>'+(k.name?'<div class="sub">'+esc(k.name)+'</div>':"")+'</th>').join("")+'</tr></thead><tbody>';
  B.zones.forEach((z,i)=>{ h+='<tr><th class="spot">'+esc(z.name)+'</th>'+B.breaks.map((k,j)=>'<td><input type="checkbox" data-f="bz" data-i="'+j+'" data-z="'+z.id+'"'+(k.zones.includes(z.id)?" checked":"")+' aria-label="'+esc(z.name)+" בהפסקה "+esc(k.time)+'"></td>').join("")+'</tr>'; });
  return h+'</tbody></table></div></section>';
}
function hasAssign(B,test){ return Object.keys(B.a).some(k=>B.a[k].length&&test(k.split("|"))); }

// ================= מסך הסידור: שלב 2 - שיבוץ הצוות =================
function issues(B){
  const miss=[], away=[], cnt=counts(B);
  eachCell(B,({bk,z,d,c})=>{
    if(c.length<(z.need||0)) miss.push({bk,z,d});
    c.forEach(p=>{ if(presence(p,d,bk.after)===0) away.push({bk,z,d,p}); });
  });
  const idle=Object.keys(TT||{}).filter(n=>!cnt[n]).sort(he);
  return {miss,away,idle,cnt};
}
function asgHtml(){
  const B=DRAFT, I=issues(B), S=staffList(B), n=Object.keys(I.cnt).length, tot=Object.values(I.cnt).reduce((a,b)=>a+b,0);
  const at=x=>"יום "+DAYS[x.d]+" "+x.bk.time+" · "+x.z.name;
  const pl=(n,one,many)=>n===1?one:n+" "+many;
  let h='<div class="howto"><span class="em">👆</span><span>לוחצים על מקום בלוח ובוחרים מי שומר שם. אפשר לשים אותו אדם בכמה מקומות באותה הפסקה.</span></div>'
    +'<div class="status">'
    +(I.miss.length?'<div class="bad">⚠️ '+pl(I.miss.length,"מקום אחד עוד בלי שומר","מקומות עוד בלי שומר")+' <button class="btn" data-act="gomiss">להראות לי</button></div>':'<div class="good">✓ כל המקומות מאוישים</div>')
    +(I.away.length?'<div class="bad">⚠️ '+pl(I.away.length,"שיבוץ אחד ביום","שיבוצים ביום")+' שבו איש הצוות לא בבית הספר <button class="btn" data-act="goaway">להראות לי</button></div>':"")
    +'</div>'
    +(TTERR?'<div class="note err">'+esc(TTERR)+'</div>':"")
    +(DUTY_API?"":'<div class="note"><b>מצב ניסיון:</b> שרת השמירות עוד לא חובר, ולכן הסידור נשמר רק במכשיר הזה ושאר הצוות לא רואה אותו.</div>');
  if(SEL) h+='<div class="selbar"><b>משבצים את '+esc(disp(SEL))+'</b><span>לחיצה על מקום מוסיפה או מסירה. מקומות דהויים = לא בבית הספר ביום הזה.</span><button class="btn" data-act="unsel">סיום</button></div>';
  h+='<div class="asg"><div>'+gridHtml(B,true);
  if(I.miss.length||I.away.length||I.idle.length){
    h+='<section class="card" id="todo"><h2>מה נשאר לסדר</h2><ul class="issues">'
      +I.away.map(x=>'<li class="err">'+esc(disp(x.p))+" משובצ/ת ב"+esc(at(x))+', אבל לפי מערכת השעות לא בבית הספר ביום הזה.</li>').join("")
      +(I.miss.length?'<li>משבצות בלי מספיק שומרים: '+I.miss.slice(0,40).map(x=>esc(at(x))).join(" | ")+'</li>':"")
      +(I.idle.length?'<li>בלי שמירה בכלל ('+I.idle.length+'): '+I.idle.map(x=>esc(disp(x))).join(", ")+'</li>':"")+'</ul></section>';
  }
  h+='</div><aside class="panel"><b>שיבוץ מהיר לפי שם</b><div class="sub">בוחרים שם, ואז לוחצים על מקומות בלוח (לחיצה נוספת מסירה). המספר = שמירות בשבוע, הנקודות = ימים שבהם נמצא/ת בבית הספר.</div>'
    +'<input type="search" id="pq" placeholder="חיפוש שם"><div class="plist">'
    +S.map(p=>{ const c=I.cnt[p]||0, t=TT&&TT[p];
      return '<button class="prow" data-act="sel" data-p="'+esc(p)+'" data-nm="'+esc(disp(p))+'" aria-pressed="'+(SEL===p)+'"><span class="nm">'+esc(disp(p))+'</span>'
        +(t?'<span class="dots">'+t.map(s=>'<i'+(s.size?' class="on"':"")+'></i>').join("")+'</span>':"")
        +'<span class="badge'+(c?"":" zero")+'">'+c+'</span></button>'; }).join("")
    +'</div></aside></div>';
  return h;
}
function toggle(b,z,d,p){
  const key=b+"|"+z+"|"+d, c=(DRAFT.a[key]||[]).slice(), i=c.indexOf(p);
  if(i>=0) c.splice(i,1); else { if(c.length>=8) return; c.push(p); }
  if(c.length) DRAFT.a[key]=c; else delete DRAFT.a[key];
  touch();
}
function cellDialog(b,z,d){
  const dlg=$("dlg"), B=DRAFT, bk=B.breaks.find(k=>k.id===b), zn=B.zones.find(x=>x.id===z), key=b+"|"+z+"|"+d;
  let q="", who=null;   // who = על מי מוצגת השאלה "גם במקום נוסף?" (ברירת מחדל: מי שנוסף אחרון)
  const draw=()=>{
    const cur=B.a[key]||[], cnt=counts(B), also={}, others=zonesOf(B,bk).filter(o=>o.id!==z);
    others.forEach(o=>cellOf(B,b,o.id,d).forEach(p=>{ (also[p]||(also[p]=[])).push(o.name); }));
    const G=[["מלמדים ממש לפני או אחרי ההפסקה",[]],["נמצאים בבית הספר ביום הזה",[]],["אין להם מערכת שעות",[]],["לא בבית הספר ביום הזה",[]]];
    staffList(B).filter(p=>!cur.includes(p)).forEach(p=>{ const pr=presence(p,d,bk.after); G[pr===2?0:pr===1?1:pr===-1?2:3][1].push(p); });
    G.forEach(g=>g[1].sort((x,y)=>(cnt[x]||0)-(cnt[y]||0)||he(disp(x),disp(y))));
    if(!cur.includes(who)) who=cur[cur.length-1]||null;
    const multi=who&&others.length?'<div class="multi"><h4>לשים את '+esc(disp(who))+' גם במקום נוסף בהפסקה הזו?</h4>'
      +(cur.length>1?'<div class="mline"><span class="sub">על מי:</span>'+cur.map(p=>'<button class="tog" data-who="'+esc(p)+'" aria-pressed="'+(p===who)+'">'+esc(disp(p))+'</button>').join("")+'</div>':"")
      +'<div class="mline">'+others.map(o=>{ const on=cellOf(B,b,o.id,d).includes(who);
        return '<button class="tog" aria-pressed="'+on+'" data-also="'+esc(who)+'" data-oz="'+o.id+'">'+(on?"✓ ":"+ ")+esc(o.name)+'</button>'; }).join("")+'</div></div>':"";
    dlg.innerHTML='<h2 style="font:700 1.15rem Heebo">'+esc(zn.name)+'</h2><div class="sub">יום '+DAYS[d]+' · <span class="time">'+esc(bk.time)+'</span>'+(zn.need>1?" · צריך "+zn.need+" שומרים":"")+'</div>'
      +'<h4 style="font:700 .9rem Heebo;margin-top:.8rem">מי שומר כאן:</h4>'
      +'<div class="chips">'+(cur.length?cur.map(p=>'<span class="chipx">'+esc(disp(p))+'<button data-rm="'+esc(p)+'" aria-label="הסרת '+esc(disp(p))+'">×</button></span>').join(""):'<span class="none">עדיין אף אחד - בוחרים מהרשימה למטה</span>')+'</div>'
      +multi
      +'<h4 style="font:700 .9rem Heebo;margin:.8rem 0 .3rem">הוספת שומר/ת:</h4>'
      +'<input type="search" class="dsearch" id="cq" placeholder="🔍 חיפוש שם" value="'+esc(q)+'" autocomplete="off">'
      +'<div class="cands">'+G.filter(g=>g[1].length).map(g=>'<div class="grp"><h4>'+g[0]+'</h4>'+g[1].map(p=>'<button class="prow" data-add="'+esc(p)+'" data-nm="'+esc(disp(p))+'"><span class="nm">'+esc(disp(p))
          +(also[p]?' <span class="why">· כבר ב'+esc(also[p].join(", "))+'</span>':"")+'</span><span class="badge'+(cnt[p]?"":" zero")+'" title="שמירות בשבוע">'+(cnt[p]||0)+'</span></button>').join("")+'</div>').join("")
      +'<div class="addrow"><input type="text" id="padd" placeholder="שם שלא מופיע ברשימה" autocomplete="off"><button class="btn" id="paddb">הוספה</button></div></div>'
      +'<div class="dfoot"><button class="btn pri big" id="pok">✓ סיום</button></div>';
    const filt=()=>{ dlg.querySelectorAll(".cands .grp").forEach(g=>{ let any=false; g.querySelectorAll(".prow").forEach(r=>{ const hit=!q||r.dataset.nm.includes(q); r.hidden=!hit; any=any||hit; }); g.hidden=!any; }); };
    filt();
    $("cq").oninput=e=>{ q=e.target.value.trim(); filt(); };
    dlg.querySelectorAll("[data-rm]").forEach(x=>x.onclick=()=>{ toggle(b,z,d,x.dataset.rm); draw(); });
    dlg.querySelectorAll("[data-who]").forEach(x=>x.onclick=()=>{ who=x.dataset.who; draw(); });
    dlg.querySelectorAll("[data-also]").forEach(x=>x.onclick=()=>{ toggle(b,x.dataset.oz,d,x.dataset.also); draw(); });
    dlg.querySelectorAll("[data-add]").forEach(x=>x.onclick=()=>{ const st=dlg.querySelector(".cands").scrollTop; toggle(b,z,d,x.dataset.add); who=x.dataset.add; q=""; draw(); dlg.querySelector(".cands").scrollTop=st; });
    const add=()=>{ const v=canon(clean($("padd").value)); if(v&&!(B.a[key]||[]).includes(v)) toggle(b,z,d,v); draw(); };
    $("paddb").onclick=add; $("padd").onkeydown=e=>{ if(e.key==="Enter"){ e.preventDefault(); add(); } };
    $("pok").onclick=()=>dlg.close();
  };
  dlg.onclose=()=>render();
  draw(); dlg.showModal(); $("pok").focus();
}

// ================= וואטסאפ =================
// הודעה מוכנה להדבקה: יום אחד או כל השבוע. מקומות סמוכים עם אותם שומרים מתאחדים לשורה אחת.
function waText(B,sel){
  const days=sel==="week"?[0,1,2,3,4,5]:[sel], BK=[...B.breaks].sort((a,b)=>tStart(a.time)-tStart(b.time)), out=[];
  days.forEach(d=>{
    const parts=[];
    BK.filter(bk=>bk.days[d]).forEach(bk=>{
      const G=[];
      zonesOf(B,bk).forEach(z=>{ const c=cellOf(B,bk.id,z.id,d); if(!c.length) return; const g=c.map(disp).join(", "), l=G[G.length-1];
        if(l&&l.g===g) l.z.push(z.name); else G.push({z:[z.name],g}); });
      if(G.length) parts.push("⏰ *"+(bk.name?bk.name+" ":"")+bk.time+"*\n"+G.map(x=>"• "+x.z.join(" + ")+": "+x.g).join("\n"));
    });
    if(parts.length) out.push("📅 *יום "+DAYS[d]+"*\n"+parts.join("\n\n"));
  });
  return "🛡️ *"+(B.title||"לוח שמירות")+"*"+(sel==="week"?"":" - יום "+DAYS[sel])+"\n\n"+(out.length?out.join(sel==="week"?"\n\n━━━━━━━━━━\n\n":"\n"):"אין שמירות ביום הזה.")
    +"\n\nהשמירות האישיות שלך: "+new URL("shmira.html",location.href).href;
}
function copyText(t,ta){
  const ok=()=>toast("✓ הועתק - עכשיו מדביקים בקבוצת הוואטסאפ");
  const fb=()=>{ try{ ta.removeAttribute("readonly"); ta.select(); document.execCommand("copy"); ta.setAttribute("readonly",""); ok(); }catch(e){ toast("לא הצלחתי להעתיק - מסמנים את הטקסט ומעתיקים ידנית"); } };
  if(navigator.clipboard&&navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(ok,fb); else fb();
}
function waDialog(B,unsaved){
  const dlg=$("dlg"); let sel=today()<6?today():"week";
  const draw=()=>{
    const t=waText(B,sel);
    dlg.innerHTML='<h2 style="font:700 1.15rem Heebo">📲 שליחת הלוח בוואטסאפ</h2><div class="sub">בוחרים מה לשלוח, ואז "העתקה" ומדביקים בקבוצה - או "פתיחה בוואטסאפ".</div>'
      +(unsaved?'<div class="note err">שימו לב: יש שינויים שעוד לא נשמרו. הם מופיעים בהודעה, אבל הצוות לא יראה אותם באתר עד שתלחצו "שמירה".</div>':"")
      +'<div class="wadays">'+DAYS.map((x,i)=>'<button class="tog" data-ws="'+i+'" aria-pressed="'+(sel===i)+'">'+x+(i===today()?" (היום)":"")+'</button>').join("")
      +'<button class="tog" data-ws="week" aria-pressed="'+(sel==="week")+'">כל השבוע</button></div>'
      +'<textarea class="watext" id="wat" readonly>'+esc(t)+'</textarea>'
      +'<div class="dfoot" style="flex-wrap:wrap"><button class="btn pri big" id="wcopy">📋 העתקה</button>'
      +'<a class="btn wa big" id="wopen" href="https://wa.me/?text='+encodeURIComponent(t)+'" target="_blank" rel="noopener" style="text-decoration:none;display:inline-flex;align-items:center">פתיחה בוואטסאפ</a>'
      +'<button class="btn" id="wclose">סגירה</button></div>';
    dlg.querySelectorAll("[data-ws]").forEach(x=>x.onclick=()=>{ sel=x.dataset.ws==="week"?"week":+x.dataset.ws; draw(); });
    $("wcopy").onclick=()=>copyText(t,$("wat"));
    $("wclose").onclick=()=>dlg.close();
  };
  dlg.onclose=null; draw(); dlg.showModal();
}
let TOAST_T=0;
function toast(msg){
  let el=$("toast"); if(!el){ el=document.createElement("div"); el.id="toast"; el.setAttribute("role","status"); document.body.appendChild(el); }
  el.textContent=msg; el.hidden=false; clearTimeout(TOAST_T); TOAST_T=setTimeout(()=>{ el.hidden=true; },2800);
}

// ---- אירועים במסך הסידור (האזנה אחת על main) ----
// ביטול פעולה + שמירת טיוטה במכשיר (כדי ששום עבודה לא תלך לאיבוד אם הדף נסגר)
let UNDO=[], LAST=null, ORIG=null;
const DRAFT_KEY="gordon_shmira_draft";
const touch=()=>{
  if(LAST!==null){ UNDO.push(LAST); if(UNDO.length>60) UNDO.shift(); }
  LAST=JSON.stringify(DRAFT); DIRTY=LAST!==ORIG; BARMSG="";
  if(DIRTY) LS(DRAFT_KEY,JSON.stringify({base:ORIG,d:DRAFT,t:Date.now()})); else LS(DRAFT_KEY,null);
  renderBar();
};
function undo(){ if(!UNDO.length) return; DRAFT=JSON.parse(UNDO.pop()); LAST=JSON.stringify(DRAFT); DIRTY=LAST!==ORIG;
  if(DIRTY) LS(DRAFT_KEY,JSON.stringify({base:ORIG,d:DRAFT,t:Date.now()})); else LS(DRAFT_KEY,null); render(); toast("↩ הפעולה האחרונה בוטלה"); }
$("main").addEventListener("click",e=>{
  if(!EDIT) return;
  const t=e.target.closest("[data-act]"); if(!t) return;
  const B=DRAFT, a=t.dataset.act, i=+t.dataset.i;
  if(a==="cell"){ const {b,z,d}=t.dataset; if(SEL){ toggle(b,z,+d,SEL); render(); } else cellDialog(b,z,+d); return; }
  if(a==="sel"){ SEL=SEL===t.dataset.p?null:t.dataset.p; render(); return; }
  if(a==="unsel"){ SEL=null; render(); return; }
  if(a==="gomiss"||a==="goaway"){ const el=document.querySelector(a==="gomiss"?"[data-act=cell].miss":"[data-act=cell] .p.away");
    if(el){ const c=el.closest("[data-act=cell]"); if(MQ.matches){ DAY=+c.dataset.d; render(); const c2=document.querySelector('[data-act=cell][data-b="'+c.dataset.b+'"][data-z="'+c.dataset.z+'"][data-d="'+c.dataset.d+'"]'); c2.scrollIntoView({block:"center",behavior:"smooth"}); c2.focus({preventScroll:true}); }
      else { c.scrollIntoView({block:"center",behavior:"smooth"}); c.focus({preventScroll:true}); } }
    return; }
  if(a==="zneed"){ const z=B.zones[i]; z.need=Math.max(0,Math.min(4,(z.need||0)+(+t.dataset.dir))); touch(); render(); return; }
  if(a==="bday"){ const k=B.breaks[i], j=+t.dataset.j;
    if(k.days[j]&&hasAssign(B,p=>p[0]===k.id&&+p[2]===j)&&!confirm("ביום "+DAYS[j]+" כבר שובצו שומרים להפסקה הזו. לבטל את היום ולמחוק אותם?")) return;
    k.days[j]=k.days[j]?0:1; prune(B); touch(); render(); return; }
  if(a==="badd"){ const last=B.breaks[B.breaks.length-1];
    B.breaks.push({id:newId("b"),name:"",time:"10:00-10:20",after:2,days:[1,1,1,1,1,0],zones:last?last.zones.slice():B.zones.map(z=>z.id)}); }
  else if(a==="bdel"){ const k=B.breaks[i]; if(hasAssign(B,p=>p[0]===k.id)&&!confirm("למחוק את ההפסקה "+k.time+" עם כל השיבוצים שבה?")) return; B.breaks.splice(i,1); }
  else if(a==="zadd"){ B.zones.push({id:newId("z"),name:"אזור חדש",need:1}); }
  else if(a==="zdel"){ const z=B.zones[i]; if(hasAssign(B,p=>p[1]===z.id)&&!confirm('למחוק את האזור "'+z.name+'" עם כל השיבוצים שבו?')) return; B.zones.splice(i,1); }
  else if(a==="zmv"){ const j=i+(+t.dataset.dir); if(j<0||j>=B.zones.length) return; [B.zones[i],B.zones[j]]=[B.zones[j],B.zones[i]]; }
  else return;
  prune(B); touch(); render();
  if(a==="zadd"){ const inp=document.querySelector('[data-f="zname"][data-i="'+(B.zones.length-1)+'"]'); if(inp){ inp.focus(); inp.select(); } }
});
$("main").addEventListener("click",e=>{ const t=e.target.closest("[data-day]"); if(t){ DAY=+t.dataset.day; render(); } });
(MQ.addEventListener?MQ.addEventListener("change",()=>{ if(USER&&BOARD) render(); }):MQ.addListener(()=>{ if(USER&&BOARD) render(); }));
$("main").addEventListener("keydown",e=>{ if(EDIT&&(e.key==="Enter"||e.key===" ")&&e.target.matches&&e.target.matches("[data-act=cell]")){ e.preventDefault(); e.target.click(); } });
$("main").addEventListener("change",e=>{
  if(!EDIT) return;
  const t=e.target, f=t.dataset&&t.dataset.f; if(!f) return;
  const B=DRAFT, i=+t.dataset.i, k=B.breaks[i]; let re=false;
  if(f==="title") B.title=clean(t.value);
  else if(f==="bname"){ k.name=clean(t.value); }
  else if(f==="bt0"||f==="bt1"){ const p=[tOut(tIn(k.time,0)),tOut(tIn(k.time,1))]; p[f==="bt0"?0:1]=tOut(t.value); k.time=p[0]+"-"+p[1]; }
  else if(f==="bafter") k.after=+t.value;
  else if(f==="bday"){ const j=+t.dataset.j;
    if(!t.checked&&hasAssign(B,p=>p[0]===k.id&&+p[2]===j)&&!confirm("ביום "+DAYS[j]+" כבר יש שיבוצים בהפסקה הזו. לבטל את היום ולמחוק אותם?")){ t.checked=true; return; }
    k.days[j]=t.checked?1:0; }
  else if(f==="bz"){ const z=t.dataset.z;
    if(!t.checked&&hasAssign(B,p=>p[0]===k.id&&p[1]===z)&&!confirm("באזור הזה כבר יש שיבוצים בהפסקה הזו. להסיר אותו ולמחוק אותם?")){ t.checked=true; return; }
    k.zones=t.checked?[...k.zones,z]:k.zones.filter(x=>x!==z); }
  else if(f==="zname"){ B.zones[i].name=clean(t.value)||"אזור"; re=true; }
  else if(f==="zneed") B.zones[i].need=Math.max(0,Math.min(4,Math.round(+t.value)||0));
  else return;
  prune(B); touch(); if(re||f==="bt0"||f==="bt1"||f==="bname") render(); else renderBar();
});

function renderBar(){
  const bar=$("bar"); bar.hidden=!EDIT||(MANAGE&&!DIRTY&&!UNDO.length&&!BARMSG); if(bar.hidden) return;
  bar.innerHTML='<span class="msg">'+(BARMSG?'<span class="err">'+esc(BARMSG)+'</span>':DIRTY?"✏️ יש שינויים - לא לשכוח ללחוץ \"שמירה\"":"אין שינויים עדיין")+'</span>'
    +'<button class="btn" id="eundo"'+(SAVING||!UNDO.length?" disabled":"")+'>↩ ביטול פעולה</button>'
    +'<button class="btn" id="ecancel"'+(SAVING||(MANAGE&&!DIRTY)?" disabled":"")+'>'+(MANAGE?"ביטול השינויים":DIRTY?"יציאה בלי לשמור":"חזרה ללוח")+'</button>'
    +'<button class="btn pri big" id="esave"'+(SAVING||!DIRTY?" disabled":"")+'>'+(SAVING?"שומר…":"💾 שמירה")+'</button>';
  $("ecancel").onclick=()=>{
    if(MANAGE){ if(!confirm("לבטל את כל השינויים ולחזור ללוח השמור?")) return; DRAFT=clone(BOARD); LAST=ORIG; UNDO=[]; DIRTY=false; BARMSG=""; SEL=null; LS(DRAFT_KEY,null); render(); return; }
    if(DIRTY&&!confirm("לצאת בלי לשמור? כל השינויים יימחקו.")) return; EDIT=false; DRAFT=null; DIRTY=false; BARMSG=""; SEL=null; UNDO=[]; LS(DRAFT_KEY,null); VIEW="all"; render(); };
  $("eundo").onclick=undo;
  $("esave").onclick=save;
}
async function startEdit(){
  if(DUTY_API&&!hasKey()){
    $("main").innerHTML='<section class="card" style="text-align:center;margin-top:2rem"><div style="font-size:2.4rem">🔑</div><h2>צריך לפתוח את קישור העריכה פעם אחת</h2>'
      +'<p class="sub" style="margin-top:.5rem">כדי לשמור שינויים מהמכשיר הזה, פותחים בו פעם אחת את הקישור שנשלח במייל (אסיף יכול להעביר אותו). אחרי זה הדף זוכר.</p></section>';
    return; }
  await loadTT();
  DRAFT=clone(BOARD); ORIG=JSON.stringify(BOARD); LAST=ORIG; UNDO=[]; DIRTY=false; BARMSG=""; SEL=null; ETAB="asg"; EDIT=true;
  try{ const s=JSON.parse(LS(DRAFT_KEY)||"null");
    if(s&&s.base===ORIG&&valid(s.d)&&JSON.stringify(s.d)!==ORIG&&confirm("יש סידור שהתחלת ועוד לא שמרת ("+new Date(s.t).toLocaleString("he-IL",{weekday:"long",hour:"2-digit",minute:"2-digit"})+").\nלהמשיך ממנו?")){
      DRAFT=s.d; LAST=JSON.stringify(DRAFT); DIRTY=true; }
    else if(s) LS(DRAFT_KEY,null);
  }catch(e){ LS(DRAFT_KEY,null); }
  // מעבר ממצב ניסיון לשרת: סידור שנשמר רק במכשיר הזה מוצע להעלאה כשבשרת עוד אין לוח
  try{ const l=JSON.parse(LS("gordon_shmira_local2")||"null");
    if(DUTY_API&&!DIRTY&&REV===0&&SRC==="embedded"&&valid(l)&&JSON.stringify(l)!==ORIG){
      if(confirm("נמצא סידור שנשמר קודם רק במכשיר הזה (במצב ניסיון).\nלהעלות אותו עכשיו כדי שכל הצוות יראה? (אחרי זה לוחצים \"שמירה\")")){ DRAFT=l; LAST=JSON.stringify(DRAFT); DIRTY=true; }
      else LS("gordon_shmira_local2",null);
    }
  }catch(e){}
  render();
}
async function save(){
  prune(DRAFT);
  const done=()=>{ BOARD=DRAFT; UNDO=[]; DIRTY=false; LS(DRAFT_KEY,null);
    if(MANAGE){ DRAFT=clone(BOARD); ORIG=JSON.stringify(BOARD); LAST=ORIG; } else { EDIT=false; DRAFT=null; SEL=null; VIEW="all"; }
    render(); toast("✓ הלוח נשמר"+(DUTY_API?" והצוות רואה אותו":" (במכשיר הזה)")); };
  if(!DUTY_API){ LS("gordon_shmira_local2",JSON.stringify(DRAFT)); SRC="local"; done(); return; }
  SAVING=true; BARMSG=""; renderBar();
  const sent=JSON.stringify(DRAFT); let res=null;
  try{ const r=await fetch(DUTY_API,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},redirect:"follow",
        body:JSON.stringify({key:LS("gordon_skey"),name:USER.n,rev:REV,board:DRAFT})}); res=await r.json(); }catch(e){ res=null; }
  if(!res){   // התשובה לא נקראה (דפדפן/רשת) - בודקים מול השרת אם השמירה נקלטה
    try{ const d=await jsonp(DUTY_API,{}); if(d&&d.ok&&JSON.stringify(d.board)===sent) res={ok:true,rev:d.rev}; }catch(e){}
  }
  SAVING=false;
  if(res&&res.ok){ REV=res.rev||REV+1; SRC="server"; LS("gordon_shmira_local2",null); done(); }
  else { BARMSG=(res&&res.error)||"השמירה נכשלה - בדקו את החיבור ונסו שוב"; renderBar(); }
}
document.addEventListener("keydown",e=>{ if(EDIT&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)){ e.preventDefault(); undo(); } });
window.addEventListener("beforeunload",e=>{ if(EDIT&&DIRTY){ e.preventDefault(); e.returnValue=""; } });
document.addEventListener("visibilitychange",async()=>{ if(!document.hidden&&USER&&!EDIT&&DUTY_API){ const r=REV; await loadBoard(); if(REV!==r&&!EDIT) render(); } });

async function start(){
  await loadBoard();
  if(MANAGE){
    if(!canEdit()){ $("nav").innerHTML=""; $("ttl").textContent="";
      $("who").innerHTML=esc(USER.n)+'<button id="lo">יציאה</button>'; $("lo").onclick=()=>{ setUser(null); showLogin(); };
      $("main").innerHTML='<section class="card" style="text-align:center;margin-top:2rem"><div style="font-size:2.4rem">🔒</div><h2>הדף הזה לניהול הלוח בלבד</h2>'
        +'<p class="sub" style="margin:.5rem 0 1rem">ניהול לוח השמירות פתוח לצוות ההנהלה ולאחראי הביטחון.</p><a class="btn pri big" href="shmira.html" style="text-decoration:none;display:inline-block">לשמירות שלי</a></section>';
      return; }
    await startEdit(); return;
  }
  if(canEdit()&&!dutiesOf(BOARD,USER.n).length) VIEW="all"; render();
}
(async function(){
  await loadAccess();
  const saved=LS("gordon_auth");
  if(saved&&!ACCESS[saved]) await waitUsers();
  if(saved&&ACCESS[saved]){ setUser(saved); start(); waitUsers().then(()=>{ if(USER_H&&!ACCESS[USER_H]){ setUser(null); showLogin("ההרשאה שלך הוסרה - פנו למנהל/ת"); } }); }
  else { $("main").innerHTML=""; showLogin(); }
})();

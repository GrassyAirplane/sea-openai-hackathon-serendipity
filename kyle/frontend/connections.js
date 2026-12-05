"use strict";
const $ = id => document.getElementById(id);
const labels = {
  en: {
    eyebrow:"Profile settings", title:"Connected accounts",
    intro:"Choose a platform to connect. Platforms marked “Demo available” show sample data.",
    spotify:"Verify your Spotify account ID. Listening history stays on Spotify.",
    youtube:"Verify the ID of your YouTube channel. Watch history stays on YouTube.",
    linkedin:"Verify your LinkedIn member ID. Your work history and contacts stay on LinkedIn.",
    instagram:"Link a creator or business account using Instagram Login.",
    reddit:"Link your Reddit account using its account ID.",
    x:"Verify your X account ID. Serendipity only looks up your account.",
    threads:"Verify the account ID associated with your Threads profile.",
    facebook:"Link your Facebook account using its app-specific ID.",
    tiktok:"Link your TikTok account using its app-specific ID.",
    discord:"Verify your Discord user ID.",
    preview:"You can connect here for this browser session. Use your interview link to save connections to your profile.", unavailable:"Coming online once the app is registered",
    ready:"Available", linked:"Linked", connect:"Connect", disconnect:"Disconnect", signedOut:"Available",
    cancelled:"Authorization cancelled.", failed:"The connection could not be verified. You can try again.",
    saved:"Account linked.", removed:"Connection removed from Serendipity.", expired:"Your personal link has expired. Request a new one from your interview organizer.",
    error:"Couldn’t load your account settings. Refresh to try again.", pending:"Working…",
    demo:"Demo available", pulling:"Pulling…", pullingToast:"Pulling {brand} data…",
    sampleId:"Sample account ID", demoProfile:"Demo profile", pulled:"{brand} demo profile is ready.",
    nowReady:"{brand} is ready. Select Connect to approve access.",
    connecting:"Connecting…", authorizing:"Approve the connection in the {brand} popup.",
    unavailablePopup:"{brand} is waiting for app setup. Try again once it’s available.",
    blocked:"Allow popups for this site, then select Connect again.", timedOut:"The sign-in request expired. Select Connect to try again.",
    inspect:"View data access", scope:"Requested permission", basic:"Basic account access (no additional scopes)",
    identifier:"Saved identifier", linkedAt:"Linked on", empty:"No account data saved for this connection.",
    privacy:"How Serendipity uses these connections",
    terms:"Linking is optional. The project team stores the platform account or channel ID and the time you linked it. Access tokens are used once to verify the ID and then discarded. These records are kept out of matching and AI prompts. Select Disconnect to erase the local link. You can also remove the app’s permission in your platform account settings. For access, corrections or help, contact the organizer who provided your personal link."
  },
  ms: {
    eyebrow:"Tetapan profil", title:"Akaun terpaut",
    intro:"Pilih platform untuk dipautkan. Platform bertanda “Demo tersedia” memaparkan data contoh.",
    spotify:"Sahkan ID akaun Spotify anda. Sejarah pendengaran kekal di Spotify.",
    youtube:"Sahkan ID saluran YouTube anda. Sejarah tontonan kekal di YouTube.",
    linkedin:"Sahkan ID ahli LinkedIn anda. Sejarah pekerjaan dan kenalan kekal di LinkedIn.",
    instagram:"Pautkan akaun pencipta atau perniagaan melalui log masuk Instagram.",
    reddit:"Pautkan akaun Reddit anda menggunakan ID akaun.",
    x:"Sahkan ID akaun X anda. Serendipity hanya menyemak identiti akaun anda.",
    threads:"Sahkan ID akaun yang dikaitkan dengan profil Threads anda.",
    facebook:"Pautkan akaun Facebook anda menggunakan ID khusus aplikasi.",
    tiktok:"Pautkan akaun TikTok anda menggunakan ID khusus aplikasi.",
    discord:"Sahkan ID pengguna Discord anda.",
    preview:"Anda boleh memautkan akaun untuk sesi pelayar ini. Gunakan pautan temu bual untuk menyimpan sambungan pada profil anda.", unavailable:"Menunggu persediaan platform",
    ready:"Tersedia", linked:"Dipautkan", connect:"Pautkan", disconnect:"Nyahpaut", signedOut:"Tersedia",
    cancelled:"Kebenaran dibatalkan.", failed:"Sambungan tidak dapat disahkan. Anda boleh mencuba lagi.",
    saved:"Akaun telah dipautkan.", removed:"Pautan telah dipadam daripada Serendipity.", expired:"Pautan peribadi anda telah tamat tempoh. Minta pautan baharu daripada penganjur temu bual.",
    error:"Tetapan akaun gagal dimuatkan. Muat semula untuk mencuba lagi.", pending:"Sedang diproses…",
    demo:"Demo tersedia", pulling:"Memuatkan…", pullingToast:"Sedang memuatkan data {brand}…",
    sampleId:"Contoh ID akaun", demoProfile:"Profil demo", pulled:"Profil demo {brand} sudah tersedia.",
    nowReady:"{brand} kini tersedia. Pilih Pautkan untuk meluluskan akses.",
    connecting:"Memautkan…", authorizing:"Luluskan sambungan dalam tetingkap timbul {brand}.",
    unavailablePopup:"{brand} sedang menunggu persediaan aplikasi. Cuba lagi apabila tersedia.",
    blocked:"Benarkan tetingkap timbul untuk laman ini, kemudian pilih Pautkan sekali lagi.", timedOut:"Permintaan log masuk telah tamat tempoh. Pilih Pautkan untuk mencuba lagi.",
    inspect:"Lihat akses data", scope:"Kebenaran yang diminta", basic:"Akses akaun asas (tanpa skop tambahan)",
    identifier:"Pengecam yang disimpan", linkedAt:"Tarikh dipautkan", empty:"Tiada data akaun disimpan untuk sambungan ini.",
    privacy:"Cara Serendipity menggunakan pautan ini",
    terms:"Memautkan akaun adalah pilihan. Pasukan projek menyimpan ID akaun atau saluran dan masa anda memautkannya. Token akses digunakan sekali untuk mengesahkan ID dan kemudian dibuang. Rekod ini tidak digunakan untuk pemadanan atau dihantar kepada AI. Pilih Nyahpaut untuk memadam pautan tempatan. Anda juga boleh menarik balik kebenaran aplikasi dalam tetapan akaun platform. Untuk akses, pembetulan atau bantuan, hubungi penganjur yang memberi anda pautan peribadi."
  }
};
let lang = sessionStorage.getItem("sc-language") === "ms" ? "ms" : "en";
let state = {participant:false, providers:[]}, busy = false;
const demoPreviews = new Set();
// Fictional details for one demo participant, shown only in the local preview.
const demoProfiles = {
  spotify: {
    en: [["Favourite genres", "Malaysian indie pop and acoustic folk"], ["Favourite artists", "Yuna, Zee Avi"], ["On repeat", "Acoustic sessions on the LRT ride home"]],
    ms: [["Genre kegemaran", "Pop indie Malaysia dan folk akustik"], ["Artis kegemaran", "Yuna, Zee Avi"], ["Kerap dimainkan", "Sesi akustik semasa perjalanan pulang dengan LRT"]]
  },
  youtube: {
    en: [["Favourite topics", "Malaysian street food and hiking near KL"], ["Video preference", "Short trail guides and step-by-step recipes"]],
    ms: [["Topik kegemaran", "Makanan jalanan Malaysia dan kembara sekitar KL"], ["Pilihan video", "Panduan denai ringkas dan resipi langkah demi langkah"]]
  },
  linkedin: {
    en: [["Job title", "Product Designer"], ["Industry", "Financial technology"], ["Work location", "Kuala Lumpur"]],
    ms: [["Jawatan", "Pereka Produk"], ["Industri", "Teknologi kewangan"], ["Lokasi kerja", "Kuala Lumpur"]]
  },
  instagram: {
    en: [["Favourite subjects", "Street photography and café interiors"], ["Saved ideas", "Photo walks around Pasar Seni"]],
    ms: [["Subjek kegemaran", "Fotografi jalanan dan hiasan dalaman kafe"], ["Idea disimpan", "Sesi fotografi sekitar Pasar Seni"]]
  },
  reddit: {
    en: [["Interests", "Trail conditions and mechanical keyboards"], ["Favourite discussions", "First-hand reviews before a weekend hike"]],
    ms: [["Minat", "Keadaan denai dan papan kekunci mekanikal"], ["Perbincangan kegemaran", "Ulasan pendaki sebelum mendaki pada hujung minggu"]]
  },
  x: {
    en: [["Topics followed", "KL public transport and urban design"], ["Reading preference", "Maps and illustrated explainers"]],
    ms: [["Topik diikuti", "Pengangkutan awam KL dan reka bentuk bandar"], ["Pilihan bacaan", "Peta dan penerangan bergambar"]]
  },
  threads: {
    en: [["Conversation topics", "Local indie gigs and acoustic covers"], ["Weekend plans", "Small live shows around KL"]],
    ms: [["Topik perbualan", "Gig indie tempatan dan saduran lagu akustik"], ["Rancangan hujung minggu", "Persembahan kecil sekitar KL"]]
  },
  facebook: {
    en: [["Event interests", "Weekend craft markets and live music"], ["Community interests", "Neighbourhood walks"]],
    ms: [["Acara diminati", "Pasar kraf hujung minggu dan muzik langsung"], ["Minat komuniti", "Berjalan kaki sekitar kejiranan"]]
  },
  tiktok: {
    en: [["Favourite videos", "Hawker recipes and kopi brewing tips"], ["Preferred format", "One-minute kitchen tutorials"]],
    ms: [["Video kegemaran", "Resipi penjaja dan petua membancuh kopi"], ["Format pilihan", "Tutorial memasak satu minit"]]
  },
  discord: {
    en: [["Community interests", "Board games and design critiques"], ["Favourite activity", "Co-op game nights"]],
    ms: [["Minat komuniti", "Permainan papan dan ulasan reka bentuk"], ["Aktiviti kegemaran", "Malam permainan secara berpasukan"]]
  }
};
let currentFlow = null, toastKey = "", toastBrand = "", toastTimer;
function drawToast() {
  $("toast").textContent = toastKey ? labels[lang][toastKey].replace("{brand}", toastBrand) : "";
}
function toast(key, brand = "", persistent = false) {
  clearTimeout(toastTimer);
  toastKey = key;
  toastBrand = brand;
  drawToast();
  if (!persistent) toastTimer = setTimeout(() => {toastKey = ""; drawToast()}, 6500);
}
function brandIcon(id) {
  const icon = el("span", "icon " + id, "");
  icon.setAttribute("aria-hidden", "true");
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", brands[id].viewBox);
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", brands[id].path);
  svg.append(path);
  icon.append(svg);
  return icon;
}
function el(tag, cls, text) {
  const node = document.createElement(tag); node.className=cls; node.textContent=text; return node;
}
function render() {
  const t=labels[lang]; document.documentElement.lang=lang;
  document.title=t.title+" · Serendipity";
  for(const key of ["eyebrow","title","intro","privacy","terms"]) $(key).textContent=t[key];
  for(const code of ["en","ms"]) $(code).setAttribute("aria-pressed", String(code===lang));
  $("notice").textContent=!state.participant && state.providers.length ? t.preview : "";
  $("providers").replaceChildren(...state.providers.map(p=>{
    const row=el("article","",""), detail=el("div","",""), icon=brandIcon(p.id);
    detail.append(el("h2","",brands[p.id].name),el("p","",t[p.id]),el("span","state"+(p.linked?" linked":""),
      p.linked?t.linked:!p.configured?t.demo:state.participant?t.ready:t.signedOut));
    if (!p.linked && !p.configured && demoPreviews.has(p.id)) {
      const profile = el("dl","demo-profile","");
      for (const [label, value] of demoProfiles[p.id][lang]) {
        profile.append(el("dt","",label), el("dd","",value));
      }
      detail.append(el("h3","demo-heading",t.demoProfile),profile,el("p","",t.sampleId+" · demo-"+p.id+"-001"));
    }
    const button=el("button","action"+(p.linked?" disconnect":""),p.linked?t.disconnect:t.connect);
    if(currentFlow?.provider===p.id) {
      button.textContent=currentFlow.demo ? t.pulling : t.connecting;
      button.setAttribute("aria-busy","true");
    }
    button.setAttribute("aria-label",button.textContent+" "+brands[p.id].name);
    button.disabled=busy || Boolean(currentFlow);
    button.onclick=()=>change(p);
    const access=el("details","data-access","");
    access.append(el("summary","",t.inspect),el("p","",t.scope+" · "+(p.requested_scope || t.basic)));
    if(p.saved){
      const date=new Date(p.saved.linked_at*1000).toLocaleString(lang==="ms"?"ms-MY":"en-MY");
      access.append(el("p","",t.identifier+" · "+p.saved.account_id),el("p","",t.linkedAt+" · "+date));
    }else{
      access.append(el("p","",t.empty));
    }
    row.append(icon,detail,button,access); return row;
  }));
}
async function request(path, options) {
  const r=await fetch("/connections/"+path,options);
  if(!r.ok){const e=new Error();e.status=r.status;throw e}return r.json();
}
const results = {linked:"saved", cancelled:"cancelled", failed:"failed", setup:"unavailablePopup"};
let lastAttempt = null;

async function finish(attempt, result) {
  if (attempt !== lastAttempt) return;
  clearInterval(attempt.watch);
  try {
    const updated = await request("status");
    if (attempt !== lastAttempt) return;
    state = updated;
    const linked = state.providers.some(p => p.id === attempt.provider && p.linked);
    toast(linked ? "saved" : result === "linked" ? "failed" : result, brands[attempt.provider].name);
  } catch {
    if (attempt !== lastAttempt) return;
    toast("error");
  }
  currentFlow = null;
  render();
}
window.addEventListener("storage", event => {
  if (event.key !== "sc-link-result" || !event.newValue) return;
  let data;
  try { data = JSON.parse(event.newValue) } catch { return }
  const attempt = lastAttempt;
  if (!attempt || attempt.id !== data.flow || attempt.provider !== data.provider ||
      !Object.hasOwn(results, data.result)) return;
  // A provider may isolate its popup and make the original window handle appear closed.
  // Accept the eventual callback for this attempt and verify the link with the server.
  void finish(attempt, data.result === "linked" ? "linked" : results[data.result]);
});

async function connect(p) {
  if (currentFlow) return;
  const brand = brands[p.id].name;
  if (!p.configured) {
    lastAttempt = null;
    currentFlow = {provider:p.id, demo:true};
    demoPreviews.delete(p.id);
    toast("pullingToast", brand, true);
    render();
    const previewDelay = new Promise(resolve => setTimeout(resolve, 1300));
    let result = "error";
    try {
      state = await request("status", {signal:AbortSignal.timeout(10000)});
      const provider = state.providers.find(item => item.id === p.id);
      if (provider?.linked) result = "saved";
      else if (provider) result = provider.configured ? "nowReady" : "pulled";
    } catch {
      // Keep the current rows usable if the availability check fails.
    }
    await previewDelay;
    if (result === "pulled") demoPreviews.add(p.id);
    currentFlow = null;
    render();
    toast(result, brand);
    return;
  }

  // Reserve the window during the click, then navigate it straight to the provider.
  const popup = window.open("about:blank", "_blank", "popup,width=520,height=680");
  if (!popup) { toast("blocked"); return }
  const attempt = {id:crypto.randomUUID(), provider:p.id, popup};
  lastAttempt = currentFlow = attempt;
  try {
    popup.opener = null;
    popup.sessionStorage.setItem("sc-link-flow", JSON.stringify({
      id:attempt.id, provider:p.id, lang, tab:false
    }));
    toast("authorizing", brand, true);
    render();
    if (!state.participant) {
      await request("session", {method:"POST", headers:{"Content-Type":"application/json"}, body:"{}"});
    }
    const {url} = await request("link/" + p.id, {method:"POST"});
    if (popup.closed) { await finish(attempt, "cancelled"); return }
    popup.location.replace(url);
    const deadline = Date.now() + 600000;
    attempt.watch = setInterval(() => {
      if (currentFlow !== attempt) { clearInterval(attempt.watch); return }
      if (popup.closed) void finish(attempt, "cancelled");
      else if (Date.now() >= deadline) void finish(attempt, "timedOut");
    }, 800);
  } catch (error) {
    popup.close();
    await finish(attempt, error.status === 503 ? "unavailablePopup" : "failed");
  }
}
async function change(p){
  if(!p.linked){connect(p);return}
  lastAttempt=null;busy=true;render();
  try{
    await request("link/"+p.id,{method:"DELETE"});
    state=await request("status");toast("removed");
  }catch(e){toast(e.status===401?"expired":"failed")}
  busy=false;render();
}
for(const code of ["en","ms"]) $(code).onclick=()=>{lang=code;sessionStorage.setItem("sc-language",code);drawToast();render()};
async function init(){
  const invite=new URLSearchParams(location.hash.slice(1)).get("invite");
  const result=new URLSearchParams(location.search).get("result");
  if(result && sessionStorage.getItem("sc-link-flow")){
    location.replace("/connections/authorize?result="+encodeURIComponent(result));return;
  }
  history.replaceState(null,"",location.pathname);
  render();
  try{
    if(invite) await request("session",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({invite})});
    state=await request("status");
    if (Object.hasOwn(results, result)) toast(result==="linked" && !state.providers.some(p=>p.linked) ? "failed" : results[result]);
  }catch(e){toast(e.status===401?"expired":"error")}
  $("providers").setAttribute("aria-busy","false");render();
}
init();

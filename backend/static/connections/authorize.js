"use strict";
(async function(){
  // The external provider never gets a handle to the original window.
  window.opener=null;
  const params=new URLSearchParams(location.search);
  const responses=["linked","cancelled","failed","setup"];
  let flow;
  if(params.has("result")){
    try{flow=JSON.parse(sessionStorage.getItem("sc-link-flow"))}catch{}
  }else{
    flow={id:params.get("flow"),provider:params.get("provider"),lang:params.get("lang"),tab:params.get("mode")==="tab"};
  }
  const bm=flow?.lang==="ms", t=(en,ms)=>bm?ms:en;
  const valid=flow && typeof flow.id==="string" && Object.hasOwn(brands,flow.provider);
  document.documentElement.lang=bm?"ms":"en";
  const provider=valid?brands[flow.provider].name:"";
  document.getElementById("platform").textContent=provider;
  const heading=document.getElementById("heading"), status=document.getElementById("status"), back=document.getElementById("back");
  heading.textContent=t("Connect account","Pautkan akaun");
  function finish(result){
    sessionStorage.removeItem("sc-link-flow");
    const messages={
      linked:t("Account connected.","Akaun telah dipautkan."),
      cancelled:t("Authorization cancelled.","Kebenaran dibatalkan."),
      failed:t("We couldn’t verify the connection. Please return and try again.","Kami tidak dapat mengesahkan sambungan. Sila kembali dan cuba lagi."),
      setup:t("Serendipity needs to finish setting up this connection before "+provider+" can open its authorization page.",
              "Serendipity perlu melengkapkan persediaan sambungan sebelum "+provider+" boleh membuka halaman kebenarannya.")
    };
    status.textContent=messages[result];
    if(valid && !flow.tab) {
      // Only a completion signal crosses windows. The opener reads actual account state from the server.
      try{
        localStorage.setItem("sc-link-result",JSON.stringify({flow:flow.id,provider:flow.provider,result}));
        localStorage.removeItem("sc-link-result");
      }catch{}
      window.close();
    }
    back.hidden=false;
    back.textContent=flow?.tab?t("Back to accounts","Kembali ke akaun"):t("Close window","Tutup tetingkap");
    back.onclick=()=>{
      if(!flow?.tab)window.close();
      location.replace("/connections");
    };
    if(flow?.tab && ["linked","cancelled"].includes(result)) location.replace("/connections?result="+result);
  }
  if(!valid){finish("failed");return}
  if(params.has("result")){
    const result=params.get("result");
    finish(responses.includes(result)?result:"failed");return;
  }
  sessionStorage.setItem("sc-link-flow",JSON.stringify(flow));
  status.textContent=t("Opening "+provider+"…","Membuka "+provider+"…");
  try{
    const settings=await fetch("/connections/status");
    if(!settings.ok)throw Error();
    const state=await settings.json();
    if(!state.providers.find(p=>p.id===flow.provider)?.configured){finish("setup");return}
    if(!state.participant && !state.temporary){
      const session=await fetch("/connections/session",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
      if(!session.ok)throw Error();
    }
    const start=await fetch("/connections/link/"+flow.provider,{method:"POST"});
    if(!start.ok)throw Error();
    location.replace((await start.json()).url);
  }catch{finish("failed")}
})();

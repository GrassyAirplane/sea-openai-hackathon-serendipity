import {readFile} from 'node:fs/promises';
import path from 'node:path';
import type {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
const asset=path.resolve(process.cwd(),'../asset');
const types:Record<string,string>={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.png':'image/png','.jpg':'image/jpeg','.bin':'application/octet-stream'};
export async function GET(request:NextRequest,{params}:{params:Promise<{path?:string[]}>}){
 const segments=(await params).path||[];
 const relative=segments.join('/')||'index.html';
 if(relative==='api/kyle/day'&&process.env.DEMO_MODE==='false'){const live=await forwardBackend(request,'/world/api/kyle/day');if(live.ok)return live;}
 if(relative==='api/kyle/day')return new Response(await readFile(path.resolve(process.cwd(),'public/world-data/day-1.json')),{headers:{'content-type':'application/json','cache-control':'no-store'}});
 let root=path.join(asset,'mamak'), file=relative;
 if(['outdoor','people','venues','mrt'].includes(segments[0])){root=asset;}
 else if(segments[0]==='vendor'){root=path.resolve(process.cwd(),'node_modules/three');file=segments.slice(1).join('/');}
 const resolved=path.resolve(root,file);
 if(!resolved.startsWith(root+path.sep)||!['.html','.mjs','.js','.json','.glb','.png','.jpg','.jpeg','.bin'].includes(path.extname(resolved)))return new Response('Not found',{status:404});
 try{
 const bytes=await readFile(resolved);const extension=path.extname(resolved);let body:BodyInit=new Uint8Array(bytes);
 if(['.html','.mjs','.js','.json'].includes(extension)){
 let source=bytes.toString('utf8').replaceAll('/Mamak_Scene.glb','/world-view/Mamak_Scene.glb').replace(/(["'`])\/(outdoor|people|venues|mrt|vendor|api\/kyle)\//g,'$1/world-view/$2/');
 if(relative==='index.html'){
 source=source.replace('<head>','<head><base href="/world-view/">');
 source=source.replace('City / Bandar</a>','City</a>').replace('Station / Stesen</a>','Station</a>').replace('Train / Tren</a>','Train</a>').replace('Pause / Jeda</button>','Pause</button>').replace('Controls / Kawalan</button>','Controls</button>');
 if(new URL(request.url).searchParams.get('embedded')==='1')source=source.replace('</head>','<style>header,#resident-card,.dock-info{display:none!important}body{background:#eee6f0}canvas{width:100vw;height:100vh}#map-dock{width:max-content;max-width:calc(100vw - 24px);bottom:14px;padding:8px 10px;border-radius:28px;background:#fbf7f9e8;border:1px solid #ffffffb3;box-shadow:0 8px 28px #70587c18;backdrop-filter:blur(18px)}.dock-main{flex-wrap:wrap;justify-content:center;gap:4px}.dock-main .scenes{justify-content:center;flex-wrap:wrap}.dock-tools{border:0;padding:0;gap:3px}#map-dock button,.dock-main .scenes a{background:transparent;border:0;border-radius:99px;color:#776481;font:12px system-ui;padding:9px 11px}.dock-main .scenes a[aria-current=page],#map-dock #controls,#map-dock #dock-motion[aria-pressed=true]{background:#e9dfed;color:#665173}#map-dock button:hover,.dock-main .scenes a:hover{background:#eee5f1}#map-dock button:focus-visible,.dock-main a:focus-visible{outline:2px solid #9976ad;outline-offset:2px}.panel{top:auto;bottom:122px;right:12px;max-height:calc(100vh - 145px);background:#fbf7f9ed;color:#665173;border-color:#e1d5e7;border-radius:22px;backdrop-filter:blur(18px)}.panel button{color:#776481;background:#f5edf8;border-color:#e1d5e7}.panel button[aria-pressed=true]{background:#e9dfed;color:#665173}@media(max-width:430px){#map-dock{border-radius:24px;padding:7px;bottom:10px}#map-dock button,.dock-main .scenes a{font-size:11px;padding:8px 9px}.panel{bottom:128px;width:min(270px,calc(100vw - 24px));max-height:calc(100vh - 150px)}}</style></head>');
 }
 if(relative==='viewer.mjs'){
 source=source.replaceAll("'Close / Tutup':'Controls / Kawalan'","'Close':'Controls'").replaceAll("Pause / Jeda","Pause").replaceAll("Play / Main","Play");
 // Start the platform world beside the river crossing, without changing other scene cameras.
 source=source.replace('.radius;view(...config.overview,true);',".radius;if(isWorld&&params.get('framing')==='quay')view([10,36,47],[10,0,0]);else view(...config.overview,true);");
 source=source.replace('if(!follow)view(...config.overview,true);',"if(!follow&&params.get('framing')!=='quay')view(...config.overview,true);");
 source=source.replaceAll("if(params.has('people'))", "if(params.has('embedded'))url.searchParams.set('embedded','1');if(params.has('people'))");
 source+=`
let postedTick=-1;window.addEventListener('message',event=>{if(event.origin!==location.origin||event.source!==parent)return;const message=event.data;if(message?.type!=='serendipity-world-command')return;if(message.command==='agent')interactions?.selectResident('aina');if(message.command==='overview')document.querySelector('#dock-overview')?.click();if(message.command==='pause')document.querySelector('#dock-motion')?.click();});setInterval(()=>{if(kyle&&kyle.tick.tick!==postedTick){postedTick=kyle.tick.tick;parent.postMessage({type:'serendipity-world-tick',tick:kyle.tick},location.origin);}},500);
`;
 }
 body=source;
 }
 return new Response(body,{headers:{'content-type':types[extension]||'application/octet-stream','cache-control':extension==='.glb'?'public,max-age=3600':'no-cache'}});
 }catch{return new Response('Not found',{status:404});}
}

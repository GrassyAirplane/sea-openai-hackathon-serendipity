import {readFile} from 'node:fs/promises';
import path from 'node:path';
const asset=path.resolve(process.cwd(),'../asset');
const types:Record<string,string>={'.html':'text/html','.mjs':'text/javascript','.js':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.png':'image/png','.jpg':'image/jpeg','.bin':'application/octet-stream'};
export async function GET(request:Request,{params}:{params:Promise<{path?:string[]}>}){
 const segments=(await params).path||[];
 const relative=segments.join('/')||'index.html';
 if(relative==='api/kyle/day')return new Response(await readFile(path.resolve(process.cwd(),'public/world-data/day-1.json')),{headers:{'content-type':'application/json','cache-control':'no-store'}});
 let root=path.join(asset,'mamak'), file=relative;
 if(['outdoor','people','venues','mrt'].includes(segments[0])){root=asset;}
 else if(segments[0]==='vendor'){root=path.resolve(process.cwd(),'node_modules/three');file=segments.slice(1).join('/');}
 const resolved=path.resolve(root,file);
 if(!resolved.startsWith(root+path.sep)||!['.html','.mjs','.js','.json','.glb','.png','.jpg','.jpeg','.bin'].includes(path.extname(resolved)))return new Response('Not found',{status:404});
 try{
 const bytes=await readFile(resolved);const extension=path.extname(resolved);let body:BodyInit=new Uint8Array(bytes);
 if(['.html','.mjs','.js','.json'].includes(extension)){
 let source=bytes.toString('utf8').replace(/(["'`])\/(outdoor|people|venues|mrt|vendor|api\/kyle)\//g,'$1/world-view/$2/');
 if(relative==='index.html'){
 source=source.replace('<head>','<head><base href="/world-view/">');
 if(new URL(request.url).searchParams.get('embedded')==='1')source=source.replace('</head>','<style>header,.panel,#map-dock,#resident-card{display:none!important}body{background:#eee6f0}canvas{width:100vw;height:100vh}</style></head>');
 }
 if(relative==='viewer.mjs'){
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

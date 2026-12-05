import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
const vendor=path.join(root,'node_modules/three');
const fallback=path.resolve(root,'../civilians/node_modules/three');
const three=existsSync(vendor)?vendor:fallback;
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.png':'image/png','.css':'text/css','.mp4':'video/mp4'};
const server=http.createServer(async(req,res)=>{
 try{
  const url=new URL(req.url,'http://localhost');
  const name=decodeURIComponent(url.pathname);
  const civilian=name.startsWith('/civilians/');
  const base=civilian?path.resolve(root,'../civilians'):name.startsWith('/vendor/')?three:name.startsWith('/mrt/')?path.resolve(root,'../mrt'):root;
  const rel=civilian?(name.slice(11)||'viewer.html'):name.startsWith('/vendor/')?name.slice(8):name.startsWith('/mrt/')?name.slice(5):name==='/'?'index.html':name.slice(1);
  const file=path.resolve(base,rel);
  if(!file.startsWith(base+path.sep)){res.writeHead(403).end();return;}
  const bytes=await readFile(file);
  res.writeHead(200,{'Content-Type':mime[path.extname(file)]||'application/octet-stream','Cache-Control':'no-cache'});res.end(bytes);
 }catch{res.writeHead(404).end('Not found');}
});
const port=Number(process.env.PORT)||4317;
server.listen(port,'127.0.0.1',()=>console.log('Mamak viewer: http://127.0.0.1:'+port));

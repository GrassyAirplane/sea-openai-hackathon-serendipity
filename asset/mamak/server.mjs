import http from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {kyleDay} from './kyle-service.mjs';

const root=path.dirname(fileURLToPath(import.meta.url));
const vendor=path.join(root,'node_modules/three');
const fallback=path.resolve(root,'../../output/worldbox/node_modules/three');
const three=existsSync(vendor)?vendor:fallback;
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.css':'text/css'};

const server=http.createServer(async(req,res)=>{
  try{
    const url=new URL(req.url,'http://localhost');
    if(url.pathname==='/api/kyle/day'){
      if(req.method!=='GET'){res.writeHead(405).end();return;}
      try{
        const data=await kyleDay(url);
        res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});
        res.end(JSON.stringify(data));
      }catch(error){res.writeHead(400,{'Content-Type':'application/json'});res.end(JSON.stringify({error:error.message}));}
      return;
    }
    const name=decodeURIComponent(url.pathname);
    const pack=['mrt','outdoor','people','venues'].find(p=>name.startsWith('/'+p+'/'));
    const base=pack?path.resolve(root,'../'+pack):name.startsWith('/vendor/')?three:root;
    const rel=pack?name.slice(pack.length+2):name.startsWith('/vendor/')?name.slice(8):name==='/'?'index.html':name.slice(1);
    const file=path.resolve(base,rel);
    if(!file.startsWith(base+path.sep)){res.writeHead(403).end();return;}
    const info=await stat(file);
    const etag='"'+info.size.toString(16)+'-'+Math.trunc(info.mtimeMs).toString(16)+'"';
    const headers={'Content-Type':mime[path.extname(file)]||'application/octet-stream','Cache-Control':url.searchParams.has('v')&&/\.(glb|png|jpg|webp)$/i.test(file)?'public, max-age=300':'public, max-age=0, must-revalidate','ETag':etag};
    if(req.headers['if-none-match']===etag){res.writeHead(304,headers).end();return;}
    const bytes=await readFile(file);res.writeHead(200,headers);res.end(bytes);
  }catch{res.writeHead(404).end('Not found');}
});
const port=Number(process.env.PORT)||4317;
server.listen(port,'127.0.0.1',()=>console.log('Mamak viewer: http://127.0.0.1:'+port));

// Local companion to Kyle's authenticated API. The interview pages live here;
// Zoe's recorder scripts and SIA assets are served from the team checkout.
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';

const local = new URL('./', import.meta.url);
const repo = new URL('../../../', local);
const port = Number(process.env.AVATAR_STUDIO_PORT || 8791);
const kyle = 'http://127.0.0.1:' + Number(process.env.KYLE_PORT || 8767);
const sia = 'http://127.0.0.1:' + Number(process.env.SIA_PORT || 8787);
const recorder = 'http://127.0.0.1:' + Number(process.env.RECORDER_PORT || 8000);
const tokenFile = process.env.KYLE_INTERVIEW_TOKEN_FILE || new URL('kyle/backend/data/private-intake/service-token', repo);
const files = new Map([
  ['/', [local, 'sia.html']], ['/recorder/', [local, 'recorder.html']],
  ['/avatar.js', [local, 'avatar.js']], ['/avatar.css', [local, 'avatar.css']],
  ['/recorder/interview.js', [repo, 'zoe/interview.js']], ['/recorder/questions.js', [repo, 'zoe/questions.js']],
  ['/recorder/styles.css', [repo, 'zoe/styles.css']], ['/app.js', [repo, 'zoe/agent/app.js']],
  ['/style.css', [repo, 'frontend/style.css']], ['/cupid-view.bundle.js', [repo, 'zoe/agent/cupid-view.bundle.js']],
  ['/cupid-preview.png', [repo, 'zoe/agent/cupid-preview.png']], ['/cupid.glb', [repo, 'zoe/agent/assets/cupid/cupid.glb']]
]);
const types = {html:'text/html', js:'text/javascript', css:'text/css', png:'image/png', glb:'model/gltf-binary'};
const json = (res, status, error) => {
  res.writeHead(status, {'content-type':'application/json', 'cache-control':'no-store'});
  res.end(JSON.stringify({error}));
};
const avatarRoute = /^\/v1\/avatars(?:\/[0-9a-f-]{36}(?:\/(?:preview\.png|reference\.png|avatar\.glb|avatar\.blend))?)?$/;
const server = http.createServer(async (req, res) => {
  try {
    const host = req.headers.host;
    if (![`localhost:${port}`,`127.0.0.1:${port}`].includes(host) ||
        (req.headers.origin && req.headers.origin !== 'http://'+host) || req.headers['sec-fetch-site']==='cross-site') {
      return json(res,403,'Open the local interview studio.');
    }
    const url=new URL(req.url,'http://'+host);
    const file=files.get(url.pathname);
    if (file && req.method==='GET') {
      const body=await readFile(new URL(file[1],file[0]));
      res.writeHead(200,{'content-type':types[file[1].split('.').pop()],'cache-control':'no-store'});
      return res.end(body);
    }
    let target, maxBytes=400000;
    const headers = {};
    if (avatarRoute.test(url.pathname) && ['POST','GET'].includes(req.method)) {
      target=new URL(url.pathname,kyle);
      if(req.method==='POST' && (url.pathname!=='/v1/avatars' || req.headers['x-avatar-consent']!=='openai-portrait')) {
        return json(res,400,'Choose Create avatar to share a portrait with OpenAI.');
      }
      headers.authorization='Bearer '+(await readFile(tokenFile,'utf8')).trim();
      maxBytes=64*1024*1024;
    } else if (/^\/api\/(guide|start|speech|turn|review|approve)$/.test(url.pathname)) {
      target=new URL(url.pathname,sia);
    } else if (/^\/recorder\/api\/(voice|speech)$/.test(url.pathname)) {
      target=new URL(url.pathname.slice('/recorder'.length)+url.search,recorder);
    } else { return json(res,404,'Unknown route.'); }
    if(!['POST','GET'].includes(req.method)) return json(res,405,'Unsupported method.');
    if(req.method==='POST') {
      const length=Number(req.headers['content-length']);
      if(!Number.isSafeInteger(length)||length<=0||length>maxBytes) return json(res,413,'Invalid upload length.');
      for(const name of ['content-length','content-type','idempotency-key','x-avatar-consent','x-fieldwork-voice']){
        if(req.headers[name]) headers[name]=req.headers[name];
      }
    }
    const upstream=await fetch(target,{method:req.method,headers,
      ...(req.method==='POST'?{body:req,duplex:'half'}:{}),signal:AbortSignal.timeout(120000)});
    res.writeHead(upstream.status,{'content-type':upstream.headers.get('content-type')||'application/octet-stream',
      'cache-control':'private, no-store','x-content-type-options':'nosniff'});
    if(upstream.body) await pipeline(Readable.fromWeb(upstream.body),res); else res.end();
  } catch {
    if(!res.headersSent) json(res,503,'The local service is unavailable. Check that the interview and Kyle API are running.');
    else res.destroy();
  }
});
server.listen(port,'127.0.0.1',()=>console.log(`Interview studio http://127.0.0.1:${port}/ · Video recorder /recorder/`));

import {lookup} from 'node:dns/promises';
import {request as httpRequest} from 'node:http';
import {request as httpsRequest} from 'node:https';
function publicAddress(ip:string){const n=ip.split('.').map(Number);if(n.length!==4||n.some(v=>!Number.isInteger(v)||v<0||v>255))return false;return !(n[0]===0||n[0]===10||n[0]===127||n[0]>=224||(n[0]===100&&n[1]>=64&&n[1]<=127)||(n[0]===169&&n[1]===254)||(n[0]===172&&n[1]>=16&&n[1]<=31)||(n[0]===192&&[0,168,88].includes(n[1]))||(n[0]===198&&[18,19,51].includes(n[1]))||(n[0]===203&&n[1]===0))}
async function readPage(url:URL,hops=0):Promise<{html:string;url:string}>{
 if(!['http:','https:'].includes(url.protocol)||url.username||url.password||url.port&&!['80','443'].includes(url.port)||hops>3)throw Error('Use a public HTTP or HTTPS page.');
 const addresses=await lookup(url.hostname,{all:true,family:4});if(!addresses.length||addresses.some(record=>!publicAddress(record.address)))throw Error('Use a public website, not a local or private address.');
 return new Promise((resolve,reject)=>{const transport=url.protocol==='https:'?httpsRequest:httpRequest;const request=transport(url,{family:4,signal:AbortSignal.timeout(12000),headers:{'User-Agent':'SerendipityPageReader/1.0','Accept':'text/html,text/plain'},lookup:(_hostname,_options,callback)=>callback(null,addresses[0].address,4)},response=>{
 if([301,302,303,307,308].includes(response.statusCode||0)&&response.headers.location){response.resume();readPage(new URL(response.headers.location,url),hops+1).then(resolve,reject);return}
 if(response.statusCode!==200){response.resume();reject(Error('This page could not be read. Try another public link.'));return}
 if(!['text/html','text/plain','application/rss+xml','application/xml','text/xml'].some(type=>(response.headers['content-type']||'').startsWith(type))){response.resume();reject(Error('Choose a webpage or plain-text page.'));return}
 let length=0;const chunks:Buffer[]=[];response.on('data',(chunk:Buffer)=>{length+=chunk.length;if(length>1000000){request.destroy(Error('This page is too large.'));return}chunks.push(chunk)});response.on('end',()=>resolve({html:Buffer.concat(chunks).toString('utf8'),url:url.href}));response.on('error',reject)
 });request.setTimeout(10000,()=>request.destroy(Error('The website took too long to respond.')));request.on('error',reject);request.end()})
}
function decode(text:string){return text.replace(/&nbsp;/g,' ').replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"').replace(/&#39;/g,"'")}
export async function POST(request:Request){
 if(request.headers.get('origin')!==new URL(request.url).origin)return Response.json({error:'Open this page from the app.'},{status:403});
 try{const body=await request.json();if(typeof body.query==='string'){
 const query:string=body.query.trim();if(!query||query.length>250)throw Error('Enter your name or a public profile.');
 const feed=await readPage(new URL('https://www.bing.com/search?format=rss&q='+encodeURIComponent(query)));
 let results=Array.from(feed.html.matchAll(/<item>([\s\S]*?)<\/item>/gi)).slice(0,20).map(match=>{const field=(name:string)=>decode(match[1].match(new RegExp('<'+name+'[^>]*>([\\s\\S]*?)</'+name+'>','i'))?.[1]||'').replace(/<!\[CDATA\[|\]\]>/g,'').replace(/<[^>]*>/g,'').trim();return {title:field('title').slice(0,200),url:field('link'),text:field('description').slice(0,650)}}).filter(result=>result.title&&/^https?:/.test(result.url));
 const words=query.toLowerCase().split(/[^a-z0-9]+/).filter(word=>word.length>2&&!['https','http','www','com','official','profile','singer','linkedin','about'].includes(word));const relevant=(item:{title:string;text:string;url:string})=>{const text=new Set((item.title+' '+item.text+' '+item.url).toLowerCase().split(/[^a-z0-9]+/));return words.slice(0,2).every(word=>text.has(word))};results=results.filter(relevant);
 if(!results.length){const page=await readPage(new URL('https://html.duckduckgo.com/html/?q='+encodeURIComponent(query)));results=Array.from(page.html.matchAll(/<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/gi)).map(match=>{let url=decode(match[1]);try{const link=new URL(url,'https://duckduckgo.com');url=link.searchParams.get('uddg')||link.href}catch{}return {title:decode(match[2].replace(/<[^>]*>/g,'')).trim(),url,text:''}}).filter(item=>/^https?:/.test(item.url)&&relevant(item)).slice(0,6)}
 if(!results.length)throw Error('No matching public pages found. Try your full name and city, or paste a specific public profile.');results=results.slice(0,6);return Response.json({query,results},{headers:{'cache-control':'no-store'}})
 }if(typeof body.url!=='string'||body.url.length>2000)throw Error('Paste a public webpage URL.');const page=await readPage(new URL(body.url));const title=decode(page.html.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1]||new URL(page.url).hostname).replace(/<[^>]*>/g,'').trim();const text=decode(page.html.replace(/<(script|style|noscript|svg)\b[^>]*>[\s\S]*?<\/\1>/gi,' ').replace(/<[^>]*>/g,' ')).replace(/\s+/g,' ').trim().slice(0,8000);if(!text)throw Error('No readable text found. Try a public article or about page.');return Response.json({title:title.slice(0,200),text,url:page.url},{headers:{'cache-control':'no-store'}})}catch(e){return Response.json({error:e instanceof Error?e.message:'Couldn’t read this page.'},{status:400})}
}


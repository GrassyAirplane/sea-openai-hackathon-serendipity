/** Warm HTTP caches without parsing models or allocating GPU resources. */
export function assetURL(value, revision, base = location.href) {
 const url = new URL(value, base);
 if (url.origin === new URL(base).origin && /\.(glb|png|jpg|webp)$/i.test(url.pathname)) url.searchParams.set('v', revision);
 return url.href;
}

export function preloadScenes({urls, revision, current, onProgress=()=>{}, fetcher=fetch, idle=callback=>setTimeout(callback,150)}) {
 const queue=[...new Set(urls.map(url=>assetURL(url,revision)))].filter(url=>url!==assetURL(current,revision));
 const pending=new Set(queue), completed=new Set();
 const connection=globalThis.navigator?.connection;
 let active=0, stopped=false;
 // Respect reduced-data connections; hovering still warms the intended scene.
 const automatic=!connection?.saveData&&!['slow-2g','2g'].includes(connection?.effectiveType);
 function pump(){
  if(stopped||globalThis.document?.hidden)return;
  while(active<2&&queue.length){
   const url=queue.shift();if(!pending.has(url))continue;pending.delete(url);active++;
   fetcher(url,{cache:'force-cache',priority:'low'}).then(response=>{
    if(!response.ok)throw Error('Preload HTTP '+response.status);
    return response.arrayBuffer();
   }).then(()=>completed.add(url)).catch(()=>{}).finally(()=>{active--;onProgress({ready:completed.size,total:urls.length});idle(pump);});
  }
 }
 function prioritize(url){url=assetURL(url,revision);if(completed.has(url))return;if(pending.has(url))queue.splice(queue.indexOf(url),1);else pending.add(url);queue.unshift(url);pump();}
 if(automatic)idle(pump);else{queue.length=0;pending.clear();}
 const resume=()=>{if(automatic)pump();};globalThis.document?.addEventListener('visibilitychange',resume);
 return {prioritize,stop(){stopped=true;globalThis.document?.removeEventListener('visibilitychange',resume);}};
}

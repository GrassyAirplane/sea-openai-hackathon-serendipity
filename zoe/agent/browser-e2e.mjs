import {spawn} from 'node:child_process';
import {mkdtemp,rm,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
const temp=await mkdtemp(join(tmpdir(),'interview-browser-'));
const app=spawn(process.execPath,['server.mjs'],{cwd:fileURLToPath(new URL('.', import.meta.url)),env:{...process.env,OPENAI_API_KEY:'',PORT:'0',INTERVIEW_DATA:join(temp,'data')}});
let chrome;
let socket;
try {
 const [start]=await once(app.stdout,'data');
 const url=String(start).trim().split('app: ')[1];
 chrome=spawn(process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-first-run','--remote-debugging-port=0','--user-data-dir='+join(temp,'chrome'),'about:blank']);
 let debuggerUrl;
 for await(const chunk of chrome.stderr){
   const found=String(chunk).match(/DevTools listening on (ws:\/\/[^\s]+)/);
   if(found){debuggerUrl=new URL(found[1]);break}
 }
 const [page]=await (await fetch('http://'+debuggerUrl.host+'/json/list')).json();
 socket=new WebSocket(page.webSocketDebuggerUrl);
 await once(socket,'open');
 let id=0;
 const pending=new Map();
 socket.onmessage=event=>{const msg=JSON.parse(event.data);pending.get(msg.id)?.(msg);pending.delete(msg.id)};
 const call=(method,params)=>new Promise(resolve=>{pending.set(++id,resolve);socket.send(JSON.stringify({id,method,params}))});
 const evalJs=async expression=>{
   const {result}=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
   assert.ok(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));
   return result.result.value;
 };
 await call('Page.enable',{});
 await call('Page.addScriptToEvaluateOnNewDocument',{source:`
   window.testSpeech = [];
   speechSynthesis.speak = item => { testSpeech.push(item.text); window.testUtterance = item; item.onstart?.(); };
   window.SpeechRecognition = class {
     start() { window.testRecognition = this; this.onstart?.(); }
     stop() {
       if (this.pendingText) {
         window.testEndpointDelay = performance.now() - window.testEndpointStart;
         this.onresult?.({resultIndex:0,results:[[{transcript:this.pendingText}]]});
       }
       this.onend?.();
     }
     abort() {}
   };
 `});
 await call('Page.navigate',{url});
 await new Promise(r=>setTimeout(r,500));
 const wait=expression=>evalJs(`(async()=>{for(let i=0;i<750;i++){if(${expression})return true;await new Promise(r=>setTimeout(r,50))}return false})()`);
 const click=id=>evalJs(`document.getElementById(${JSON.stringify(id)}).click()`);
 const kyle = Boolean(process.env.KYLE_INTERVIEW_URL);
 const live = kyle && process.env.KYLE_LIVE_TEST === '1';
 assert.equal(await wait(kyle ? "document.querySelector('#status')?.textContent.includes('Kyle API')" : "document.querySelector('#status')?.textContent.includes('Local demo')"),true);
 await click('guide-tab');
 await evalJs("document.querySelector('#guide').value='What do you want in a partner?';");
 await click('save-guide');
 assert.equal(await wait("document.querySelector('#status').textContent.includes('saved')"),true);
 await click('interview-tab');
 await click('consent');
 await click('start');
 assert.equal(await wait(live ? 'testSpeech.length >= 1' : kyle ? "testSpeech.includes('Kyle fixture: what do you want in a partner?')" : "testSpeech.includes('What do you want in a partner?')"),true);
 assert.equal(await wait("document.querySelector('#cupid-stage').dataset.ready === 'true'"),true);
 assert.equal(await evalJs("document.querySelector('#cupid-stage').dataset.state"),'speaking');
 if (process.env.CUPID_PREVIEW_OUTPUT) {
   await evalJs("document.querySelector('#cupid-avatar').scrollIntoView({block:'center'}); new Promise(r=>setTimeout(r,600))");
   const full = await call('Page.captureScreenshot',{format:'png'});
   await writeFile(process.env.CUPID_PREVIEW_OUTPUT.replace(/\.png$/, '-screen.png'), Buffer.from(full.result.data,'base64'));
   await call('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
   await evalJs("document.head.insertAdjacentHTML('beforeend','<style>body{background:transparent}body::before,body::after{display:none}</style>')");
   const clip = await evalJs("(()=>{const r=document.querySelector('#cupid-avatar').getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height}})()");
   const shot = await call('Page.captureScreenshot',{format:'png',clip:{x:clip.x,y:clip.y,width:clip.width,height:clip.height,scale:1}});
   await writeFile(process.env.CUPID_PREVIEW_OUTPUT,Buffer.from(shot.result.data,'base64'));
 }
 assert.equal(await evalJs("document.querySelector('#composer').hidden"),true);
 await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
 assert.equal(await wait('window.innerWidth === 390 && document.documentElement.scrollWidth <= 390'),true);
 await evalJs("window.testUtterance.onend()");
 assert.equal(await wait("document.querySelector('#cupid-stage').dataset.state === 'listening'"),true);
 await evalJs("window.firstRecognition = window.testRecognition; window.testRecognition.onresult({resultIndex:0,results:[[{transcript:'I must stay close'}]]}); window.testRecognition.onend()");
 assert.equal(await wait('window.testRecognition !== window.firstRecognition'),true);
 assert.equal(await evalJs('testSpeech.length'),1);
 await evalJs("window.testRecognition.pendingText = 'to family'; window.testRecognition.onspeechstart()");
 await new Promise(resolve => setTimeout(resolve, 600));
 assert.equal(await evalJs('testSpeech.length'),1);
 await evalJs("window.testEndpointStart = performance.now(); window.testRecognition.onspeechend()");
 assert.equal(await wait('window.testEndpointDelay !== undefined'),true);
 const endpointDelay = await evalJs('window.testEndpointDelay');
 assert.ok(endpointDelay >= 350 && endpointDelay < 1500, `Unexpected endpoint delay: ${endpointDelay} ms`);

 assert.equal(await wait(live ? 'testSpeech.length >= 2 && testSpeech[1] !== testSpeech[0]' : "document.querySelector('#question').textContent.includes('rule out')"),true);
 await evalJs("window.testUtterance.onend()");
 assert.equal(await wait("document.querySelector('#cupid-stage').dataset.state === 'listening'"),true);
 await click('mic');
 assert.equal(await evalJs("document.querySelector('#cupid-stage').dataset.state"),'idle');
 await click('finish');
 assert.equal(await wait("!document.querySelector('#review').hidden"),true);
 assert.match(await evalJs("document.querySelector('#transcript').textContent"),/close to family/);
 assert.equal(await evalJs("document.querySelector('#approve').hidden"),true);
 assert.equal(await wait("document.querySelector('#camera-preview').videoWidth > 0"),true);
 assert.equal(await evalJs("document.querySelector('#camera-preview').srcObject.getAudioTracks().length"),0);
 await click('capture-photo');
 assert.equal(await wait("document.querySelector('#selfie-preview').src.startsWith('data:image/jpeg') && document.querySelector('#camera-preview').srcObject === null"),true);
 await click('approve');
 assert.equal(await wait("!document.querySelector('#saved').hidden && document.querySelector('#download').href.startsWith('blob:')"),true);
 const record = await evalJs("fetch(document.querySelector('#download').href).then(response=>response.json())");
 assert.match(record.selfie,/^data:image\/jpeg;base64,/);
 if (live) assert.ok(record.summary.trim());
 else if (kyle) assert.equal(record.summary, "Kyle fixture summary: wants to stay close to family.");
 assert.equal(record.transcript[0].answer,'I must stay close to family');
 console.log('Browser E2E passed: guide, interview, automatic listening and submission, microphone pause, simulated read-aloud, follow-up, approval, and download link.');
}finally{
 socket?.close();
 chrome?.kill();
 app.kill();
 await new Promise(r=>setTimeout(r,500));
 await rm(temp,{recursive:true,force:true}).catch(()=>{});
}

import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import net from 'node:net';
const root=fileURLToPath(new URL('../',import.meta.url));
const python=process.env.SERENDIPITY_PYTHON||path.join(root,'backend/.venv',process.platform==='win32'?'Scripts/python.exe':'bin/python');
const full=process.argv.includes('--full')||process.argv.includes('--backend-only');
if(full&&!existsSync(python)){console.error('Run npm run setup first, or set SERENDIPITY_PYTHON.');process.exit(1)}
// Use the next free port when another project already holds the usual one.
const listening=(port,host)=>new Promise(resolve=>{const socket=net.connect({port,host});socket.once('connect',()=>{socket.destroy();resolve(true)});socket.once('error',()=>resolve(false))});
async function freePort(wanted){for(let port=wanted;;port++)if(!(await listening(port,'127.0.0.1'))&&!(await listening(port,'::1')))return port}
const backendPort=await freePort(Number(process.env.BACKEND_PORT||8000)),frontendPort=await freePort(Number(process.env.FRONTEND_PORT||3000));
const origin=`http://localhost:${frontendPort}`;
const wiring=full&&!process.argv.includes('--backend-only')?{BACKEND_URL:`http://127.0.0.1:${backendPort}`,FRONTEND_ORIGIN:origin}:{};
const children=[];let closing=false;
function launch(command,args,cwd){const child=spawn(command,args,{cwd,stdio:'inherit',windowsHide:true,env:{...process.env,...wiring,DEMO_MODE:full?'false':'true'}});children.push(child);child.on('error',error=>{console.error(error.message);stop(1)});child.on('exit',code=>{if(!closing)stop(code||0)});return child}
function stop(code=0){if(closing)return;closing=true;for(const child of children)child.kill();process.exitCode=code}
process.on('SIGINT',()=>stop());process.on('SIGTERM',()=>stop());
if(!process.argv.includes('--backend-only'))console.log(`\n  Serendipity: ${origin}\n`);
if(full)launch(python,['-m','uvicorn','app.main:app','--host','127.0.0.1','--port',String(backendPort)],path.join(root,'backend'));
if(!process.argv.includes('--backend-only'))launch(process.execPath,[path.join(root,'frontend/node_modules/next/dist/bin/next'),'dev','--port',String(frontendPort)],path.join(root,'frontend'));

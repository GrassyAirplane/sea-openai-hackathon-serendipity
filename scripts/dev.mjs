import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=fileURLToPath(new URL('../',import.meta.url));
const python=process.env.SERENDIPITY_PYTHON||path.join(root,'backend/.venv',process.platform==='win32'?'Scripts/python.exe':'bin/python');
const full=process.argv.includes('--full')||process.argv.includes('--backend-only');
if(full&&!existsSync(python)){console.error('Run npm run setup first, or set SERENDIPITY_PYTHON.');process.exit(1)}
const children=[];let closing=false;
function launch(command,args,cwd){const child=spawn(command,args,{cwd,stdio:'inherit',windowsHide:true,env:{...process.env,DEMO_MODE:full?'false':'true'}});children.push(child);child.on('error',error=>{console.error(error.message);stop(1)});child.on('exit',code=>{if(!closing)stop(code||0)});return child}
function stop(code=0){if(closing)return;closing=true;for(const child of children)child.kill();process.exitCode=code}
process.on('SIGINT',()=>stop());process.on('SIGTERM',()=>stop());
if(full)launch(python,['-m','uvicorn','app.main:app','--host','127.0.0.1','--port',process.env.BACKEND_PORT||'8000'],path.join(root,'backend'));
if(!process.argv.includes('--backend-only'))launch(process.execPath,[path.join(root,'frontend/node_modules/next/dist/bin/next'),'dev','--port',process.env.FRONTEND_PORT||'3000'],path.join(root,'frontend'));

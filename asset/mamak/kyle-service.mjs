import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import path from 'node:path';
import {existsSync} from 'node:fs';
const execute=promisify(execFile);
const repo=process.env.CITY_REPO||path.resolve(import.meta.dirname,'../..');
const venv=path.join(repo,'kyle/backend/.venv',process.platform==='win32'?'Scripts/python.exe':'bin/python');
const python=process.env.CITY_PYTHON||(existsSync(venv)?venv:'python');
const pending=new Map();
export async function kyleDay(url){
  const day=Number(url.searchParams.get('day')||1),seed=Number(url.searchParams.get('seed')||42);
  const run=url.searchParams.get('run')||process.env.KYLE_RUN_ID||'';
  const runType=url.searchParams.get('run_type')||'test';
  const people=Number(url.searchParams.get('people')||100);
  if(!Number.isInteger(people)||people<10||people>150)throw Error('Invalid resident count');
  if(!Number.isInteger(day)||day<1||day>(run?365:7)||!Number.isInteger(seed)||seed<0||seed>2147483647)throw Error('Invalid simulation day or seed');
  if(run&&!/^[A-Za-z0-9_-]{1,100}$/.test(run))throw Error('Invalid saved run ID');
  if(!['test','actual'].includes(runType))throw Error('Invalid run type');
  const key=JSON.stringify([day,seed,run,runType,people]);
  if(!pending.has(key)){
    const args=[path.join(repo,'asset/builders/kyle_asset_bridge.py'),'--day',String(day),'--seed',String(seed),'--people',String(people)];
    if(run)args.push('--run-id',run,'--run-type',runType);
    pending.set(key,execute(python,args,{cwd:repo,windowsHide:true,timeout:30000,maxBuffer:8*1024*1024})
      .then(({stdout})=>JSON.parse(stdout)).catch(error=>{pending.delete(key);throw Error(error.stderr?.trim()||'Could not run Kyle simulation. Set CITY_PYTHON to your Python executable.');}));
    if(pending.size>16)pending.delete(pending.keys().next().value);
  }
  return pending.get(key);
}

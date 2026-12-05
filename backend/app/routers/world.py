import json,os,re
from functools import lru_cache
from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import FileResponse,JSONResponse
from ..config import ROOT
router=APIRouter()
@lru_cache(maxsize=16)
def simulate_day(day,seed,run,run_type):
    if run:
        from ..engine.viewer import view_data
        return dict(view_data(run,day,run_type=run_type),source='Saved synthetic replay',engine='saved')
    from ..engine.kl_city import KLCity
    from ..engine.season import SCHEDULE
    from ..services.population import expand_population
    world=KLCity(seed);plan=json.loads((ROOT/'asset/outdoor/city-plan-built.json').read_text(encoding='utf-8'));profiles=expand_population(world,100,plan);ticks=[]
    for current_day in range(1,day+1):
        for index,hour in enumerate(SCHEDULE):
            tick=world.advance((current_day-1)*len(SCHEDULE)+index+1,hour,compact=True,day=current_day)
            if current_day==day:ticks.append({key:tick[key] for key in ('tick','time','agents','encounters','day') if key in tick})
    return dict(source='KLCity · fresh offline simulation',engine='kl_offline',seed=seed,day=day,population=len(world.people),profiles=profiles,ticks=ticks,introductions=world.fake_agent_introductions)
@router.get('/world/api/kyle/day')
def day(day:int=1,seed:int=42,run:str='',run_type:str='test'):
    if not 1<=day<=(365 if run else 7) or not 0<=seed<=2147483647 or run_type not in ('test','actual') or (run and not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',run)):return JSONResponse({'error':'Invalid simulation day or seed.'},status_code=400)
    try:return simulate_day(day,seed,run,run_type)
    except (ValueError,OSError,LookupError) as error:return JSONResponse({'error':str(error)},status_code=400)
@router.get('/world')
@router.get('/world/')
@router.get('/world/{path:path}')
def asset(path:str='',v:str=''):
    pieces=path.split('/')
    if '..' in pieces or any(part.startswith('.') for part in pieces):return JSONResponse({'error':'Not found'},status_code=404)
    if pieces[0] in ('outdoor','people','venues','mrt'):base=ROOT/'asset'/pieces[0];relative='/'.join(pieces[1:])
    elif pieces[0]=='vendor':base=ROOT/'frontend/node_modules/three';relative='/'.join(pieces[1:])
    else:base=ROOT/'asset/mamak';relative=path or 'index.html'
    file=(base/relative).resolve()
    if not file.is_relative_to(base.resolve()) or not file.is_file() or file.suffix.lower() not in {'.html','.mjs','.js','.css','.json','.glb','.png','.jpg','.jpeg','.webp'}:return JSONResponse({'error':'Asset not found'},status_code=404)
    cache='public, max-age=300' if v and file.suffix.lower() in {'.glb','.png','.jpg','.jpeg','.webp'} else 'public, max-age=0, must-revalidate'
    return FileResponse(file,headers={'Cache-Control':cache})

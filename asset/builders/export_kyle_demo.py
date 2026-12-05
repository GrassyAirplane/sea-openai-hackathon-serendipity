import json,sys
from pathlib import Path
repo=Path(__file__).resolve().parents[2];sys.path.insert(0,str(repo/'kyle/backend'))
from app.kl_city import KLCity
world=KLCity(42);ticks=[]
for tick,hour in enumerate(['09:00','11:00','13:00','18:00','21:00'],1):
 result=world.advance(tick,hour,compact=True);ticks.append({k:result[k] for k in ['tick','time','agents','encounters']})
out=Path(__file__).resolve().parent.parent/'mamak/kyle-demo-ticks.json';out.write_text(json.dumps({'source':'Kyle KLCity offline fixture decisions, seed 42; no GPT calls','ticks':ticks},indent=2),encoding='utf-8');print('KYLE_REPLAY',len(ticks),'ticks')

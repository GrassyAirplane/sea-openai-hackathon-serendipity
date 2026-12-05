"""JSON handoff from Kyle's real engine or completed synthetic replay to the 3D assets.

No model calls or private intake data are used by the default offline path.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'kyle'/'backend'))

def build(day=1,seed=42,run_id=None,run_type='test',people=100):
    if run_id:
        from app.viewer import view_data
        data=view_data(run_id,day,run_type=run_type)
        return dict(data,source='Kyle saved synthetic replay',engine='saved')
    if not 1<=day<=7:raise ValueError('Fresh offline simulation supports days 1–7')
    from app.kl_city import KLCity
    from app.season import SCHEDULE
    world=KLCity(seed);ticks=[]
    from kyle_population import expand_population
    plan=json.loads((ROOT/'asset/outdoor/city-plan-built.json').read_text(encoding='utf-8'))
    profiles=expand_population(world,people,plan)
    for current_day in range(1,day+1):
        for i,hour in enumerate(SCHEDULE):
            tick=world.advance((current_day-1)*len(SCHEDULE)+i+1,hour,compact=True,day=current_day)
            if current_day==day:
                ticks.append({key:tick[key] for key in ('tick','time','agents','encounters','day') if key in tick})
    return dict(source='Kyle KLCity · fresh offline simulation',engine='kl_offline',seed=seed,day=day,population=len(world.people),profiles=profiles,ticks=ticks,introductions=world.fake_agent_introductions)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--day',type=int,default=1);parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--run-id');parser.add_argument('--run-type',choices=['test','actual'],default='test')
    parser.add_argument('--people',type=int,default=100,choices=range(10,151))
    args=parser.parse_args()
    try:print(json.dumps(build(args.day,args.seed,args.run_id,args.run_type,args.people),ensure_ascii=True))
    except (ValueError,OSError,LookupError,StopIteration) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)

"""The planned day drives the diary, the city engine and the introductions together."""
import asyncio,json
import httpx
from app.services import activity,matches,model

def plan_reply(shape):
    """Fill the requested schema, always picking the last allowed choice."""
    return {slot:{'venue':s['properties']['venue']['enum'][-1],'companion':s['properties']['companion']['enum'][-1],'activity':'Sketching signs','title':'A possibility','body':'Imagined.\n\nEvent.','dialogue':[{'speaker':'user','text':f'Hello from {slot}'},{'speaker':'companion','text':'Hello back'}]} for slot,s in shape['properties'].items()}

def fake_openai(monkeypatch,status,body,seen=None):
    class Client:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def post(self,url,**kwargs):
            if seen is not None:seen.append(kwargs['json'])
            return httpx.Response(status,json=body(kwargs['json']))
    monkeypatch.setenv('OPENAI_API_KEY','test-no-network')
    monkeypatch.setattr(model.httpx,'AsyncClient',Client)

def check_simulation(day):
    plan={v['id']:v['kyleId'] for v in activity.city_plan()['venues'] if v.get('kyleId')}
    assert [e['time'] for e in day['entries']]==[t['time'] for t in day['ticks']]
    for entry,tick in zip(day['entries'],day['ticks']):
        mine=[e for e in tick['encounters'] if 'aina' in e['participants']]
        assert len(mine)==1 and mine[0]['venue_id']==plan[entry['venueId']]
        places={a['persona_id']:a['location'] for a in tick['agents']}
        assert all(places[i]==mine[0]['venue_id'] for i in mine[0]['participants'])

def test_local_plan_runs_through_the_engine_with_explicit_context(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    day=asyncio.run(activity.generate({'name':'Mira','gender':'woman','memories':[{'label':'Enjoys sketching in quiet places'}]}))
    assert day['story']=='demo' and day['protagonist']['name']=='Mira'
    assert 'Enjoys sketching in quiet places' in day['entries'][0]['body']
    check_simulation(day)

def test_ai_plan_is_what_the_simulation_executes(monkeypatch):
    seen=[]
    fake_openai(monkeypatch,200,lambda body:{'output':[{'content':[{'type':'output_text','text':json.dumps(plan_reply(body['text']['format']['schema']))}]}]},seen)
    day=asyncio.run(activity.generate({'name':'Mira','gender':'woman'}))
    assert day['story']=='ai'
    assert seen[0]['store'] is False and seen[0]['text']['format']['strict'] is True
    assert 'fictional' in seen[0]['instructions'] and 'sensitive traits' in seen[0]['instructions']
    check_simulation(day)
    spoken=[t['text'] for tick in day['ticks'] for e in tick['encounters'] if 'aina' in e['participants'] for t in e['turns']]
    assert 'Hello from morning' in spoken and 'Hello from night' in spoken

def test_introductions_are_distinct_and_become_the_match(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    day=asyncio.run(activity.generate({'name':'Sam','gender':'man'}))
    met=[o['participants'][1] for o in day['openings']]
    assert len(set(met))==2
    for opening,person in zip(day['openings'],met):
        profile=matches.choose({'gender':'man','opening':opening})
        assert profile['id']==person and profile['gender']=='woman'

def test_rejected_key_still_simulates_and_is_logged(monkeypatch,caplog):
    fake_openai(monkeypatch,401,lambda body:{'error':{'code':'expired_secret_key','message':'secret detail'}})
    with caplog.at_level('ERROR',logger='uvicorn.error'):day=asyncio.run(activity.generate({'name':'Mira'}))
    assert day['story']=='demo';check_simulation(day)
    assert '401 expired_secret_key' in caplog.text and 'secret detail' not in caplog.text

def test_rejected_key_does_not_block_interview_or_plans(monkeypatch,tmp_path):
    from app.services.interview import Interview
    from app.services.plans import create_plan,create_question
    fake_openai(monkeypatch,401,lambda body:{'error':{'code':'expired_secret_key'}})
    interview=Interview(tmp_path)
    async def run():
        session=await interview.dispatch('start',{'consent':True,'name':'Mira'})
        assert session['question']
        await interview.dispatch('turn',{'id':session['id'],'answer':'Kindness'})
        assert (await interview.dispatch('review',{'id':session['id']}))['transcript'][0]['answer']=='Kindness'
        assert (await create_plan({}))['mode']=='local'
        assert (await create_question({}))['mode']=='local'
    asyncio.run(run())

def test_activity_api_validates_context_and_size(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    with TestClient(app) as client:
        response=client.post('/api/activity',json={'context':{'name':'Mira'}})
        assert response.status_code==200 and len(response.json()['entries'])==5
        assert client.post('/api/activity',json={'context':'not-an-object'}).status_code==400
        assert client.post('/api/activity',json={'context':{'note':'x'*81000}}).status_code==413
        assert client.get('/health/ai').json()['code']=='missing_key'

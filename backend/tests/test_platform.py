"""Root API contracts without real accounts, speech providers or model calls."""
import socket
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.routers import interview as interview_routes, connections, world
from app.services.interview import Interview

@pytest.fixture
def client(monkeypatch,tmp_path):
    for key in ('OPENAI_API_KEY','KYLE_INTERVIEW_URL','ELEVENLABS_API_KEY'):
        monkeypatch.delenv(key,raising=False)
    monkeypatch.setattr(interview_routes,'interview',Interview(tmp_path/'interviews'))
    with TestClient(app) as client:
        yield client

def post(client,action,**payload):
    response=client.post('/api/sia/'+action,json=payload)
    assert response.status_code==200,response.text
    return response.json()

def test_native_interview_keeps_literal_answers_and_approves(client,monkeypatch):
    monkeypatch.setattr(interview_routes.interview,'guide',lambda:'One?\nTwo?\nThree?')
    session=post(client,'start',consent=True,name='Aisha',gender='woman')
    assert session['name']=='Aisha'
    assert session['gender']=='woman'
    for index in range(3):
        result=post(client,'turn',id=session['id'],answer='My exact answer '+str(index))
        assert bool(result['question'])==(index<2)
    review=post(client,'review',id=session['id'])
    assert [turn['answer'] for turn in review['transcript']]==['My exact answer '+str(i) for i in range(3)]
    import json
    approved=post(client,'approve',id=session['id'],brief=json.dumps(review['draft']))['record']
    assert approved['transcript']==review['transcript']
    assert approved['name']=='Aisha'
    assert approved['gender']=='woman'
    assert 'selfie' not in approved
    assert 'photo' not in approved
    assert client.post('/api/sia/review',json={'id':session['id']}).status_code==404

def test_reflection_is_capped_at_three_even_if_model_wants_more(client,monkeypatch):
    calls=[]
    async def model(instructions,payload,shape):
        calls.append((instructions,payload))
        return {'question':'What would you like to share next?','done':False}
    monkeypatch.setenv('OPENAI_API_KEY','test-only-no-network')
    monkeypatch.setattr(interview_routes.interview,'model',model)
    session=post(client,'start',consent=True,purpose='reflection',context='A proposed coffee meeting; attendance unknown.')
    for index in range(3):
        result=post(client,'turn',id=session['id'],answer='I did not meet yet.' if index==0 else 'Skip for now.')
        assert bool(result['question'])==(index<2)
    assert len(calls)==3
    assert 'never assume attendance' in calls[0][0]
    assert calls[0][1]['context']=='A proposed coffee meeting; attendance unknown.'
    review=post(client,'review',id=session['id'])
    assert review['draft']['purpose']=='reflection'
    assert len(review['transcript'])==3
    assert review['draft']['evidence'][0]['excerpt']=='I did not meet yet.'

def test_connections_session_and_all_provider_options(client,monkeypatch):
    for provider in connections.PROVIDERS:
        upper=provider.upper()
        monkeypatch.delenv(upper+'_CLIENT_ID',raising=False)
        monkeypatch.delenv(upper+'_CLIENT_SECRET',raising=False)
    response=client.get('/connections/status')
    assert response.status_code==200
    assert {p['id'] for p in response.json()['providers']}==set(connections.PROVIDERS)
    session=client.post('/connections/session',json={},headers={'Origin':connections.links.origin})
    assert session.status_code==200
    assert 'httponly' in session.headers['set-cookie'].lower()
    assert client.get('/connections/status').json()['temporary'] is True
    assert client.post('/connections/session',json={},headers={'Origin':'https://other.example'}).status_code==403

@pytest.mark.parametrize('url,address',[('http://localhost/','127.0.0.1'),('http://internal.example/','10.0.0.1'),('http://metadata.example/','169.254.169.254')])
def test_web_reader_rejects_private_addresses_before_connection(client,monkeypatch,url,address):
    monkeypatch.setattr(socket,'getaddrinfo',lambda *args,**kwargs:[(socket.AF_INET,socket.SOCK_STREAM,6,'',(address,80))])
    def no_network(*args,**kwargs):
        pytest.fail('Private-address request attempted a network connection')
    monkeypatch.setattr(socket,'create_connection',no_network)
    response=client.post('/api/context/web',json={'url':url})
    assert response.status_code==400
    assert 'private address' in response.json()['error']

def test_kyle_day_has_real_engine_ticks_and_same_alias(client):
    world.simulate_day.cache_clear()
    response=client.get('/world/api/kyle/day?day=1&seed=42')
    assert response.status_code==200,response.text
    data=response.json()
    assert data['engine']=='kl_offline'
    assert data['population']==100
    assert data['ticks'] and data['profiles']
    assert all('agents' in tick and 'encounters' in tick for tick in data['ticks'])
    assert client.get('/api/simulation/day?day=1&seed=42').json()==data
    assert client.get('/world/api/kyle/day?day=0').status_code==400

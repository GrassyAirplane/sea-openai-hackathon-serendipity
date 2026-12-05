"""Matching uses fictional profiles and explicit inputs, never photo-inferred gender."""
import asyncio
import pytest
from app.services import matches

def test_authoritative_ten_fake_profiles_and_safe_portraits():
    rows=matches.profiles()
    assert len(rows)==10
    assert len({r['id'] for r in rows})==10
    assert {r['id'] for r in rows}=={f'neighbour-{i}' for i in range(10,20)}
    assert all(r['portrait']['url']=='/world-view/portraits/fake-agents-atlas-v1.png' for r in rows)
    assert {r['portrait']['index'] for r in rows}==set(range(10))
    assert sum(r['gender']=='man' for r in rows)==5
    assert sum(r['gender']=='woman' for r in rows)==5

@pytest.mark.parametrize('gender,target',[('man','woman'),('woman','man'),('male','woman'),('female','man')])
def test_selects_exactly_one_opposite_stated_gender(monkeypatch,gender,target):
    seen=[]
    def choose(rows):
        seen.extend(rows)
        return rows[0]
    monkeypatch.setattr(matches.secrets,'choice',choose)
    profile=matches.choose({'gender':gender})
    assert profile['gender']==target
    assert len(seen)==5 and all(p['gender']==target for p in seen)

def test_no_shared_interests_are_invented_in_demo(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    profile=matches.profiles()[0]
    result=asyncio.run(matches.explain({'name':'Mira','memories':[{'label':'Enjoys cycling'}]},profile))
    assert result['sharedInterests']==[]
    assert 'not enough explicit overlap' in result['summary']
    assert result['source']=='demo'

def test_api_validates_gender_and_returns_one_private_introduction(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    with TestClient(app) as client:
        response=client.post('/api/matches',json={'userContext':{'name':'Mira','gender':'woman'}})
        assert response.status_code==200,response.text
        assert response.json()['profile']['gender']=='man'
        assert 'profiles' not in response.json()
        assert client.post('/api/matches',json={'userContext':{'gender':'unknown'}}).status_code==400


def test_gpt_uses_private_structured_explicit_context_and_cannot_replace_profile(monkeypatch):
    import json
    monkeypatch.setenv('OPENAI_API_KEY','test-no-network')
    class Reply:
        def raise_for_status(self):pass
        def json(self):return {'output':[{'content':[{'type':'output_text','text':json.dumps({'summary':'A possible conversation about books.','sharedInterests':['books'],'conversationStarter':'What are you reading?','profile':{'gender':'woman','id':'untrusted'}})}]}]}
    class Client:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def post(self,url,**kwargs):
            body=kwargs['json']
            assert body['store'] is False
            assert body['text']['format']['strict'] is True
            payload=json.loads(body['input'])
            assert payload['userContext']['memories']==['I enjoy books']
            assert payload['fictionalProfile']['gender']=='man'
            assert 'Never invent shared interests' in body['instructions']
            return Reply()
    monkeypatch.setattr(matches.httpx,'AsyncClient',Client)
    result=asyncio.run(matches.match({'gender':'woman','memories':['I enjoy books']}))
    assert result['source']=='ai'
    assert result['profile']['gender']=='man'
    assert result['profile']['id']!='untrusted'

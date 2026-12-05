"""Fictional activity stories use local fixtures or an injected model transport."""
import asyncio
from app.services import activity

def test_demo_story_is_chronological_and_uses_only_explicit_context(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    result=asyncio.run(activity.generate({'name':'Mira','memories':[{'label':'Enjoys sketching in quiet places'}]},[{'participants':['aina','dev']}]))
    assert result['source']=='demo'
    assert len(result['entries'])==6
    assert [e['time'] for e in result['entries']]==sorted(e['time'] for e in result['entries'])
    assert 'Mira' in result['entries'][0]['body']
    assert 'Enjoys sketching in quiet places' in result['entries'][0]['body']
    assert all(len(e['body'])>200 for e in result['entries'])
    assert 'fictional' in ' '.join(e['body'] for e in result['entries'])

def test_ai_generation_requests_private_structured_fiction(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','test-no-network')
    class Reply:
        def raise_for_status(self):pass
        def json(self):
            import json
            return {'output':[{'content':[{'type':'output_text','text':json.dumps({'entries':[{'time':f'{9+i:02}:00','title':'A possibility','body':'Imagined event'} for i in range(6)]})}]}]}
    class Client:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def post(self,url,**kwargs):
            body=kwargs['json']
            assert body['store'] is False
            assert 'fictional' in body['instructions']
            assert 'sensitive traits' in body['instructions']
            assert body['text']['format']['strict'] is True
            return Reply()
    monkeypatch.setattr(activity.httpx,'AsyncClient',Client)
    assert asyncio.run(activity.generate({},[]))['source']=='ai'

import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from app.routers.plans import router
from app.services.interview import Interview

@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    app=FastAPI();app.include_router(router)
    with TestClient(app) as client:yield client

def test_local_plan_uses_answer_and_anchors_opening(client):
    response=client.post('/api/plans',json={'name':'Aisha','quickAnswer':'A quiet conversation','opening':{'venue_name':'Cafe Demo','time':'Saturday afternoon'}})
    assert response.status_code==200
    data=response.json()
    assert data['mode']=='local'
    assert data['plan']['venue']=='Cafe Demo'
    assert data['plan']['when']=='Saturday afternoon'
    assert 'A quiet conversation' in data['plan']['reason']

def test_ai_question_then_plan_receives_same_answers(client,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','test-no-network')
    calls=[]
    async def model(self,instructions,payload,shape):
        calls.append((instructions,payload))
        if 'options' in shape['properties']:return {'question':'How would you like to start?','context':'','options':['Talk','Walk','Play']}
        return {'title':'A gentle start','description':'A short conversation.','venue':'Invented venue','when':'Invented time','reason':'You chose Talk.','conversationStarter':'What do you enjoy about a quiet conversation?'}
    monkeypatch.setattr(Interview,'model',model)
    question=client.post('/api/plans/question',json={'name':'Aisha','memories':[{'label':'I like quiet places','category':'Preference'}]}).json()
    assert question['options']==['Talk','Walk','Play']
    assert question['mode']=='ai'
    plan=client.post('/api/plans',json={'name':'Aisha','quickAnswer':question['question']+' Talk','opening':{'venue_name':'Given cafe','time':'Agree later','participants':['synthetic-agent-1']}}).json()
    assert plan['plan']['venue']=='Given cafe'
    assert plan['plan']['when']=='Agree later'
    assert calls[1][1]['name']=='Aisha'
    assert calls[1][1]['quickAnswer']=='How would you like to start? Talk'
    assert calls[1][1]['opening']['participants']==['synthetic-agent-1']

def test_missing_venue_time_does_not_invent_bookings(client):
    plan=client.post('/api/plans',json={'name':'Aisha'}).json()['plan']
    assert plan['venue']=='Choose a place together'
    assert plan['when']=='Agree a time together'

import os
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from .avatars import configured as avatar_configured
from ..services.interview import Interview
from ..services.voice import demo_voice,DEMO_LINES
router=APIRouter();interview=Interview()
@router.get('/api/sia/guide')
async def guide():return {'guide':interview.guide(),'avatarGeneration':avatar_configured(),'useAI':bool(os.getenv('OPENAI_API_KEY') or os.getenv('KYLE_INTERVIEW_URL')),'provider':'kyle' if os.getenv('KYLE_INTERVIEW_URL') else 'openai' if os.getenv('OPENAI_API_KEY') else 'local','elevenLabs':bool(os.getenv('ELEVENLABS_API_KEY'))}
@router.post('/api/sia/{action}')
async def handle(action:str,request:Request):
    if action not in {'guide','start','speech','turn','review','approve'}:return JSONResponse({'error':'Unknown interview route.'},status_code=404)
    try:
        raw=await request.body()
        if len(raw)>(400000 if action=='approve' else 48000):raise ValueError('Request is too large.')
        import json
        payload=json.loads(raw or '{}')
        if not isinstance(payload,dict):raise ValueError('Expected a JSON object.')
        if action=='speech' and request.headers.get('x-fieldwork-voice')!='1':return JSONResponse({'error':'Use the interview to request speech.'},status_code=403)
        return await interview.dispatch(action,payload)
    except LookupError as error:return JSONResponse({'error':str(error)},status_code=404)
    except RuntimeError as error:return JSONResponse({'error':str(error)},status_code=409)
    except ValueError as error:return JSONResponse({'error':str(error)},status_code=400)
    except Exception:return JSONResponse({'error':'The interview service could not complete this action. Please retry.'},status_code=502)
@router.post('/api/demo/speech')
async def demo(request:Request):
    try:
        data=await request.json()
        if not isinstance(data,dict) or data.get('line') not in DEMO_LINES:return JSONResponse({'error':'Unknown demo line.'},status_code=400)
        return await demo_voice(data['line'])
    except Exception:return JSONResponse({'error':'Use browser voice.'},status_code=503)

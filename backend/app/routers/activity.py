"""Narrative simulation activity: user-requested fiction, not an actual activity record."""
import json
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from ..services.activity import generate
router=APIRouter()
@router.post('/api/activity')
async def activity(request:Request):
    try:
        raw=await request.body()
        if len(raw)>80000:return JSONResponse({'error':'Context is too large.'},status_code=413)
        body=json.loads(raw)
        if not isinstance(body,dict) or not isinstance(body.get('context',{}),dict) or not isinstance(body.get('encounters',[]),list):raise ValueError()
        return await generate(body.get('context',{}),body.get('encounters',[])[:12],body.get('sceneEvidence') if isinstance(body.get('sceneEvidence'),dict) else {})
    except (ValueError,TypeError):return JSONResponse({'error':'Provide context and simulation encounters.'},status_code=400)

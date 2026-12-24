"""Narrative simulation activity: user-requested fiction, not an actual activity record."""
import json
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from ..services.activity import generate
router=APIRouter()
@router.post('/api/activity')
async def activity(request:Request):
    raw=await request.body()
    if len(raw)>80000:return JSONResponse({'error':'Context is too large.'},status_code=413)
    try:
        body=json.loads(raw)
        if not isinstance(body,dict) or not isinstance(body.get('context',{}),dict):raise ValueError()
    except ValueError:return JSONResponse({'error':'Provide your context.'},status_code=400)
    return await generate(body.get('context',{}))

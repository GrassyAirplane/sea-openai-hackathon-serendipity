"""Fictional profile introductions."""
import json
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from ..services.matches import match
router=APIRouter()
@router.post('/api/matches')
async def matches(request:Request):
    try:
        raw=await request.body()
        if len(raw)>80000:return JSONResponse({'error':'Context is too large.'},status_code=413)
        body=json.loads(raw)
        context=body.get('userContext',body.get('context',{})) if isinstance(body,dict) else None
        if not isinstance(context,dict):raise ValueError('Provide your context.')
        return await match(context)
    except (ValueError,TypeError) as error:return JSONResponse({'error':str(error) or 'Provide your context.'},status_code=400)

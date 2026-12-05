from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from ..services.plans import create_plan,create_question
router=APIRouter()
@router.post('/api/plans')
async def plan(request:Request):
    try:
        raw=await request.body()
        if len(raw)>48000:raise ValueError('This plan request is too large.')
        import json
        return await create_plan(json.loads(raw))
    except ValueError as error:return JSONResponse({'error':str(error)},status_code=400)
    except Exception:return JSONResponse({'error':'SIA could not finish this plan. Please try again.'},status_code=502)

@router.post('/api/plans/question')
async def question(request:Request):
    try:
        raw=await request.body()
        if len(raw)>48000:raise ValueError('This question request is too large.')
        import json
        return await create_question(json.loads(raw))
    except ValueError as error:return JSONResponse({'error':str(error)},status_code=400)
    except Exception:return JSONResponse({'error':'SIA could not finish this question. Please try again.'},status_code=502)

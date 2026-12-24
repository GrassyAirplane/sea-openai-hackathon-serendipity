"""Consolidated Serendipity API: uvicorn app.main:app --port 8000."""
import os
from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .config import FRONTEND_ORIGIN
from .services import model
from .routers import connections,interview,web,world,avatars,plans,activity,matches
app=FastAPI(title='Serendipity API',version='0.2.0')
origins=[value.strip() for value in os.getenv('CORS_ORIGINS','http://localhost:3000,http://127.0.0.1:3000').split(',') if value.strip()]
if FRONTEND_ORIGIN not in origins:origins.append(FRONTEND_ORIGIN)
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
@app.middleware('http')
async def request_policy(request:Request,call_next):
    if request.method in ('POST','PUT','PATCH','DELETE') and request.headers.get('origin') and request.headers['origin'] not in origins:return JSONResponse({'error':'Open this action from the app.'},status_code=403)
    try:
        if int(request.headers.get('content-length','0'))>(7500000 if request.url.path=='/api/avatars' else 1000000):return JSONResponse({'error':'Request too large.'},status_code=413)
    except ValueError:return JSONResponse({'error':'Invalid content length.'},status_code=400)
    response=await call_next(request)
    if not request.url.path.startswith('/world/'):response.headers['Cache-Control']='no-store'
    return response
@app.get('/health')
def health():return {'status':'ok'}
@app.get('/health/ai')
async def ai_health():return await model.check()
app.include_router(avatars.router);app.include_router(matches.router);app.include_router(activity.router);app.include_router(plans.router);app.include_router(connections.router);app.include_router(interview.router);app.include_router(web.router);app.include_router(world.router)
app.add_api_route('/api/simulation/day',world.day,methods=['GET'])

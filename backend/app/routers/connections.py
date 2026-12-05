"""Native FastAPI routes around Kyle's account-linking implementation."""
import json,sqlite3
from urllib.parse import urlsplit
from fastapi import APIRouter,Request
from fastapi.responses import FileResponse,JSONResponse,RedirectResponse
from ..config import BACKEND,FRONTEND_ORIGIN
from ..services.connections import Connections,BrowserLinks,LinkError,PROVIDERS
router=APIRouter()
db=sqlite3.connect(':memory:',check_same_thread=False)
db.execute('CREATE TABLE profiles(id TEXT PRIMARY KEY)')
links=Connections(db,FRONTEND_ORIGIN)
ASSETS=BACKEND/'static'/'connections'
files={'':'connections.html','style.css':'connections.css','page.js':'connections.js','brands.js':'brands.js','authorize':'authorize.html','authorize.js':'authorize.js'}
@router.api_route('/connections',methods=['GET','POST','DELETE'])
@router.api_route('/connections/{path:path}',methods=['GET','POST','DELETE'])
async def connection_route(request:Request,path:str=''):
    session=request.cookies.get('sc_links','')
    callback=path.startswith('callback/')
    try:
        if request.method=='GET' and path in files:return FileResponse(ASSETS/files[path],headers={'Cache-Control':'no-store'})
        if request.method in ('POST','DELETE') and request.headers.get('origin')!=links.origin:raise LinkError('Open connections from this app.',403)
        if path=='session' and request.method=='POST':
            raw=await request.body()
            if not 0<len(raw)<1024:raise LinkError('Invalid invitation')
            payload=json.loads(raw)
            if payload=={}:
                try:links.participant(session);return JSONResponse({})
                except LinkError:token=links.ticket('session',BrowserLinks({}),3600)
            elif isinstance(payload,dict) and isinstance(payload.get('invite'),str):token=links.redeem(payload['invite'])
            else:raise LinkError('Invalid invitation')
            response=JSONResponse({});response.set_cookie('sc_links',token,max_age=3600,path='/connections',httponly=True,samesite='lax',secure=links.origin.startswith('https://'));return response
        if path=='status' and request.method=='GET':
            pid=None
            if session:
                try:pid=links.participant(session)
                except LinkError:pass
            return {'participant':isinstance(pid,str),'temporary':isinstance(pid,BrowserLinks),'providers':links.status(pid)}
        parts=path.split('/');name=parts[-1]
        if name not in PROVIDERS:raise LinkError('Not found',404)
        if callback and request.method=='GET':return RedirectResponse('/connections?result='+links.finish(session,name,dict(request.query_params)),status_code=303)
        if len(parts)==2 and parts[0]=='link':
            if request.method=='POST':return links.start(session,name)
            if request.method=='DELETE':return links.disconnect(session,name)
        raise LinkError('Not found',404)
    except (ValueError,KeyError) as error:
        if callback:return RedirectResponse('/connections?result=failed',status_code=303)
        return JSONResponse({'error':str(error)},status_code=getattr(error,'status',400))

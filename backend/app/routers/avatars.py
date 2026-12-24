"""Private asynchronous photo characters, served by the root backend only."""
import base64,binascii,hashlib,importlib.util,json,logging,os,re,secrets,shutil,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, FileResponse
from ..config import DATA, BACKEND
from ..avatars.bodies import select_body
router=APIRouter()
logger=logging.getLogger('uvicorn.error')
executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='avatar')
slots=threading.BoundedSemaphore(3)
MAX_PHOTO=5*1024*1024
COOKIE='sia_avatar_session'
JOBS_ROOT=DATA/'avatar-jobs'
status_lock=threading.RLock()
def load(folder):
    with status_lock:
        return json.loads((folder/'status.json').read_text(encoding='utf8'))
def configured():
    models=BACKEND/'.data/avatar-models'
    return bool(os.getenv('OPENAI_API_KEY') and Path(os.getenv('AVATAR_YUNET') or models/'yunet.onnx').is_file() and Path(os.getenv('AVATAR_LANDMARKER') or models/'face_landmarker.task').is_file() and shutil.which(os.getenv('BLENDER_BIN') or 'blender') and all(importlib.util.find_spec(name) for name in ('cv2','mediapipe','numpy','PIL','scipy')))
def load_worker():
    from ..avatars.worker import build,config
    return build,config()
def folder_for(job_id):
    try:
        key=UUID(job_id)
        if key.version!=4 or str(key)!=job_id:raise ValueError()
    except (ValueError,AttributeError,TypeError):raise ValueError('Invalid character job ID.') from None
    return JOBS_ROOT/str(key)
def save(folder,state):
    with status_lock:
        temporary=folder/'status.tmp'
        temporary.write_text(json.dumps(state),encoding='utf8')
        temporary.replace(folder/'status.json')
def status(folder):
    value=load(folder)
    result={'jobId':folder.name,'status':value['status'],'source':'photo-generated'}
    if value.get('error'):result['error']=value['error']
    if value.get('bodyId'):result['bodyId']=value['bodyId']
    if value['status']=='ready':result.update(modelUrl=f'/api/avatars/{folder.name}/avatar.glb',previewUrl=f'/api/avatars/{folder.name}/preview.png')
    return result
def owner(token):return hashlib.sha256(token.encode()).hexdigest()
def authorized(folder,request):
    state=load(folder)
    token=request.cookies.get(COOKIE,'')
    return bool(token and secrets.compare_digest(state.get('owner',''),owner(token)))
def process(folder,media,build,settings):
    state=load(folder)
    final={**state,'status':'ready'}
    try:
        save(folder,{**state,'status':'processing'})
        metadata=build(folder,media,settings)
        if isinstance(metadata,dict) and metadata.get("bodyId"):final["bodyId"]=metadata["bodyId"]
    except Exception as error:
        logger.error('Character %s failed: %s: %s',folder.name,type(error).__name__,str(error)[:300])
        for name in ('avatar.glb','preview.png'):(folder/name).unlink(missing_ok=True)
        final={**state,'status':'failed','error':'Your character could not be created. Try a clear front-facing photo.'}
    finally:
        for name in ('upload','reference.png','avatar.blend'):(folder/name).unlink(missing_ok=True)
        save(folder,final)
        slots.release()
@router.post('/api/avatars')
async def create(request:Request):
    try:
        raw=await request.body()
        if len(raw)>7500000:return JSONResponse({'error':'Choose a smaller photo.'},status_code=413)
        body=json.loads(raw)
        if not isinstance(body,dict) or body.get('consent') is not True:raise ValueError()
        folder=folder_for(body.get('id',''))
        photo=body.get('photo','')
        match=re.fullmatch(r'data:(image/jpeg|image/png);base64,([A-Za-z0-9+/=]+)',photo) if isinstance(photo,str) else None
        if not match:raise ValueError()
        binary=base64.b64decode(match[2],validate=True)
        if not 0<len(binary)<=MAX_PHOTO:return JSONResponse({'error':'Choose a photo smaller than 5 MiB.'},status_code=413)
        if not (binary.startswith(b'\xff\xd8\xff') if match[1]=='image/jpeg' else binary.startswith(b'\x89PNG\r\n\x1a\n')):raise ValueError()
        token=request.cookies.get(COOKIE) or secrets.token_urlsafe(32)
        if folder.exists():
            if not authorized(folder,request):return JSONResponse({'error':'Character not found.'},status_code=404)
            return JSONResponse(status(folder),status_code=202)
        selected_body=select_body(body.get("bodyId"),body.get("gender"))
        try:build,settings=load_worker()
        except (ImportError,ValueError):return JSONResponse({'status':'failed','error':'Photo characters are not configured yet. Continue with your existing character.'},status_code=503)
        if not slots.acquire(blocking=False):return JSONResponse({'error':'Try again shortly.'},status_code=429)
        try:
            folder.mkdir(parents=True,mode=0o700)
            (folder/'upload').write_bytes(binary)
            save(folder,{'status':'queued','owner':owner(token),'bodyId':selected_body.stem})
            executor.submit(process,folder,match[1],build,settings)
        except Exception:
            (folder/'upload').unlink(missing_ok=True)
            slots.release()
            raise
        response=JSONResponse(status(folder),status_code=202)
        response.set_cookie(COOKIE,token,httponly=True,samesite='strict',secure=request.url.scheme=='https',path='/api/avatars',max_age=86400)
        return response
    except (ValueError,TypeError,binascii.Error):return JSONResponse({'error':'Choose a valid photo and confirm creating your character with OpenAI.'},status_code=400)
@router.get('/api/avatars/{job_id}')
def job(job_id:str,request:Request):
    try:
        folder=folder_for(job_id)
        if not authorized(folder,request):raise FileNotFoundError()
        return status(folder)
    except (ValueError,FileNotFoundError):return JSONResponse({'error':'Character not found.'},status_code=404)
@router.get('/api/avatars/{job_id}/{name}')
def artifact(job_id:str,name:str,request:Request):
    if name not in {'avatar.glb','preview.png'}:return JSONResponse({'error':'Not found.'},status_code=404)
    try:
        folder=folder_for(job_id)
        if not authorized(folder,request) or status(folder)['status']!='ready':raise FileNotFoundError()
        return FileResponse(folder/name,media_type='model/gltf-binary' if name.endswith('.glb') else 'image/png',headers={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})
    except (ValueError,FileNotFoundError):return JSONResponse({'error':'Character not found.'},status_code=404)

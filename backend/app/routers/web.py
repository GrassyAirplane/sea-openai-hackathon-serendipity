from fastapi import APIRouter
from fastapi.responses import JSONResponse
from ..services.web import search_public,extract_page
router=APIRouter()
@router.post('/api/context/web')
def web(payload:dict):
    try:return search_public(payload['query']) if 'query' in payload else extract_page(payload.get('url'))
    except (ValueError,OSError) as error:return JSONResponse({'error':str(error)},status_code=400)

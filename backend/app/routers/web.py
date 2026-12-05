from fastapi import APIRouter
from fastapi.responses import JSONResponse
from ..services.profiles import find_profiles
from ..services.web import search_public,extract_page
router=APIRouter()
@router.post('/api/context/web')
def web(payload:dict):
    try:return search_public(payload['query']) if 'query' in payload else extract_page(payload.get('url'))
    except (ValueError,OSError) as error:return JSONResponse({'error':str(error)},status_code=400)


@router.post("/api/context/profiles")
def profiles(payload: dict):
    try:
        return find_profiles(payload.get("provider"), payload.get("query"))
    except ValueError as error:
        return JSONResponse({"error": str(error)}, status_code=400)

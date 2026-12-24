"""One place for OpenAI calls, so a rejected key is logged instead of silently hidden."""
import json,logging,os,time
import httpx
logger=logging.getLogger('uvicorn.error')
BASE='https://api.openai.com/v1'
DEFAULT='gpt-6-luna'
class ModelUnavailable(RuntimeError):
    """OpenAI could not answer; `code` is safe to show and never contains the key."""
    def __init__(self,code):super().__init__(code);self.code=code
def enabled():return bool(os.getenv('OPENAI_API_KEY','').strip())
def name():return os.getenv('OPENAI_MODEL','').strip() or DEFAULT
def headers():return {'Authorization':'Bearer '+os.getenv('OPENAI_API_KEY','').strip()}
def error_code(response):
    try:error=response.json().get('error') or {}
    except (ValueError,AttributeError):error={}
    return str(error.get('code') or error.get('type') or 'http_error')
def fail(purpose,code):
    logger.error('OpenAI call failed (%s): %s',purpose,code)
    raise ModelUnavailable(code)
async def ask(purpose,instructions,payload,shape,timeout=35):
    """Return the parsed strict-JSON reply, or raise ModelUnavailable."""
    # Luna reasons by default; these are short, interactive drafting tasks.
    tuning={'reasoning':{'effort':'none'}} if name().startswith(DEFAULT) else {}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response=await client.post(BASE+'/responses',headers=headers(),json={'model':name(),**tuning,'store':False,'instructions':instructions,'input':json.dumps(payload,ensure_ascii=False),'text':{'format':{'type':'json_schema','name':purpose,'strict':True,'schema':shape}}})
    except httpx.HTTPError as error:fail(purpose,type(error).__name__)
    if not response.is_success:fail(purpose,f'{response.status_code} {error_code(response)}')
    try:
        for item in response.json().get('output',[]):
            for part in item.get('content') or []:
                if part.get('type')=='output_text':return json.loads(part['text'])
    except (ValueError,TypeError,AttributeError,KeyError):fail(purpose,'unreadable_reply')
    fail(purpose,'empty_reply')
_checked=(0.0,None)
async def check():
    """Validate the key and model without generating anything. Cached for a minute."""
    global _checked
    if not enabled():return {'ok':False,'model':name(),'code':'missing_key'}
    if _checked[1] and time.monotonic()-_checked[0]<60:return _checked[1]
    try:
        async with httpx.AsyncClient(timeout=10) as client:response=await client.get(f'{BASE}/models/{name()}',headers=headers())
        result={'ok':response.is_success,'model':name(),'code':'ok' if response.is_success else error_code(response)}
    except httpx.HTTPError as error:result={'ok':False,'model':name(),'code':type(error).__name__}
    _checked=(time.monotonic(),result)
    return result

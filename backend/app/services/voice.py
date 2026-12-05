import asyncio,base64,os
import httpx
DEMO_LINES={
'intro':'Hi everyone, I’m SIA. I get to know the little things that make you, you—and help turn shared interests into real-world connections.',
'question':'If you had a completely free Saturday, where would we find you—and what would make it a really good day?'}
_demo_cache={}
async def synthesize(text:str,timestamps:bool=False):
    key=os.getenv('ELEVENLABS_API_KEY','').strip()
    if not key:raise ValueError('Voice unavailable. Use browser speech.')
    voice=os.getenv('ELEVENLABS_VOICE_ID','hpp4J3VqNfWAUOO0d1Us').strip()
    suffix='/with-timestamps' if timestamps else ''
    async with httpx.AsyncClient(timeout=12) as client:
        response=await client.post('https://api.elevenlabs.io/v1/text-to-speech/'+voice+suffix,headers={'xi-api-key':key},json={'text':text,'model_id':'eleven_multilingual_v2'})
        if not response.is_success:raise ValueError('Voice unavailable. Use browser speech.')
        return response.json() if timestamps else {'audio':base64.b64encode(response.content).decode()}
async def demo_voice(line):
    if line not in DEMO_LINES:raise ValueError('Unknown demo line.')
    key=(os.getenv('ELEVENLABS_VOICE_ID',''),line)
    if key not in _demo_cache:_demo_cache[key]=asyncio.create_task(synthesize(DEMO_LINES[line]))
    try:return await asyncio.shield(_demo_cache[key])
    except Exception:_demo_cache.pop(key,None);raise

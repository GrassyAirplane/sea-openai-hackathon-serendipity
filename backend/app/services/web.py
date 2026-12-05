"""Bounded public-page fetching and relevance-filtered public search."""
import html,http.client,ipaddress,re,socket,ssl,time
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin,quote,parse_qs
from xml.etree import ElementTree
class PinnedHTTP(http.client.HTTPConnection):
    def connect(self):self.sock=socket.create_connection((self.pinned,self.port),timeout=self.timeout)
class PinnedHTTPS(http.client.HTTPSConnection):
    def connect(self):
        sock=socket.create_connection((self.pinned,self.port),timeout=self.timeout)
        self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
def read_page(url,hops=0,*,preview=False):
    parsed=urlsplit(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None,80,443) or hops>3:raise ValueError('Use a public HTTP or HTTPS page.')
    addresses=socket.getaddrinfo(parsed.hostname,parsed.port or (443 if parsed.scheme=='https' else 80),socket.AF_INET,socket.SOCK_STREAM)
    ips=[item[4][0] for item in addresses]
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):raise ValueError('Use a public website, not a local or private address.')
    transport=PinnedHTTPS if parsed.scheme=='https' else PinnedHTTP
    connection=transport(parsed.hostname,port=parsed.port,timeout=10);connection.pinned=ips[0]
    try:
        connection.request('GET',(parsed.path or '/')+('?' + parsed.query if parsed.query else ''),headers={'User-Agent':'SerendipityPageReader/1.0','Accept':'text/html,text/plain,application/rss+xml'})
        response=connection.getresponse()
        if response.status in (301,302,303,307,308) and response.getheader('Location'):return read_page(urljoin(url,response.getheader('Location')),hops+1,preview=preview)
        if response.status!=200:raise ValueError('This page could not be read. Try another public link.')
        if not response.getheader('Content-Type','').startswith(('text/html','text/plain','application/rss+xml','application/xml','text/xml')):raise ValueError('Choose a readable public page.')
        start=time.monotonic();chunks=[];length=0
        while True:
            chunk=response.read(65536)
            if not chunk:break
            length+=len(chunk)
            if preview and length>=960000:
                chunks.append(chunk);break
            if length>1000000:raise ValueError('This page is too large.')
            if time.monotonic()-start>12:raise ValueError('This page took too long to respond.')
            chunks.append(chunk)
        return b''.join(chunks).decode('utf-8',errors='replace'),url
    finally:connection.close()
def clean(text):return html.unescape(re.sub(r'<[^>]*>',' ',text)).strip()
class SearchLinks(HTMLParser):
    def __init__(self):super().__init__();self.results=[];self.current=None
    def handle_starttag(self,tag,attrs):
        values=dict(attrs)
        if tag=='a' and 'result__a' in values.get('class',''):
            url=urljoin('https://duckduckgo.com',html.unescape(values.get('href','')))
            self.current={'title':'','url':parse_qs(urlsplit(url).query).get('uddg',[url])[0],'text':''}
    def handle_data(self,text):
        if self.current is not None:self.current['title']+=text
    def handle_endtag(self,tag):
        if tag=='a' and self.current is not None:self.current['title']=clean(self.current['title']);self.results.append(self.current);self.current=None
def search_public(query, *, site=None, accept_url=None):
    if not isinstance(query,str) or not query.strip() or len(query)>250:raise ValueError('Enter your name or a public profile.')
    query=query.strip();words=[word for word in re.split(r'[^a-z0-9]+',query.lower()) if len(word)>2 and word not in {'https','http','www','com','official','profile','singer','linkedin','about'}][:2]
    search_term = f"{query} site:{site}" if site else query
    def relevant(item):
        if accept_url and not accept_url(item["url"]):return False
        tokens=set(re.split(r'[^a-z0-9]+',(item['title']+' '+item['text']+' '+item['url']).lower()))
        return bool(words) and all(word in tokens for word in words) and item['url'].startswith(('http://','https://'))
    results=[]
    try:
        raw,_=read_page('https://www.bing.com/search?format=rss&q='+quote(search_term));root=ElementTree.fromstring(raw)
        results=[{'title':clean(item.findtext('title',''))[:200],'url':item.findtext('link',''),'text':clean(item.findtext('description',''))[:650]} for item in root.findall('.//item')][:20]
        results=[item for item in results if relevant(item)]
    except (ValueError,OSError,ElementTree.ParseError):pass
    if not results:
        raw,_=read_page('https://html.duckduckgo.com/html/?q='+quote(search_term));parser=SearchLinks();parser.feed(raw);results=[item for item in parser.results if relevant(item)]
    if not results:raise ValueError('No matching public pages found. Try your full name and city, or paste a specific public profile.')
    return {'query':query,'results':results[:6]}
def extract_page(url):
    if not isinstance(url,str) or len(url)>2000:raise ValueError('Paste a public webpage URL.')
    raw,url=read_page(url);title=re.search(r'<title[^>]*>([\s\S]*?)</title>',raw,re.I)
    text=re.sub(r'<(script|style|noscript|svg)\b[^>]*>[\s\S]*?</\1>',' ',raw,flags=re.I)
    text=re.sub(r'\s+',' ',clean(text)).strip()[:8000]
    if not text:raise ValueError('No readable text found. Try a public article or about page.')
    return {'title':clean(title[1])[:200] if title else urlsplit(url).hostname,'text':text,'url':url}

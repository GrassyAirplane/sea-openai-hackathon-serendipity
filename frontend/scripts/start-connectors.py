"""Serve Kyle's connection implementation behind the local frontend proxy."""
from pathlib import Path
import os, sys, sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'kyle'/'backend'))
from app.api.connections import Connections, handle_page
origin=os.environ.get('CONNECTIONS_PUBLIC_ORIGIN','http://localhost:3000')
links=Connections(sqlite3.connect(':memory:'),origin)
class Handler(BaseHTTPRequestHandler):
    def handle_request(self):
        handle_page(self,links)
    do_GET=do_POST=do_DELETE=handle_request
    def log_message(self,*args): pass
print('Connections service: http://127.0.0.1:8768; app origin: '+origin,flush=True)
HTTPServer(('127.0.0.1',8768),Handler).serve_forever()

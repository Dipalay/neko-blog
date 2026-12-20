#!/usr/bin/env python3
"""Local server for the blog. Admin edits are only accepted from this computer
and are written to content.json and media/."""
import http.server, json, os, re, time, secrets, urllib.parse
import publisher
ROOT=os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT); os.makedirs('media',exist_ok=True)
OK_ORIGINS=('null','http://localhost:8000','http://127.0.0.1:8000')
class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        o=self.headers.get('Origin')
        if o in OK_ORIGINS and self.local(): self.send_header('Access-Control-Allow-Origin',o)
        super().end_headers()
    def do_OPTIONS(self):
        self.send_response(204); self.send_header('Access-Control-Allow-Methods','GET,POST'); self.send_header('Access-Control-Allow-Headers','*'); self.end_headers()
    def local(self): return self.client_address[0] in ('127.0.0.1','::1')
    def deny(self): self.send_response(403); self.end_headers()
    def do_GET(self):
        if self.path.startswith('/api/publish-status') and self.local():
            self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers()
            self.wfile.write(json.dumps(publisher.get_state()).encode()); return
        if self.path.startswith('/api/ping'):
            return self.send_response(200 if self.local() else 403) or self.end_headers()
        super().do_GET()
    def do_POST(self):
        o=self.headers.get('Origin')
        if not self.local() or (o and o not in OK_ORIGINS): return self.deny()
        n=int(self.headers.get('Content-Length',0)); body=self.rfile.read(n)
        u=urllib.parse.urlparse(self.path)
        if u.path=='/api/save':
            json.loads(body)
            open('content.json','wb').write(body); publisher.schedule(); self.send_response(200); self.end_headers()
        elif u.path=='/api/upload':
            name=urllib.parse.parse_qs(u.query).get('name',['file'])[0]
            ext=os.path.splitext(name)[1].lower()
            if not re.fullmatch(r'\.(jpg|jpeg|png|gif|webp|mp3|ogg|wav|m4a|flac)',ext): return self.deny()
            fn=f"media/{int(time.time())}{secrets.token_hex(3)}{ext}"
            open(fn,'wb').write(body)
            self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers()
            self.wfile.write(json.dumps({'path':fn}).encode())
        else: self.deny()
if __name__=='__main__':
    print('Blog on http://localhost:8000  (admin only from this computer)')
    http.server.ThreadingHTTPServer(('0.0.0.0',8000),H).serve_forever()

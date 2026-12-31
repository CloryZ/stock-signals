"""股票信号网页: .venv/bin/python serve.py  然后打开 http://localhost:8766
开着的时候每小时更新一次最近看过的股票和重大消息, 每月更新一次股票名单。只有这台电脑能打开。"""
import json, threading, time, traceback
from datetime import datetime, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
import news, peers, stock

class Page(SimpleHTTPRequestHandler):
    def do_GET(self):
        u = urlsplit(self.path); q = parse_qs(u.query, keep_blank_values=True)
        if not u.path.startswith('/api/'): return super().do_GET()
        # 只回应本机网页, 不让别的网站借用
        if self.headers.get('Host', '').split(':')[0] not in ('localhost', '127.0.0.1') or self.headers.get('Sec-Fetch-Site') == 'cross-site': return self.send_error(403)
        try:
            if u.path == '/api/search': body = json.dumps(stock.search(q.get('q', [''])[0][:40]), ensure_ascii=False)
            elif u.path == '/api/stock': body = stock.stock(q.get('id', [''])[0][:12])
            elif u.path == '/api/news': body = news.news(q.get('id', [''])[0][:12])
            elif u.path == '/api/peers': body = peers.peers(q.get('id', [''])[0][:12], [x[:12] for x in q['with'][0].split(',') if x][:8] if 'with' in q else None)
            else: return self.send_error(404)
        except Exception: traceback.print_exc(); return self.send_error(500)
        b = body.encode(); self.send_response(200)
        for k, v in (('Content-Type', 'application/json; charset=utf-8'), ('Cache-Control', 'no-store'), ('Content-Length', str(len(b)))): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

def keep_fresh():
    while True:
        try:
            db = stock.connect(); t = stock.marked(db, 'universe'); db.close()
            stock.refresh()
            db = stock.connect(); ids = [i for i, in db.execute('select id from recent order by seen desc limit 8')]; db.close()
            for i in ids: news.news(i); time.sleep(1)
            if not t or datetime.now() - t > timedelta(days=30): stock.update_list()   # 同一个连接, 不另开进程
        except Exception: traceback.print_exc()
        time.sleep(3600)

if __name__ == '__main__':
    threading.Thread(target=keep_fresh, daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1', 8766), partial(Page, directory=str(stock.HERE / 'site'))).serve_forever()

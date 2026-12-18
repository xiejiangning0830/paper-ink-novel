import os,json,getpass,urllib.request,urllib.error,webbrowser
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
ORIGIN='http://127.0.0.1:8765'
keys={p:os.environ.get(p+'_API_KEY') or getpass.getpass(p+' API Key: ') for p in ('DEEPSEEK','OPENAI')}
models={'DEEPSEEK':os.environ.get('DEEPSEEK_MODEL','deepseek-chat'),'OPENAI':os.environ.get('OPENAI_MODEL','gpt-4.1')}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def reply(self,status,data):
  self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(data,ensure_ascii=False).encode())
 def valid(self): return self.headers.get('Host')=='127.0.0.1:8765'
 def do_GET(self):
  if not self.valid() or self.path!='/': return self.reply(404,{'error':'Not found'})
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(Path(__file__).with_name('index.html').read_bytes())
 def do_POST(self):
  if not self.valid() or self.path!='/api/generate' or self.headers.get('Origin')!=ORIGIN or self.headers.get('X-Paper-Ink')!='1': return self.reply(403,{'error':'Forbidden'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=200000: return self.reply(400,{'error':'Invalid size'})
   d=json.loads(self.rfile.read(n));task=d['task']
   if task not in ('creative','writing','architecture','review'): return self.reply(400,{'error':'Invalid task'})
   p='OPENAI' if task in ('architecture','review') else 'DEEPSEEK'
   base='https://api.openai.com/v1' if p=='OPENAI' else 'https://api.deepseek.com/v1'
   payload={'model':models[p],'messages':[{'role':'system','content':str(d['system'])},{'role':'user','content':str(d['prompt'])}],'max_tokens':4096}
   req=urllib.request.Request(base+'/chat/completions',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+keys[p],'Content-Type':'application/json'})
   with urllib.request.urlopen(req,timeout=180) as r: result=json.load(r)
   self.reply(200,{'text':result['choices'][0]['message']['content'],'model':models[p]})
  except urllib.error.HTTPError as e: self.reply(502,{'error':'模型接口 HTTP '+str(e.code)})
  except Exception: self.reply(500,{'error':'请求失败，请检查网络及模型配置'})
if __name__=='__main__':
 server=HTTPServer(('127.0.0.1',8765),Handler)
 webbrowser.open(ORIGIN)
 print('Paper Ink: '+ORIGIN)
 server.serve_forever()

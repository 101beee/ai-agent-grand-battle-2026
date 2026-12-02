"""Trusted sandbox bridge. Only the configured model host is reachable."""
import socket,threading,select,sys,subprocess

def pump(a,b):
 try:
  while True:
   ready,_,_=select.select([a,b],[],[],120)
   if not ready:return
   for src in ready:
    data=src.recv(65536)
    if not data:return
    (b if src is a else a).sendall(data)
 except OSError:pass
 finally:a.close();b.close()

def inner(unix_dir,args):
 def listen(port,path):
  listener=socket.socket();listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);listener.bind(('127.0.0.1',port));listener.listen()
  def accept():
   while True:
    a,_=listener.accept();b=socket.socket(socket.AF_UNIX);b.connect(path);threading.Thread(target=pump,args=(a,b),daemon=True).start()
  threading.Thread(target=accept,daemon=True).start()
 listen(443,unix_dir+'/relay.sock')
 listen(11434,unix_dir+'/ollama.sock')
 return subprocess.call(args)
if __name__=='__main__':sys.exit(inner(sys.argv[1],sys.argv[2:]))

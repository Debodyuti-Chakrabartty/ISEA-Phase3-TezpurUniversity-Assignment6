import socket
import threading
import json
import hashlib
import time
from datetime import datetime
import os
import psutil
import csv

# Task 4: Load configurations dynamically
with open('config.json', 'r') as f:
    config = json.load(f)

HOST = config['HOST']
PORT = config['PORT']
TIMEOUT = config['TIMEOUT']
BUFFER_SIZE = config['BUFFER_SIZE']

clients = {}
last_activity = {}
failed_attempts = {}

# Task 3: Thread Locks for Scalability (Prevents crashes with 10+ clients)
client_lock = threading.Lock() 
throughput_lock = threading.Lock()

server_running = True
bytes_transferred = 0

def log_security(msg):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open('security_log.txt', 'a') as f: f.write(f"[{timestamp}] {msg}\n")
    print(f"Log: {msg}")

def load_users():
    if not os.path.exists('users.json'): return {}
    try:
        with open('users.json', 'r') as f: return json.load(f)
    except: return {}

def save_users(users):
    with open('users.json', 'w') as f: json.dump(users, f)

# Task 5: Performance Evaluation Thread
def performance_monitor():
    with open('performance_results.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Timestamp', 'CPU_Usage(%)', 'Memory_Usage(MB)', 'Active_Clients', 'Throughput(Bps)'])
        while server_running:
            time.sleep(5)
            cpu = psutil.cpu_percent()
            mem = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
            with client_lock: active = len(clients)
            
            global bytes_transferred
            with throughput_lock:
                throughput = bytes_transferred / 5 # Bytes per second
                bytes_transferred = 0
                
            timestamp = datetime.now().strftime('%H:%M:%S')
            writer.writerow([timestamp, cpu, mem, active, throughput])
            f.flush()

def session_manager():
    while server_running:
        time.sleep(5)
        current_time = time.time()
        with client_lock:
            for conn in list(last_activity.keys()):
                if current_time - last_activity[conn] > TIMEOUT:
                    user = clients.get(conn, "Unknown")
                    log_security(f"Timeout: {user} disconnected.")
                    try:
                        conn.send("Server: Disconnected due to inactivity.".encode('utf-8'))
                        conn.close()
                    except: pass
                    remove_client_unsafe(conn)

def remove_client_unsafe(conn):
    # Task 1: Release resources correctly
    if conn in clients:
        user = clients[conn]
        del clients[conn]
        if conn in last_activity: del last_activity[conn]
        broadcast_unsafe(f"Server: {user} left the chat!")
        log_security(f"Disconnect: {user} removed from active session.")

def broadcast_unsafe(message):
    global bytes_transferred
    encoded_msg = message.encode('utf-8')
    with throughput_lock: bytes_transferred += len(encoded_msg) * len(clients)
    for conn in list(clients.keys()):
        try: conn.send(encoded_msg)
        except: remove_client_unsafe(conn)

def broadcast(message):
    with client_lock: broadcast_unsafe(message)

def handle_client(conn, addr):
    global bytes_transferred
    try:
        conn.send('AUTH'.encode('utf-8'))
        data = conn.recv(BUFFER_SIZE)
        with throughput_lock: bytes_transferred += len(data)
        auth_data = data.decode('utf-8').split("||")
        
        if len(auth_data) != 2:
            conn.send("REJECT: Invalid input format".encode('utf-8'))
            return

        username, password = auth_data
        
        with client_lock:
            if failed_attempts.get(username, 0) >= 5:
                conn.send("REJECT: Account blocked".encode('utf-8'))
                return
        
        users_db = load_users()
        pwd_hash = hashlib.sha256(password.encode()).hexdigest()

        if username in users_db:
            if users_db[username] != pwd_hash:
                with client_lock:
                    failed_attempts[username] = failed_attempts.get(username, 0) + 1
                conn.send("REJECT: Incorrect password".encode('utf-8'))
                return
        else:
            users_db[username] = pwd_hash
            save_users(users_db)

        with client_lock:
            if username in clients.values():
                conn.send("REJECT: User already logged in".encode('utf-8'))
                return
            failed_attempts[username] = 0 
            clients[conn] = username
            last_activity[conn] = time.time()
        
        conn.send("ACCEPT".encode('utf-8'))
        broadcast(f"Server: {username} joined the chat!")

        while server_running:
            msg = conn.recv(BUFFER_SIZE)
            # Task 1: Detect disconnected clients automatically
            if not msg: break 
            
            with throughput_lock: bytes_transferred += len(msg)
            decoded_msg = msg.decode('utf-8')
            
            with client_lock: last_activity[conn] = time.time() 

            if decoded_msg == '/list':
                with client_lock:
                    online = "Server: Online users: " + ", ".join(clients.values())
                conn.send(online.encode('utf-8'))
            elif decoded_msg.startswith('/msg '):
                parts = decoded_msg.split(' ', 2)
                if len(parts) == 3:
                    target, priv_msg = parts[1], parts[2]
                    with client_lock:
                        for c, u in clients.items():
                            if u == target:
                                c.send(f"[Private from {username}]: {priv_msg}".encode('utf-8'))
                                break
            else:
                broadcast(decoded_msg)
                
    except ConnectionResetError:
        log_security(f"Connection suddenly dropped by {addr}")
    except Exception as e:
        log_security(f"Error handling client {addr}: {e}")
    finally:
        with client_lock: remove_client_unsafe(conn)
        try: conn.close()
        except: pass

def start_server():
    global server_running
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    
    # Task 3: Scalability Enhancement (Support at least 10 concurrent clients)
    server.listen(config.get('MAX_CONNECTIONS', 15)) 
    print(f"Scalable Server running on {HOST}:{PORT}...")
    
    threading.Thread(target=session_manager, daemon=True).start()
    threading.Thread(target=performance_monitor, daemon=True).start()

    try:
        while server_running:
            server.settimeout(1.0) # Allows checking for KeyboardInterrupt
            try:
                conn, addr = server.accept()
                threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
            except socket.timeout: continue
            
    # Task 2: Graceful Shutdown
    except KeyboardInterrupt:
        print("\nInitiating graceful shutdown... Disconnecting all clients safely.")
        server_running = False
        with client_lock:
            for c in list(clients.keys()):
                try: 
                    c.send("Server is shutting down for maintenance.".encode('utf-8'))
                    c.close()
                except: pass
        server.close()
        print("Server shut down successfully.")

if __name__ == "__main__":
    start_server()

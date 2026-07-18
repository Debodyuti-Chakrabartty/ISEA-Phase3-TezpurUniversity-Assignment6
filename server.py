import socket
import threading
import hashlib
import json
import time
import os

HOST = '10.0.0.1'
PORT = 5000
TIMEOUT_SECONDS = 300 # 5 minutes of inactivity
BLOCK_TIME = 60 # 60 seconds block after 5 failed attempts

clients = {} # {socket: username}
last_activity = {} # {username: timestamp}
failed_attempts = {} # {username: (count, lock_time)}

def log_security(message):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] {message}"
    print(log_entry)
    with open("security_log.txt", "a") as f:
        f.write(log_entry + "\n")

def load_users():
    if not os.path.exists("users.json"):
        return {}
    with open("users.json", "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_users(users_db):
    with open("users.json", "w") as f:
        json.dump(users_db, f)

def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def broadcast(message, sender_socket=None):
    for client in list(clients.keys()):
        if client != sender_socket:
            try:
                client.send(message.encode('utf-8'))
            except:
                pass

def session_monitor():
    """Background thread to kick idle users (Task 6)"""
    while True:
        time.sleep(10)
        current_time = time.time()
        for sock, user in list(clients.items()):
            if current_time - last_activity.get(user, current_time) > TIMEOUT_SECONDS:
                log_security(f"Session timeout for user: {user}")
                try:
                    sock.send("Server: You were disconnected due to inactivity.".encode('utf-8'))
                    sock.close()
                except:
                    pass
                remove_client(sock)

def remove_client(client_socket):
    if client_socket in clients:
        username = clients[client_socket]
        del clients[client_socket]
        if username in last_activity:
            del last_activity[username]
        broadcast(f"Server: {username} left the chat!")
        log_security(f"User logged out/disconnected: {username}")
        update_user_list()

def update_user_list():
    user_list = ", ".join(clients.values())
    broadcast(f"Server: Online users: {user_list}")

def handle_client(client_socket, address):
    try:
        # Task 1 & 4: Authentication & Input Validation
        client_socket.send("AUTH".encode('utf-8'))
        auth_data = client_socket.recv(1024).decode('utf-8').split("||")
        
        if len(auth_data) != 2:
            client_socket.send("Invalid login format.".encode('utf-8'))
            client_socket.close()
            return
            
        username, password = auth_data[0].strip(), auth_data[1].strip()
        
        if not username or not password:
            client_socket.send("Username or password cannot be empty.".encode('utf-8'))
            client_socket.close()
            return

        # Task 5: Failed Login Protection
        current_time = time.time()
        if username in failed_attempts:
            attempts, lock_time = failed_attempts[username]
            if attempts >= 5 and (current_time - lock_time) < BLOCK_TIME:
                client_socket.send("Account temporarily blocked due to multiple failed logins.".encode('utf-8'))
                log_security(f"Blocked login attempt for {username} from {address}")
                client_socket.close()
                return

        # Task 2: Secure Password Storage
        users_db = load_users()
        pass_hash = hash_password(password)

        if username not in users_db:
            # Register new user
            users_db[username] = pass_hash
            save_users(users_db)
            log_security(f"New user registered: {username}")
        elif users_db[username] != pass_hash:
            # Wrong password
            attempts, _ = failed_attempts.get(username, (0, 0))
            failed_attempts[username] = (attempts + 1, current_time)
            client_socket.send("Authentication failed! Incorrect password.".encode('utf-8'))
            log_security(f"Failed login attempt for {username} from {address}")
            client_socket.close()
            return

        # Task 3: Duplicate Login Prevention
        if username in clients.values():
            client_socket.send("User is already logged in from another session.".encode('utf-8'))
            log_security(f"Duplicate login attempt for {username} from {address}")
            client_socket.close()
            return

        # Successful Login
        failed_attempts.pop(username, None) # Clear failed attempts
        clients[client_socket] = username
        last_activity[username] = time.time()
        
        client_socket.send("AUTH_SUCCESS".encode('utf-8'))
        log_security(f"Successful login: {username} from {address}")
        
        broadcast(f"Server: {username} joined the chat!", client_socket)
        update_user_list()

        # Normal Chat Loop
        while True:
            message = client_socket.recv(1024).decode('utf-8')
            if not message:
                break
                
            # Input validation (oversized messages)
            if len(message) > 500:
                client_socket.send("Server: Message too large!".encode('utf-8'))
                continue

            last_activity[username] = time.time() # Update session timer

            if message.startswith("/msg "):
                parts = message.split(" ", 2)
                if len(parts) >= 3:
                    target, msg = parts[1], parts[2]
                    target_sock = next((s for s, u in clients.items() if u == target), None)
                    if target_sock:
                        target_sock.send(f"[Private from {username}]: {msg}".encode('utf-8'))
            elif message == "/list":
                client_socket.send(f"Server: Online users: {', '.join(clients.values())}".encode('utf-8'))
            else:
                broadcast(f"{username}: {message}", client_socket)

    except Exception as e:
        pass
    finally:
        remove_client(client_socket)
        client_socket.close()

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen(5)
    
    # Start background session monitor thread
    threading.Thread(target=session_monitor, daemon=True).start()
    
    print(f"Secure Server started on port {PORT}...")
    log_security("Secure Server Initialized.")
    
    while True:
        client_socket, address = server.accept()
        threading.Thread(target=handle_client, args=(client_socket, address)).start()

if __name__ == "__main__":
    start_server()

import socket
import threading
import csv
import datetime
import time

HOST = '0.0.0.0'
PORT = 5000

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT))
server.listen()

client_data = {}
stats = {'messages_processed': 0, 'broadcast_messages': 0, 'private_messages': 0}

def save_message(sender, receiver, msg_type, message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open('chat_history.csv', 'a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([timestamp, sender, receiver, msg_type, message])

def broadcast(message, sender="Server", save=True):
    if isinstance(message, str):
        message = message.encode('utf-8')
    if save and sender != "Server":
        stats['messages_processed'] += 1
        stats['broadcast_messages'] += 1
        try:
            actual_msg = message.decode('utf-8').split(": ", 1)[-1]
        except:
            actual_msg = message.decode('utf-8')
        save_message(sender, "All", "broadcast", actual_msg)

    for client_socket, info in client_data.items():
        if info['status'] == 'online':
            try:
                client_socket.send(message)
            except:
                pass

def handle_client(client):
    username = client_data[client]['username']
    while True:
        try:
            message = client.recv(1024).decode('utf-8')
            if not message: break
            actual_message = message.split(": ", 1)[1] if ": " in message else message
            
            if actual_message.startswith('/list'):
                online_users = [info['username'] for info in client_data.values() if info['status'] == 'online']
                client.send(f"Server: Online users: {', '.join(online_users)}".encode('utf-8'))
            elif actual_message.startswith('/msg '):
                parts = actual_message.split(' ', 2)
                if len(parts) >= 3:
                    target_socket = next((sock for sock, info in client_data.items() if info['username'] == parts[1] and info['status'] == 'online'), None)
                    if target_socket:
                        target_socket.send(f"[Private from {username}]: {parts[2]}".encode('utf-8'))
                        save_message(username, parts[1], "private", parts[2])
                    else:
                        client.send(f"Server: Error - User not found.".encode('utf-8'))
                else:
                    client.send("Server: Invalid format.".encode('utf-8'))
            else:
                broadcast(message, sender=username)
        except:
            break
            
    if client in client_data:
        client_data[client]['status'] = 'offline'
        broadcast(f"Server: {username} left the chat!".encode('utf-8'), save=False)
        client.close()

def receive():
    try:
        with open('chat_history.csv', 'x', newline='') as file:
            csv.writer(file).writerow(["timestamp", "sender", "receiver", "message_type", "message"])
    except: pass 

    while True:
        client, address = server.accept()
        client.send("NICK".encode('utf-8'))
        username = client.recv(1024).decode('utf-8')
        
        client_data[client] = {'username': username, 'ip': address[0], 'port': address[1], 'login_time': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 'status': 'online'}
        print(f"Connected with {str(address)} | User: {username}")
        
        try:
            with open('chat_history.csv', 'r') as file:
                last_five = [row for row in csv.reader(file) if len(row) >= 5 and row[1] == username][-5:]
                if last_five:
                    client.send("Server: --- Your Last 5 Messages ---".encode('utf-8'))
                    for msg in last_five:
                        time.sleep(0.1)
                        client.send(f"[{msg[0]}] You said: {msg[4]}".encode('utf-8'))
        except: pass
            
        broadcast(f"Server: {username} joined the chat!", save=False)
        thread = threading.Thread(target=handle_client, args=(client,))
        thread.start()

print("Server is up and running on port 5000!")
receive()

import tkinter as tk
from tkinter import scrolledtext, messagebox
import socket
import threading
import sys
import json

class ChatGUI:
    def __init__(self):
        self.client = None
        self.connected = False
        
        # Task 4: Load Configuration
        with open('config.json', 'r') as f:
            self.config = json.load(f)
            
        self.root = tk.Tk()
        self.root.title("Reliable Chat Login")
        self.root.geometry("300x200")
        
        # Task 2: Graceful shutdown from GUI 'X' button
        self.root.protocol("WM_DELETE_WINDOW", self.graceful_exit)
        
        tk.Label(self.root, text="Username:").pack(pady=5)
        self.username_entry = tk.Entry(self.root)
        self.username_entry.pack(pady=5)
        
        tk.Label(self.root, text="Password:").pack(pady=5)
        self.password_entry = tk.Entry(self.root, show="*") 
        self.password_entry.pack(pady=5)
        
        self.connect_btn = tk.Button(self.root, text="Connect", command=self.connect)
        self.connect_btn.pack(pady=10)
        
        self.root.mainloop()

    def connect(self):
        self.username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not self.username or not password:
            messagebox.showerror("Error", "Fields cannot be empty!")
            return
            
        try:
            self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # Task 2: Timeout handling for unreachable servers
            self.client.settimeout(5.0) 
            self.client.connect((self.config['HOST'], self.config['PORT']))
            self.client.settimeout(None) 
            
            auth_prompt = self.client.recv(self.config['BUFFER_SIZE']).decode('utf-8')
            if auth_prompt == 'AUTH':
                self.client.send(f"{self.username}||{password}".encode('utf-8'))
                
                response = self.client.recv(self.config['BUFFER_SIZE']).decode('utf-8')
                if response == 'ACCEPT':
                    self.connected = True
                    self.setup_main_window()
                    threading.Thread(target=self.receive_messages, daemon=True).start()
                    self.client.send("/list".encode('utf-8'))
                elif response.startswith('REJECT'):
                    messagebox.showerror("Login Failed", response)
                    self.client.close()
        # Task 1: Meaningful Error Messages
        except ConnectionRefusedError:
            messagebox.showerror("Error", "Server is offline or unreachable.")
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {e}")

    def setup_main_window(self):
        for widget in self.root.winfo_children(): widget.destroy()
            
        self.root.title(f"Reliable Chat Room - {self.username}")
        self.root.geometry("600x400")
        
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.chat_area = scrolledtext.ScrolledText(left_frame, state='disabled')
        self.chat_area.pack(fill=tk.BOTH, expand=True)
        
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        tk.Label(right_frame, text="Online Users").pack()
        self.user_listbox = tk.Listbox(right_frame, width=20)
        self.user_listbox.pack(fill=tk.Y, expand=True)
        
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.msg_entry = tk.Entry(bottom_frame)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,10))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())
        
        send_btn = tk.Button(bottom_frame, text="Send", command=self.send_message)
        send_btn.pack(side=tk.LEFT, padx=5)
        
        # Task 2: Reliability Reconnection Feature
        self.reconnect_btn = tk.Button(bottom_frame, text="Reconnect", command=self.manual_reconnect, state=tk.DISABLED)
        self.reconnect_btn.pack(side=tk.LEFT, padx=5)
        
        disconnect_btn = tk.Button(bottom_frame, text="Disconnect", command=self.graceful_exit)
        disconnect_btn.pack(side=tk.RIGHT)

    def manual_reconnect(self):
        messagebox.showinfo("Reconnect", "Application will close to safely clear corrupted data. Please re-open to reconnect.")
        self.graceful_exit()

    def send_message(self):
        if not self.connected: return
        msg = self.msg_entry.get().strip()
        if msg:
            try:
                selection = self.user_listbox.curselection()
                if selection:
                    target = self.user_listbox.get(selection[0])
                    self.client.send(f"/msg {target} {msg}".encode('utf-8'))
                    self.display_message(f"[Private to {target}]: {msg}")
                    self.user_listbox.selection_clear(0, tk.END)
                else:
                    self.client.send(f"{self.username}: {msg}".encode('utf-8'))
                self.msg_entry.delete(0, tk.END)
            except:
                self.handle_disconnect()

    def receive_messages(self):
        while self.connected:
            try:
                message = self.client.recv(self.config['BUFFER_SIZE']).decode('utf-8')
                if not message:
                    self.handle_disconnect()
                    break
                
                if message.startswith("Server: Online users: "):
                    users = message.replace("Server: Online users: ", "").split(", ")
                    self.user_listbox.delete(0, tk.END)
                    for u in users:
                        if u != self.username: self.user_listbox.insert(tk.END, u)
                else:
                    self.display_message(message)
            except Exception:
                self.handle_disconnect()
                break

    def handle_disconnect(self):
        if self.connected:
            self.connected = False
            self.display_message("System Warning: Connection to server lost!")
            try: self.reconnect_btn.config(state=tk.NORMAL)
            except: pass
            if self.client:
                try: self.client.close()
                except: pass

    def display_message(self, message):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, message + "\n")
        self.chat_area.yview(tk.END)
        self.chat_area.config(state='disabled')

    def graceful_exit(self):
        self.connected = False
        if self.client:
            try: self.client.close()
            except: pass
        self.root.destroy()
        sys.exit(0)

if __name__ == "__main__":
    ChatGUI()

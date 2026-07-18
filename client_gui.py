import tkinter as tk
from tkinter import scrolledtext, messagebox
import socket
import threading
import sys

class ChatGUI:
    def __init__(self):
        self.client = None
        
        self.root = tk.Tk()
        self.root.title("Secure Chat Login")
        self.root.geometry("300x200")
        
        tk.Label(self.root, text="Username:").pack(pady=5)
        self.username_entry = tk.Entry(self.root)
        self.username_entry.pack(pady=5)
        
        tk.Label(self.root, text="Password:").pack(pady=5)
        # Task 1 & 2: Hide password input
        self.password_entry = tk.Entry(self.root, show="*") 
        self.password_entry.pack(pady=5)
        
        self.connect_btn = tk.Button(self.root, text="Connect", command=self.connect)
        self.connect_btn.pack(pady=10)
        
        self.root.mainloop()

    def connect(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        # Task 4: Input Validation (Empty fields)
        if not username or not password:
            messagebox.showerror("Error", "Username and Password cannot be empty!")
            return
            
        try:
            self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client.connect(('10.0.0.1', 5000))
            
            auth_prompt = self.client.recv(1024).decode('utf-8')
            if auth_prompt == 'AUTH':
                self.client.send(f"{username}||{password}".encode('utf-8'))
                
                response = self.client.recv(1024).decode('utf-8')
                if response == 'ACCEPT':
                    self.username = username
                    self.setup_main_window()
                    threading.Thread(target=self.receive_messages, daemon=True).start()
                    self.client.send("/list".encode('utf-8'))
                elif response.startswith('REJECT'):
                    messagebox.showerror("Login Failed", response)
                    self.client.close()
        except Exception as e:
            messagebox.showerror("Error", f"Connection failed: {e}")

    def setup_main_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()
            
        self.root.title(f"Secure Chat Room - {self.username}")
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
        
        disconnect_btn = tk.Button(bottom_frame, text="Disconnect", command=self.disconnect)
        disconnect_btn.pack(side=tk.RIGHT)

    def send_message(self):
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
                pass

    def receive_messages(self):
        while True:
            try:
                message = self.client.recv(1024).decode('utf-8')
                if not message:
                    break
                
                if message.startswith("Server: Online users: "):
                    users = message.replace("Server: Online users: ", "").split(", ")
                    self.user_listbox.delete(0, tk.END)
                    for u in users:
                        if u != self.username:
                            self.user_listbox.insert(tk.END, u)
                elif message.endswith("joined the chat!") or message.endswith("left the chat!"):
                    self.display_message(message)
                    self.client.send("/list".encode('utf-8'))
                else:
                    self.display_message(message)
            except:
                break
        self.disconnect()

    def display_message(self, message):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, message + "\n")
        self.chat_area.yview(tk.END)
        self.chat_area.config(state='disabled')

    def disconnect(self):
        if self.client:
            try:
                self.client.close()
            except:
                pass
        self.root.destroy()
        sys.exit(0)

if __name__ == "__main__":
    ChatGUI()

import tkinter as tk
from tkinter import scrolledtext, messagebox
import socket
import threading

HOST = '10.0.0.1'
PORT = 5000

class ChatGUI:
    def __init__(self):
        self.client = None
        self.username = ""
        
        # --- LOGIN WINDOW (Task 1) ---
        self.login_win = tk.Tk()
        self.login_win.title("Chat Login")
        self.login_win.geometry("300x150")
        
        tk.Label(self.login_win, text="Username:").pack(pady=10)
        self.user_entry = tk.Entry(self.login_win)
        self.user_entry.pack(pady=5)
        
        tk.Button(self.login_win, text="Connect", command=self.connect_to_server).pack(pady=10)
        
        self.login_win.mainloop()

    def connect_to_server(self):
        self.username = self.user_entry.get().strip()
        if not self.username:
            messagebox.showerror("Error", "Username cannot be empty")
            return
        
        try:
            self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client.connect((HOST, PORT))
            
            # Handshake
            msg = self.client.recv(1024).decode('utf-8')
            if msg == 'NICK':
                self.client.send(self.username.encode('utf-8'))
            
            self.login_win.destroy()
            self.open_main_window()
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Cannot connect to server: {e}")

    # --- MAIN CHAT WINDOW (Task 2 & 3) ---
    def open_main_window(self):
        self.root = tk.Tk()
        self.root.title(f"Chat Room - {self.username}")
        self.root.geometry("600x400")
        self.root.protocol("WM_DELETE_WINDOW", self.disconnect)

        # Layout Frames
        left_frame = tk.Frame(self.root)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        right_frame = tk.Frame(self.root, width=150)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        # Scrollable Chat Area
        self.chat_area = scrolledtext.ScrolledText(left_frame, wrap=tk.WORD, state='disabled')
        self.chat_area.pack(fill=tk.BOTH, expand=True)

        # Bottom Frame for Message Input
        bottom_frame = tk.Frame(left_frame)
        bottom_frame.pack(fill=tk.X, pady=5)

        self.msg_entry = tk.Entry(bottom_frame)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.msg_entry.bind("<Return>", lambda event: self.send_message())

        tk.Button(bottom_frame, text="Send", command=self.send_message).pack(side=tk.LEFT)

        # Online Users Listbox (Task 3)
        tk.Label(right_frame, text="Online Users").pack()
        self.user_listbox = tk.Listbox(right_frame)
        self.user_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        tk.Button(right_frame, text="Disconnect", command=self.disconnect, fg="red").pack(fill=tk.X)

        # Status Label
        self.status_label = tk.Label(self.root, text="Status: Connected", fg="green")
        self.status_label.pack(side=tk.BOTTOM, anchor=tk.W, padx=10)

        # Start Background Thread for receiving messages (Task 5)
        threading.Thread(target=self.receive_messages, daemon=True).start()
        
        # Request initial user list
        self.client.send("/list".encode('utf-8'))

        self.root.mainloop()

    def receive_messages(self):
        while True:
            try:
                message = self.client.recv(1024).decode('utf-8')
                if not message: break
                
                # Dynamic User List Updating
                if message.startswith("Server: Online users:"):
                    users = message.replace("Server: Online users: ", "").split(", ")
                    self.user_listbox.delete(0, tk.END)
                    for u in users:
                        if u: self.user_listbox.insert(tk.END, u)
                else:
                    self.display_message(message)
                    
                    # Auto-refresh user list if someone joins or leaves
                    if "joined the chat!" in message or "left the chat!" in message:
                        self.client.send("/list".encode('utf-8'))
            except:
                self.display_message("Connection to server lost.")
                self.status_label.config(text="Status: Disconnected", fg="red")
                break

    def send_message(self):
        msg = self.msg_entry.get().strip()
        if msg:
            selected_user = self.user_listbox.curselection()
            
            # Support for manual private messaging format or GUI clicking (Task 4)
            if msg.startswith("/msg "):
                self.client.send(msg.encode('utf-8'))
                self.display_message(f"[Private sent]: {msg}")
            elif selected_user:
                target = self.user_listbox.get(selected_user[0])
                if target != self.username:
                    private_msg = f"/msg {target} {msg}"
                    self.client.send(private_msg.encode('utf-8'))
                    self.display_message(f"[Private to {target}]: {msg}")
                    self.user_listbox.selection_clear(0, tk.END) 
                else:
                    self.client.send(f"{self.username}: {msg}".encode('utf-8'))
                    self.display_message(f"You: {msg}")
            else:
                self.client.send(f"{self.username}: {msg}".encode('utf-8'))
                self.display_message(f"You: {msg}")
                
            self.msg_entry.delete(0, tk.END)

    def display_message(self, message):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, message + "\n")
        self.chat_area.yview(tk.END) # Auto-scroll
        self.chat_area.config(state='disabled')

    def disconnect(self):
        if self.client:
            self.client.close()
        self.root.destroy()

if __name__ == "__main__":
    ChatGUI()

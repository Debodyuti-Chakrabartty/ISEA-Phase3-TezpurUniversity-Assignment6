# GUI-Based Multi-Client Chat Application Using TCP

## Objective
To convert a terminal-based TCP chat application into a graphical desktop application. This project introduces GUI programming, event-driven programming, and multithreading while reusing an existing server architecture.

## Software Requirements
* Python 3
* Tkinter (Python GUI Library)
* Mininet (Network Emulator)
* Wireshark (Network Protocol Analyzer)
* Linux/Ubuntu Environment

## Network Topology
The application is deployed on a Mininet virtual network using a `single,5` topology:
* **h1:** Chat Server (IP: 10.0.0.1)
* **h2:** Client A
* **h3:** Client B
* **h4:** Client C
* **h5:** Client D

## Execution Steps
1. Launch Mininet with the specified topology: `sudo mn --topo single,5`
2. Open terminal windows for the server and clients: `xterm h1 h2 h3`
3. In the `h1` terminal, start the server: `python3 server.py`
4. In the `h2` and `h3` terminals, launch the graphical clients: `python3 client_gui.py`
5. Enter a username in the GUI prompt and click "Connect" to join the chat room.

## Sample Screenshots
*Please view the repository files to see the attached screenshots demonstrating:*
* GUI Login Window
* Main Chat Interface & Successful Connection
* Broadcast Messaging
* Private Messaging (via User List Selection)
* User Joining/Leaving Notifications
* Wireshark TCP Packet Captures (Connection, PSH/ACK, Disconnect)

## Brief Description of the Implementation
This project utilizes a centralized Client-Server architecture. The backend uses Python socket programming over TCP port 5000. The frontend is built using Tkinter, featuring a scrollable chat area, an active user listbox, and a message entry field. 

To maintain a responsive User Interface, the client script employs multithreading: the main thread handles GUI events (clicks, typing), while a background daemon thread continuously listens for incoming TCP socket messages. The server handles conditional routing to support both broadcast and private messaging without blocking.

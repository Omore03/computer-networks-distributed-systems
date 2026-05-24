'''
This module defines the behaviour of a client in your Chat Application
'''
import sys
import socket
import threading
from threading import Thread
from dataclasses import dataclass
import argparse
import util

@dataclass
class Client:
    '''
    This is the main Client Class. 
    Write your code inside this class. 
    In the start() function, you will read user-input and act accordingly.
    receive_handler() function is running another thread and you have to listen 
    for incoming messages in this function.
    '''
    name: str
    server_addr: str
    server_port: int
    sock: socket.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def __post_init__(self):
        
        self.sock.settimeout(None)

    def start(self):
        ''' Main loop: Sends join request and waits for user input. '''
        # connect to the server
        self.sock.connect((self.server_addr, self.server_port))
        # send join request to the server
        self.sock.sendall(f"join {self.name}\n".encode())
        
        # start a new thread to handle incomming msgs
        threading.Thread(target=self.receive_handler, daemon=True).start()

        # main loop to process user input
        while True:
            user_input = input().strip()
            if user_input:
                self.process_input(user_input)

    def receive_handler(self):
        ''' Listens for messages from the server. '''
        while True:
            try:
                # receive message from the server
                msg = self.sock.recv(10000).decode().strip()
                if not msg:
                    break

                # handle different types of messages from the server
                if msg == "err_server_full":
                    print("disconnected: server full")  # Print error if server is full
                    self.sock.close()
                    sys.exit()

                if msg == "err_username_unavailable":
                    print("disconnected: username not available")
                    self.sock.close()
                    sys.exit()

                if msg == "err_unknown_message":
                    print("disconnected: server received an unknown command")
                    self.sock.close()
                    exit()
                
                if msg.startswith("file"):
                    # file message
                    parts = msg.split(" ", 3)  # extract sender, filename, and content correctly
                    sender = parts[1]
                    file_name = parts[2]
                
                    new_file_name = f"{self.name}_{file_name}" # new file ka naam would be like f_ammar_text1 

                    file_content = ' '.join(parts[3:])  # extract file content

                    # # extracting file content
                    # file = open(file_name, "r")
                    # content = file.read()
                    # file.close()

                    with open(new_file_name, "w") as f:
                        f.write(file_content)

                    print(f"file: {sender}: {file_name}")  

                else:
                    # handle other messages normally
                    print(msg)  

            except Exception:
                break





    def process_input(self, user_input):
        ''' Processes user commands and sends them to the server. '''

        parts = user_input.split()

        command = parts[0]

        if command == "list":
            # send list command to the server
            self.sock.sendall("list\n".encode())

        elif command == "msg":
            # snd message command to the server
            self.sock.sendall(f"{user_input}\n".encode())

        elif command == "file":
            if len(parts) < 3:
                print("incorrect user input format")
                return
            file_name = parts[-1]
            try:
                # read file content and send it to the server
                with open(file_name, "rb") as f:
                    file_data = f.read()
                
                #print("abt to send file data")
                self.sock.sendall(f"{user_input} ".encode() + file_data)  # send command first

            except FileNotFoundError:
                print("File not found!")

        elif command == "quit":
            # handle quit command
            print("quitting")
            try:
                self.sock.sendall("disconnect\n".encode())
            except OSError:
                pass
            self.sock.close()
            sys.exit()

        else:
            print("incorrect user input format")













# Do not change this part of code
if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Chat Application Client")
    parser.add_argument(
        "-u", "--user",
        required=True,
        type=str,
        help="The username of the Client"
    )
    parser.add_argument(
        "-p", "--port",
        type=int,
        default=15000,
        help="The server port, defaults to 15000"
    )
    parser.add_argument(
        "-a", "--address",
        type=str,
        default="localhost",
        help="The server IP or hostname, defaults to localhost"
    )

    args = parser.parse_args()
    USER_NAME = args.user
    PORT = args.port
    DEST = args.address

    # Create a Client instance
    S = Client(USER_NAME, DEST, PORT)
    try:
        # Start receiving Messages
        T = Thread(target=S.receive_handler)
        T.daemon = True
        T.start()
        # Start Client
        S.start()
    except (KeyboardInterrupt, SystemExit):
        print("Exception occurred. Exiting...")
        sys.exit()

'''
This module defines the behaviour of server in your Chat Application
'''
import sys
import socket
import threading
from dataclasses import dataclass
import argparse
import util

@dataclass
class Server:
    '''
    This is the main Server Class. It manages client connections and message routing.
    '''
    server_addr: str
    server_port: int
    sock: socket.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def __post_init__(self):
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.settimeout(None)
        self.sock.bind((self.server_addr, self.server_port))
        self.clients = {} # to store connected clients {username: socket}

    def start(self):
        '''
        Main loop: Continuously listens for new clients and processes messages.
        '''
        # start listening for incoming connections
        self.sock.listen(util.MAX_NUM_CLIENTS)
        
        while True:
            try:
                # accept a new client connection
                client_socket, client_addr = self.sock.accept()
                # handle the client connection in a new thread
                threading.Thread(target=self.handle_client, args=(client_socket,)).start()
            except Exception as e:
                print(f"Error accepting connection: {e}")

    def handle_client(self, client_socket):
        try:
            # receive join request from the client
            join_req = client_socket.recv(1024).decode().strip()
            parts = join_req.split()

            # validate join request format
            if len(parts) != 2 or parts[0] != "join":
                client_socket.sendall("err_unknown_message\n".encode())
                client_socket.close()
                return
            
            username = parts[1]

            # check if the server is full
            if len(self.clients) >= util.MAX_NUM_CLIENTS:
                client_socket.sendall("err_server_full\n".encode())
                client_socket.close()
                print("disconnected: server full")
                return
            
            # check if the username is already taken
            if username in self.clients:
                client_socket.sendall("err_username_unavailable\n".encode())
                client_socket.close()
                print("disconnected: username not available")
                return
            
            # add the client to clients dictionary
            self.clients[username] = client_socket
            print(f"join: {username}")

            # continuously receive and process messages from the client
            while True:
                msg = client_socket.recv(10000).decode().strip()
                if not msg:
                    break
                self.process_message(username, msg, client_socket)

        except Exception:
            pass
        finally:
            # Rrmove the client from the clients dictionary on disconnection
            if username in self.clients and self.clients[username] == client_socket:
                self.remove_client(username, client_socket)



    # processign the msgs
    def process_message(self, username, msg, client_socket):
        parts = msg.split()
        cmd = parts[0]
        
        if cmd == "list":
            # send the list of connected users to the client
            user_list = " ".join(sorted(self.clients.keys()))
            self.clients[username].sendall(f"list: {user_list}\n".encode())
            print(f"request_users_list: {username}")

        elif cmd == "msg":
            # send a message to specified recipients
            recipient_count = int(parts[1])
            recipients = parts[2:2+recipient_count]
            message_body = " ".join(parts[2+recipient_count:])
            msg_logged = False  # Ensure we only log msg once

            for recipient in recipients:
                if recipient in self.clients:
                    try:
                        self.clients[recipient].sendall(f"msg: {username}: {message_body}\n".encode())
                        if not msg_logged:
                            print(f"msg: {username}")  
                            msg_logged = True
                    except Exception as e:
                        print(f"Error sending message to {recipient}: {e}")
                else:
                    print(f"msg: {username} to non-existent user {recipient}")

        elif cmd == "file":
            # send a file to specified recipients
            try:
                recipient_count = int(parts[1])  # extract recipient count
                recipients = parts[2:2+recipient_count]  # extract recipient list
                file_name = parts[2+recipient_count].strip()  # extract file name
                file_data = " ".join(parts[3+recipient_count:])
                print(f"file: {username}")  # correct logging before receiving file data

                # receive file content from sender
                #file_data = client_socket.recv(4096).decode()

                # forward the file to each recipient
                for recipient in recipients:
                    if recipient in self.clients:
                        self.clients[recipient].sendall(f"file: {username} {file_name} {file_data} ".encode())
                        #self.clients[recipient].sendall(file_data.encode())  # send file content
                    else:
                        print(f"file: {username} to non-existent user {recipient}")

            except Exception as e:
                print(f"Error processing file transfer from {username}: {e}")

        elif cmd == "disconnect":
            # remove the client from the server
            self.remove_client(username, self.clients[username])

        else:
            # unknown command ke case me you remove the client and print respective err, lekin manual said this wont be tested so im confusion
            print(f"disconnected: {username} sent an unknown command")
            self.clients[username].sendall("err_unknown_message\n".encode())  
            self.remove_client(username, self.clients[username])  



    def remove_client(self, username, client_socket):
        # remove the client from the clients dictionary and close the socket
        if username in self.clients:
            del self.clients[username]
            print(f"disconnected: {username}")

        client_socket.close()

        

# Do not change this part of code
if __name__ == "__main__":
    # Parse command line arguments for server address and port
    parser = argparse.ArgumentParser(description="Chat Application Server")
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
    PORT = args.port
    DEST = args.address

    # Create and start the server
    SERVER = Server(DEST, PORT)
    try:
        SERVER.start()
    except (KeyboardInterrupt, SystemExit):
        print("Exception occurred. Exiting...")
        sys.exit()

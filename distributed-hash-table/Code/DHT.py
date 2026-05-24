import socket
import threading
import time
import os
import hashlib

class Node:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.M = 16
        self.N = 2 ** self.M
        self.key = self.hasher(host + str(port))

        self.files = set()
        self.backup_files = set()
        os.makedirs(f"{host}_{port}", exist_ok=True)

        self._replicated = {}

        self.successor = (host, port)
        self.successor_key = self.key
        self.predecessor = (host, port)
        self.predecessor_key = self.key
        self.second_successor = (host, port)
        self.second_successor_key = self.key

        self.ring_lock = threading.Lock()
        self.stop = False
        self.failure_count = 0

        threading.Thread(target=self.listener, daemon=True).start()
        threading.Thread(target=self.BING_successor, daemon=True).start()

    def hasher(self, k: str) -> int:
        return int(hashlib.md5(k.encode()).hexdigest(), 16) % self.N

    def listener(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.host, self.port))
        srv.listen(10)
        srv.settimeout(1)
        while not self.stop:
            try:
                client, _ = srv.accept()
                threading.Thread(target=self.handle_connection, args=(client,), daemon=True).start()
            except socket.timeout:
                continue
            except OSError:
                break
        srv.close()

    def handle_connection(self, client):
        try:
            data = client.recv(1024).decode().strip()
            if not data:
                return
            parts = data.split()
            cmd = parts[0]

            if cmd == "BING":
                client.send(b"CHILLING")

            elif cmd == "LOOKUP":
                h = int(parts[1])
                s = self.find_successor(h)
                client.send(f"{s[0]} {s[1]}".encode())

            elif cmd == "GET_PREDECESSOR":
                client.send(f"{self.predecessor[0]} {self.predecessor[1]}".encode())

            elif cmd == "GET_SUCCESSOR":
                client.send(f"{self.successor[0]} {self.successor[1]}".encode())

            elif cmd == "SET_PREDECESSOR":
                nh, np = parts[1], int(parts[2])
                with self.ring_lock:
                    self.predecessor = (nh, np)
                    self.predecessor_key = self.hasher(nh + str(np))
                client.send(b"OKSIR")

            elif cmd == "SET_SUCCESSOR":
                nh, np = parts[1], int(parts[2])
                with self.ring_lock:
                    old_succ = self.successor
                    self.successor = (nh, np)
                    self.successor_key = self.hasher(nh + str(np))
                client.send(b"OKSIR")

            elif cmd == "REMOVE_BACKUP":
                fname = parts[1]
                path = f"{self.host}_{self.port}/{fname}"
                with self.ring_lock:
                    if fname in self.backup_files:
                        self.backup_files.discard(fname)
                        try:
                            os.remove(path)
                        except OSError:
                            pass
                        if fname in self._replicated:
                            self._replicated[fname].discard((client.getpeername()))
                            if not self._replicated[fname]:
                                del self._replicated[fname]

                client.send(b"OKSIR")

            elif cmd == "PUT":

                # print(f"[PUT] Received primary file {fname} at {self.port}")

                client.send(b"OKSIR")
                fname = parts[1]
                path = f"{self.host}_{self.port}/{fname}"
                self.recieve_file(client, path)
                print(f"[PUT] Received primary file {fname} at {self.port}")
                with self.ring_lock:
                    self.files.add(fname)
                try:
                    backup_holder = self.find_successor(self.hasher(f))
                    self.send_cmd(backup_holder, f"REMOVE_BACKUP {f}")
                except:
                    pass
                self.replicate_to(self.successor, fname)
                client.send(b"OKSIR")

            elif cmd == "GET":
                fname = parts[1]
                if fname in self.files or fname in self.backup_files:
                    self.send_file(client, f"{self.host}_{self.port}/{fname}")

            elif cmd == "BACKUP":
                client.send(b"OKSIR")
                fname = parts[1]
                path = f"{self.host}_{self.port}/{fname}"
                self.recieve_file(client, path)
                with self.ring_lock:
                    self.backup_files.add(fname)
                client.send(b"OKSIR")

            elif cmd == "TRANSFER_FILES":
                low, high = int(parts[1]), int(parts[2])
                to_send = []
                with self.ring_lock:
                    for f in list(self.files):
                        hsh = self.hasher(f)
                        if self.in_range(hsh, low, high):
                            to_send.append(f)
                for f in to_send:
                    client.send(f"{f}\n".encode())
                    client.recv(1024)
                    self.send_file(client, f"{self.host}_{self.port}/{f}")
                    time.sleep(0.2)  # ensure recipient receives completely
                    with self.ring_lock:
                        self.files.remove(f)
                    try:
                        os.remove(f"{self.host}_{self.port}/{f}")
                    except FileNotFoundError:
                        pass

                client.send(b"DONE\n")
            
            elif cmd == "CHECK_BACKUP":
                fname = parts[1]
                if fname in self.backup_files:
                    client.send(b"EXISTS")
                else:
                    client.send(b"MISSING")


        except Exception:
            pass
        finally:
            client.close()

    def BING_successor(self):
        while not self.stop:
            time.sleep(0.5)
            alive = False
            with self.ring_lock:
                succ = self.successor
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(1)
                s.connect(succ)
                s.send(b"BING")
                if s.recv(1024) == b"CHILLING":
                    alive = True
                s.close()
            except:
                alive = False

            if alive:
                self.failure_count = 0
                try:
                    ss = self.get_successor(*succ)
                    if ss != self.successor and ss != (self.host, self.port):
                        with self.ring_lock:
                            self.second_successor, self.second_successor_key = ss, self.hasher(ss[0] + str(ss[1]))
                except:
                    pass
            else:
                self.failure_count += 1

            if self.failure_count >= 3:
                with self.ring_lock:
                    old_succ = self.successor
                    new_succ = self.second_successor
                    self.successor, self.successor_key = new_succ, self.second_successor_key
                try:
                    self.send_cmd(self.successor, f"SET_PREDECESSOR {self.host} {self.port}")
                except:
                    pass
                try:
                    self.send_cmd(self.predecessor, f"SET_SUCCESSOR {self.host} {self.port}")
                except:
                    pass
                for f in list(self.files):
                    try:
                        backup_holder = self.find_successor(self.hasher(f))
                        self.send_cmd(backup_holder, f"REMOVE_BACKUP {f}")
                    except:
                        pass
                    self.replicate_to(self.successor, f)
                self.failure_count = 0
                time.sleep(1)

    def join(self, join_addr):
        if not join_addr:
            return
        x_host, x_port = join_addr
        self.successor = self.loOKup(self.key, x_host, x_port)
        self.successor_key = self.hasher(self.successor[0] + str(self.successor[1]))
        old_pred = self.get_predecessor(*self.successor)
        old_pred_key = self.hasher(old_pred[0] + str(old_pred[1]))

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(self.successor)
            s.send(f"TRANSFER_FILES {old_pred_key} {self.key}".encode())
            while True:
                buf = ""
                while not buf.endswith("\n"):
                    ch = s.recv(1).decode()
                    if not ch:
                        return
                    buf += ch
                name = buf.strip()
                if name == "DONE":
                    break
                s.send(b"OKSIR")
                self.recieve_file(s, f"{self.host}_{self.port}/{name}")
                time.sleep(0.2)  # allow write to finish
                
                with self.ring_lock:
                    self.files.add(name)
                    try:
                        backup_holder = self.find_successor(self.hasher(name))
                        self.send_cmd(backup_holder, f"REMOVE_BACKUP {name}")
                    except:
                        pass
                
                

        with self.ring_lock:
            self.send_cmd(self.successor, f"SET_PREDECESSOR {self.host} {self.port}")
            self.send_cmd(old_pred, f"SET_SUCCESSOR {self.host} {self.port}")
            self.predecessor, self.predecessor_key = old_pred, old_pred_key
            ss = self.get_successor(*self.successor)
            self.second_successor, self.second_successor_key = ss, self.hasher(ss[0] + str(ss[1]))

    def put(self, fname):
        tgt = self.find_successor(self.hasher(fname))
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(tgt)
            s.send(f"PUT {fname}".encode())
            s.recv(1024)
            self.send_file(s, fname)
            s.recv(1024)

    def get(self, fname):
        tgt = self.find_successor(self.hasher(fname))
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(tgt)
            s.send(f"GET {fname}".encode())
            os.makedirs("test", exist_ok=True)
            out = f"test/{fname}"

            if os.path.exists(out):
                os.remove(out)

            try:
                self.recieve_file(s, out)
                return out
            except:
                return None

    def leave(self):
        # transfer each primary file to its correct responsible node
        transfer_list = list(self.files)  # snapshot before iteration
        for f in transfer_list:
            try:
                target = self.find_successor(self.hasher(f))
                if target == (self.host, self.port):
                    continue  # dont send to self

                print(f"[LEAVE] Sending {f} to {target}")
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.connect(target)
                    s.send(f"PUT {f}".encode())
                    s.recv(1024)
                    self.send_file(s, f"{self.host}_{self.port}/{f}")
                    s.recv(1024)

                time.sleep(0.05) 
                os.remove(f"{self.host}_{self.port}/{f}")
            except Exception as e:
                print(f"[LEAVE] Failed to transfer {f}: {e}")
            finally:
                with self.ring_lock:
                    self.files.discard(f)
                    if f in self.backup_files:
                        self.backup_files.discard(f)
                    if f in self._replicated:
                        del self._replicated[f]

        # inform neighbors to update ring pointers
        with self.ring_lock:
            try:
                self.send_cmd(self.predecessor, f"SET_SUCCESSOR {self.successor[0]} {self.successor[1]}")
            except:
                pass
            try:
                self.send_cmd(self.successor, f"SET_PREDECESSOR {self.predecessor[0]} {self.predecessor[1]}")
            except:
                pass

        # remove backup files for primaries that were moved
        for f in transfer_list:
            try:
                backup_holder = self.find_successor(self.hasher(f))
                self.send_cmd(backup_holder, f"REMOVE_BACKUP {f}")


            except:
                pass

        # stop listener and BING threads
        self.stop = True






    def send_file(self, soc, path):
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(0)
            soc.send(str(size).encode())
            soc.recv(1024)
            sent = 0
            while sent < size:
                chunk = f.read(1024)
                soc.send(chunk)
                sent += len(chunk)

    def recieve_file(self, soc, path):
        total = int(soc.recv(1024).decode())
        soc.send(b"OKSIR")
        recvd = 0
        with open(path, "wb") as f:
            while recvd < total:
                chunk = soc.recv(1024)
                if not chunk:
                    break
                f.write(chunk)
                recvd += len(chunk)

    def send_cmd(self, addr, cmd):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(addr)
            s.send(cmd.encode())
            s.recv(1024)

    def replicate_to(self, addr, fname):
        #never replicate twice to same addr
        seen = self._replicated.setdefault(fname, set())
        if addr in seen:
            return

        try:
            # check if backup already exists
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as check_sock:
                check_sock.connect(addr)
                check_sock.send(f"CHECK_BACKUP {fname}".encode())
                result = check_sock.recv(1024).decode()
                if "EXISTS" in result:
                    return
                    # skip sending backup again
        except:
            pass

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect(addr)
            s.send(f"BACKUP {fname}".encode())
            s.recv(1024)
            self.send_file(s, f"{self.host}_{self.port}/{fname}")
            s.recv(1024)
            time.sleep(0.05)
        seen.add(addr)

        


    def find_successor(self, k):
        if (self.host, self.port) == self.successor:
            return self.successor
        if self.in_range(k, self.key, self.successor_key):
            return self.successor
        return self.loOKup(k, *self.successor)

    def loOKup(self, k, h, p):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((h, p))
            s.send(f"LOOKUP {k}".encode())
            r = s.recv(1024).decode().split()
            return (r[0], int(r[1]))

    def get_predecessor(self, h, p):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((h, p))
            s.send(b"GET_PREDECESSOR")
            r = s.recv(1024).decode().split()
            return (r[0], int(r[1]))

    def get_successor(self, h, p):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            s.connect((h, p))
            s.send(b"GET_SUCCESSOR")
            r = s.recv(1024).decode().split()
            return (r[0], int(r[1]))

    def in_range(self, x, a, b):
        if a < b:
            return a < x <= b
        return x > a or x <= b

    def kill(self):
        self.stop = True
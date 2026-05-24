from router import Router
from packet import Packet
from json import dumps, loads

INFINITY = 16

class DVrouter(Router):
    def __init__(self, addr, heartbeat_time):
        Router.__init__(self, addr)
        self.heartbeat_time = heartbeat_time
        self.last_broadcast_time = 0

        self.neighbors = {}               # port: (neighbor_addr, cost)
        self.routes = {}                  # dest: port
        self.distance_vec = {addr: (0, None)}       # dest: (cost, next_hop)
        self.neighbor_vectors = {}        # neighbor_addr: {dest: cost}

        self.known_routers = set()        # neighbors who send routing packets
        self.unknown_neighbors = set()    # everyone seen in handle_new_link

    def handle_new_link(self, port, endpoint, cost):
        self.neighbors[port] = (endpoint, cost)
        self.unknown_neighbors.add(endpoint)
        self.neighbor_vectors.setdefault(endpoint, {}) 

        self.update_distance_vector()
        self.broadcast_distance_vec()

    def handle_remove_link(self, port):
        if port not in self.neighbors:
            return

        neighbor, _ = self.neighbors.pop(port)   # we pop instead of del to completely remove the port
        self.unknown_neighbors.discard(neighbor)  # discard in case it was added in handle_new_link
        self.known_routers.discard(neighbor)
        self.neighbor_vectors.pop(neighbor, None)

        for dest in list(self.distance_vec.keys()):
            if self.distance_vec[dest][1] == neighbor:  #
                self.distance_vec[dest] = (INFINITY, None)
                self.routes.pop(dest, None)

        self.update_distance_vector()
        self.broadcast_distance_vec()

    def handle_time(self, time_milli_seconds):
        if time_milli_seconds - self.last_broadcast_time >= self.heartbeat_time:
            self.broadcast_distance_vec()
            self.last_broadcast_time = time_milli_seconds

    def handle_packet(self, port, packet):
        if packet.kind == Packet.ROUTING:
            sender = packet.srcAddr
            self.known_routers.add(sender)
            self.unknown_neighbors.discard(sender)
            self.neighbor_vectors[sender] = loads(packet.content)

            updated = self.update_distance_vector()
            if updated:
                self.broadcast_distance_vec()

        elif packet.kind == Packet.TRACEROUTE:
            dest = packet.dstAddr
            if dest in self.routes:
                self.send(self.routes[dest], packet)

    def update_distance_vector(self):
        changed = False
        new_vec = {}
        new_routes = {}

        all_dests = set(self.distance_vec.keys())
        for vec in self.neighbor_vectors.values():
            all_dests.update(vec.keys())   #update all destinations
        all_dests.update(self.unknown_neighbors)

        for dest in sorted(all_dests):
            if dest == self.addr:
                new_vec[dest] = (0, None)
                continue

            # treat unknown but connected neighbor as a direct endpoint (client)
            if dest in self.unknown_neighbors:
                port = self._get_port_to_neighbor(dest)
                if port is not None:
                    cost = self.neighbors[port][1]
                    new_vec[dest] = (cost, dest)
                    new_routes[dest] = port
                continue

            # bellman-ford logic lagani hai aaaaaaa
            min_cost = INFINITY
            next_hop = None

            for port, (neighbor, link_cost) in self.neighbors.items():
                neighbor_vec = self.neighbor_vectors.get(neighbor, {})  
                neighbor_cost = neighbor_vec.get(dest, INFINITY)

                total_cost = link_cost + neighbor_cost
                if total_cost < min_cost:
                    min_cost = total_cost
                    next_hop = neighbor

            new_vec[dest] = (min_cost, next_hop)
            if next_hop:
                next_port = self._get_port_to_neighbor(next_hop)
                if next_port is not None:
                    new_routes[dest] = next_port

        self.routes = new_routes

        if new_vec != self.distance_vec:
            self.distance_vec = new_vec
            changed = True

        return changed

    def broadcast_distance_vec(self):
        for port, (neighbor, _) in self.neighbors.items():
            payload = {}
            for dst, (cost, next_hop) in self.distance_vec.items():
                if next_hop == neighbor:
                    payload[dst] = INFINITY
                else:
                    payload[dst] = cost

            pkt = Packet(Packet.ROUTING, self.addr, neighbor, dumps(payload))
            self.send(port, pkt)

    def _get_port_to_neighbor(self, neighbor):
        for port, (addr, _) in self.neighbors.items():
            if addr == neighbor:
                return port
        return None

    def debug_string(self):
        lines = []
        for dst, (cost, nh) in sorted(self.distance_vec.items()):
            lines.append(f"{dst}: cost={cost}, via={nh}")
        return " | ".join(lines)

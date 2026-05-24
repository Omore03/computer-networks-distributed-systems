# Computer Networks and Distributed Systems

## Overview

This repository collects three Python networking projects: a socket-based chat application, a routing protocol simulator, and a distributed hash table. Together, they show practical work with network protocols, concurrent socket communication, routing logic, distributed membership, file placement, and automated validation.

## Why This Project Matters

Networked software depends on reliable communication, protocol design, and failure handling. These projects move from client/server messaging to routing decisions and then to distributed storage behavior, providing a compact but meaningful systems portfolio.

## Key Features

- Implemented a threaded client/server chat application with user messaging, connection handling, and file-sharing tests.
- Implemented Distance Vector and Link State routing components for simulated network topologies.
- Built a socket-based DHT node with successor/predecessor tracking, join/leave behavior, file lookup, replication, and failure handling.
- Included test harnesses, JSON topology examples, Docker configuration, and code-quality tooling.

## Tech Stack

- Python
- TCP sockets and threading
- Docker and Docker Compose
- `networkx`, `dijkstar`, `tabulate`, `colorlog`
- `radon`, `pylint`

## Repository Structure

```text
chat-app/                  Socket-based chat application and tests
routing-simulator/          Distance Vector and Link State routing simulator
distributed-hash-table/     DHT node implementation and checker scripts
docs/                       Architecture and setup notes
reports/                    Original manuals, if retained
```

## Setup Instructions

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r docs/requirements-all.txt
```

Each module also keeps its original local dependency file where one existed.

## Usage

Chat app:

```bash
cd chat-app/Code
python TestChatApp.py
```

Routing simulator:

```bash
cd routing-simulator/Code
python runAll.py
python network.py test1.json DV
python network.py test1.json LS
```

Distributed hash table:

```bash
cd distributed-hash-table/Code
python check.py 10000
python run_multiple_tests.py 10000 11000 12000
```

## Screenshots / Demo

No screenshots were detected in the local source. Terminal screenshots or short demo recordings can be added later.

## Engineering Decisions

- Used Python sockets to expose the details of protocol handling directly instead of hiding them behind a web framework.
- Kept test harnesses close to each module so behavior can be validated independently.
- Preserved Docker files where present to support reproducible execution environments.
- Grouped related networking projects into one repository to show progression across networked systems concepts.

## Challenges

- Coordinating multiple clients/nodes while avoiding blocking socket behavior.
- Maintaining routing state and validating convergence across simulated topologies.
- Handling DHT membership changes, file redistribution, backup placement, and failure scenarios.

## Limitations

- These projects are educational systems implementations, not production networking services.
- Authentication, encryption, monitoring, and hardened persistence are not included.
- Some original assignment/manual files may require review before public redistribution.

## Future Improvements

- Add protocol diagrams and terminal demos.
- Add CI that runs module-level tests.
- Add structured logging and clearer configuration files.
- Expand DHT fault-injection tests.

## License

MIT License.

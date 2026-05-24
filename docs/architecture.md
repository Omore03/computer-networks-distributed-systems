# Architecture Notes

## Chat App

The chat app uses a TCP server, threaded client handling, and client-side receive loops. The test harness validates single-client behavior, multi-client message routing, file-sharing behavior, and error handling.

## Routing Simulator

The routing module separates router behavior from the simulated network. `DVrouter.py` models distance-vector routing state and updates. `LSrouter.py` models link-state propagation and route calculation. JSON topology files provide repeatable scenarios.

## Distributed Hash Table

The DHT module models nodes with hashed identifiers, successor/predecessor pointers, file ownership, backup placement, join/leave behavior, and failure recovery checks. Communication is socket-based so membership and file operations are explicit.

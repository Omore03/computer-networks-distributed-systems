[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/0iqCIrZJ)
# Distributed Hash Table (DHT) Test Suite

## Overview

This repository tests the correctness and robustness of a Distributed Hash Table (DHT) implementation. It uses a scoring system to evaluate the functionality of DHT nodes, including file storage, backup mechanisms, fault tolerance, and network restructuring upon node addition or removal.

The repository consists of:

- **`check.py`**: A comprehensive test suite for individual DHT node tests.
- **`run_multiple_tests.py`**: Facilitates concurrent testing of multiple DHT nodes and calculates average scores.

---

## Key Updates and Reasoning

### 1. Listener Function Enhancement

**Changes in the Listener Function**:

- The `listener` method in the `Node` class was updated to use a **context manager** (`with` statement) for managing sockets. This ensures that the socket is automatically closed when the listener stops.
- The `srv_socket.settimeout(1)` call ensures the socket periodically checks the `self.stop` condition without blocking indefinitely.

**Benefits**:

- Prevents resource leakage by ensuring sockets are properly closed after use.
- Improves responsiveness, as the timeout allows periodic checks for the `self.stop` condition, ensuring the listener shuts down gracefully.
- 

## Core Functionality of `check.py`

### Features:

- **Node Initialization**: Tests if a single node can initialize properly as both its own successor and predecessor.
- **Join Operations**: Verifies the correctness of node joining logic for single, double, and general multi-node scenarios.
- **File Storage and Backup**:
  - Ensures files are stored only on their **designated node** (based on hashing) and one **backup node**.
  - Validates that no duplicates exist in the network.
  - Verifies file integrity using checksum matching.
- **File Rehashing**: Ensures proper file redistribution when new nodes join the network.
- **Node Leave**: Checks that the network remains consistent when a node leaves.
- **Failure Tolerance**:
  - Simulates abrupt node failures.
  - Verifies that backups are correctly utilized to recover lost files.

### Grading System:

| Test Case                | Points       |
| ------------------------ | ------------ |
| Node Initialization      | 1            |
| Join Operation           | 9            |
| File `Put` and `Get` | 10           |
| File Rehashing           | 5            |
| Leave Operation          | 5            |
| Failure Tolerance        | 10           |
| **Total**          | **40** |

**File Placement Rules**:

- Each file must exist only on its **designated node** and **one backup node**.
- Any additional copies result in a score deduction.
- File contents must match the original (verified via checksum).

---

## Running Tests

### 1. Individual Tests with `check.py`

To test the DHT on a single port:

```bash
python3 check.py <port>
```

**Example**:

```bash
python3 check.py 10000
```

This runs the test suite for a DHT node starting at port `10000`.

**Output**:

- Displays detailed test results, including success and error messages.
- Final score out of 40 is displayed at the end.

---

### 2. Concurrent Tests with `run_multiple_tests.py`

To run tests on multiple ports concurrently:

```bash
python3 run_multiple_tests.py <port1> <port2> <port3> ...
```

**Parameters**:

- `<port1>, <port2>, ...`: Ports to start nodes for concurrent testing.

**Example**:

```bash
python3 run_multiple_tests.py 10000 11000 12000

python3 run_multiple_tests.py # this will run on default ports

```

**How It Works**:

- Uses Python’s `concurrent.futures` module to run `check.py` on multiple ports concurrently.
- Captures the score for each test run and calculates the average score across all ports.

**Output**:

- Individual scores for each port are displayed in the terminal.
- The average score across all tested ports is calculated and shown at the end.

---

## Object-Oriented Programming (OOP) in `check.py`

### Why OOP?

- **Modularity**:
  - Each test case is encapsulated as a method within the `DHTTestSuite` class.
  - This allows for easier maintenance and debugging.
- **Reusability**:
  - The `Node` class and test logic can be extended or reused in other projects.
- **Encapsulation**:
  - Important variables (e.g., `nodes`, `file_checksums`) are encapsulated within the `DHTTestSuite` class, reducing global dependencies.
- **Readability**:
  - Clear separation of test setup, execution, and verification logic improves readability and maintainability.

---

## Example Workflow

1. **Prepare Environment**:

   - Clean up any leftover test files or directories:
     ```bash
     rm -rf localhost_* dummy* output*
     ```
2. **Run a Single Test**:

   - Use `check.py` to test a specific port:
     ```bash
     python3 check.py 10000
     ```
3. **Run Concurrent Tests**:

   - Use `run_multiple_tests.py` to test multiple ports:
     ```bash
     python3 run_multiple_tests.py 10000 11000 12000
     ```
4. **Analyze Results**:

   - Check the terminal output for detailed results and scores.
   - Debug any failing tests based on the error messages.

---

## Troubleshooting

- **"Address Already in Use" Errors**:

  - Ensure sockets are properly closed using the `listener` function
- **Unexpected Scores**:

  - Verify that files are being hashed and stored correctly.
  - Ensure backup logic is functioning as expected.
- **Timeouts in Concurrent Tests**:

  - Increase the timeout parameter in `run_multiple_tests.py`.

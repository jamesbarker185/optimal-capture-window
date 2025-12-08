# Testing Guide

This guide explains how to run tests and view results, including logs, for the Optimal Capture Window Service.

## Prerequisites

Ensure you have the development dependencies installed:
```bash
pip install -r requirements.txt
```
(Note: `pytest` and `httpx` are required).

## Running Tests

### 1. Run All Tests
To run all tests in the project, simply run:
```bash
pytest
```

### 2. Run Tests with Verbose Output
To see a more detailed list of passed/failed tests:
```bash
pytest -v
```

### 3. Run Specific Test File
To run only the API tests, for example:
```bash
pytest tests/test_api.py
```

### 4. Run app
```bash
uvicorn app.main:app --reload --port 8001
```

## Viewing Logs and Output

By default, `pytest` captures standard output (print statements) and log messages to keep the console clean. Here is how to see them.

### 1. View Print Statements (stdout)
If you have `print()` statements in your code and want to see them during test execution, use the `-s` flag:
```bash
pytest -s
```

### 2. View Logs
To see Python logging messages (e.g., `logging.info(...)`) during the test run, use the CLI logging flags.

To show all logs (INFO level and above) in the console as they happen:
```bash
pytest -o log_cli=true --log-cli-level=INFO
```

You can replace `INFO` with `DEBUG`, `WARNING`, `ERROR`, etc.

### 3. Combined View
To see both print statements and logs with verbose test feedback:
```bash
pytest -v -s -o log_cli=true --log-cli-level=INFO
```

## Common Issues

- **Tests failing with 404/500**: Check the test logs using the command above to see the server error message.
- **Module not found**: Ensure you are running the command from the root folder (where `app/` is located) and that your virtual environment is active.

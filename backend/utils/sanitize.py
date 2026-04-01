import ast

BLOCKED_PATTERNS = [
    "import os",
    "import sys",
    "import subprocess",
    "import socket",
    "import shutil",
    "import ctypes",
    "import pickle",
    "import multiprocessing",
    "__import__",
    "eval(",
    "exec(",
    "open(",
    "os.system",
    "os.popen",
]


def validate_generated_code(code: str) -> tuple[bool, str]:
    for pattern in BLOCKED_PATTERNS:
        if pattern in code:
            return False, f"Blocked pattern detected: {pattern}"
    try:
        ast.parse(code)
        return True, "ok"
    except SyntaxError as e:
        return False, f"Syntax error: {e}"

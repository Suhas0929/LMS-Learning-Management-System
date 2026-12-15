import ast
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List

import requests
from django.conf import settings

from . import oracle_db

logger = logging.getLogger(__name__)

BLOCKED_PYTHON_MODULES = {
    "os", "sys", "subprocess", "socket", "shutil", "pathlib", "ctypes", "importlib",
    "builtins", "__builtin__", "urllib", "http", "requests", "pickle", "marshal",
    "pty", "threading", "multiprocessing", "asyncio", "signal", "glob", "io",
}

BLOCKED_PYTHON_ATTRS = {
    "__subclasses__", "__globals__", "__builtins__", "__import__", "__code__",
    "__mro__", "__base__", "__bases__", "__class__", "mro", "system", "popen",
}

BLOCKED_PYTHON_CALLS = {"eval", "exec", "compile", "open", "__import__", "getattr", "setattr", "delattr", "globals", "locals", "vars"}

BLOCKED_JS_PATTERNS = [
    r"child_process",
    r"require\s*\(\s*['\"](net|http|https|dgram|dns|tls|vm|cluster|fs|os|path)['\"]",
    r"import\s+.*from\s+['\"](fs|os|child_process|net|http|https)['\"]",
    r"writeFile",
    r"unlinkSync",
    r"rmSync",
    r"process\.env",
    r"eval\s*\(",
]

BLOCKED_JAVA_PATTERNS = [
    r"Runtime\.getRuntime",
    r"ProcessBuilder",
    r"java\.net\.",
    r"java\.nio\.file",
    r"FileWriter",
    r"FileOutputStream",
]

BLOCKED_CPP_PATTERNS = [
    r"\bsystem\s*\(",
    r"\bpopen\s*\(",
    r"\bfork\s*\(",
    r"\bexecl",
    r"\bexecv",
    r"<\s*(unistd|windows|process)\.h\s*>",
]

BLOCKED_SQL_TABLES = [
    "LMS_USERS",
    "LMS_OTP_TOKENS",
    "LMS_OTP_CODES",
    "LMS_ADMIN_LOGS",
    "LMS_ADMIN_LOGINS",
    "LMS_ADMIN_ROLE_PERMS",
    "LMS_SETTINGS",
    "LMS_MESSAGES",
    "LMS_NOTIFICATIONS",
    "LMS_SUPPORT_REPORTS",
    "LMS_TEST_ANSWERS",
    "LMS_INTERVIEW_SESSIONS",
    "USER_",
    "ALL_",
    "DBA_",
    "V$",
    "GV$",
    "DBMS_",
    "UTL_",
    "CTX_",
]


def _check_python_ast_safe(code: str) -> str | None:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in BLOCKED_PYTHON_MODULES:
                    return f"Security guard: module '{root}' is blocked in sandbox."
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in BLOCKED_PYTHON_MODULES:
                return f"Security guard: module '{root}' is blocked in sandbox."
        elif isinstance(node, ast.Attribute):
            if node.attr in BLOCKED_PYTHON_ATTRS:
                return f"Security guard: attribute '{node.attr}' is restricted."
        elif isinstance(node, ast.Name) and node.id in BLOCKED_PYTHON_CALLS:
            return f"Security guard: builtin '{node.id}' is restricted."
    return None


def _execute_readonly_oracle_sql(code: str) -> Dict[str, str]:
    """
    Execute read-only SELECT queries in an isolated sandbox guard against Oracle DB.
    Strictly blocks comments, DML/DDL/PLSQL, system catalogs, and sensitive internal tables.
    """
    no_block_comments = re.sub(r"/\*.*?\*/", " ", code, flags=re.DOTALL)
    lines = [ln for ln in no_block_comments.splitlines() if not ln.strip().startswith("--")]
    sql_body = "\n".join(lines).strip().rstrip(";").strip()
    if not sql_body:
        return {"stdout": "", "stderr": "Enter a SQL SELECT query.", "mode": "oracle_sql_sandbox"}

    upper = sql_body.upper()
    if not (upper.startswith("SELECT ") or upper.startswith("WITH ")):
        return {
            "stdout": "",
            "stderr": "SQL Sandbox allows read-only SELECT / WITH queries only (INSERT/UPDATE/DELETE/DDL are blocked).",
            "mode": "oracle_sql_sandbox",
        }
    if ";" in sql_body:
        return {
            "stdout": "",
            "stderr": "Multiple SQL statements are not allowed in a single sandbox run.",
            "mode": "oracle_sql_sandbox",
        }
    for tbl in BLOCKED_SQL_TABLES:
        if tbl in upper:
            return {
                "stdout": "",
                "stderr": f"Security guard: access to protected table '{tbl}' is restricted in sandbox mode.",
                "mode": "oracle_sql_sandbox",
            }

    try:
        rows = oracle_db.query(f"SELECT * FROM ({sql_body}) WHERE ROWNUM <= 25")
        if not rows:
            return {"stdout": "(0 rows returned)", "stderr": "", "mode": "oracle_sql_sandbox"}
        cols = list(rows[0].keys())
        header = " | ".join(cols)
        sep = "-+-".join("-" * max(len(c), 6) for c in cols)
        body = "\n".join(" | ".join(str(r.get(c, ""))[:60] for c in cols) for r in rows)
        return {
            "stdout": f"{header}\n{sep}\n{body}",
            "stderr": "",
            "mode": "oracle_sql_sandbox",
        }
    except Exception as exc:
        logger.debug("SQL sandbox query error: %s", exc)
        return {"stdout": "", "stderr": "SQL syntax or query execution error.", "mode": "oracle_sql_sandbox"}


def _find_compiler(cmd: str) -> str | None:
    found = shutil.which(cmd)
    if found:
        return found
    for prefix in (r"C:\mingw64\bin", r"C:\msys64\ucrt64\bin", r"C:\msys64\mingw64\bin", r"C:\Program Files\LLVM\bin"):
        candidate = os.path.join(prefix, f"{cmd}.exe")
        if os.path.exists(candidate):
            return candidate
    return None


def execute_sandboxed_code(language: str, code: str, stdin_data: str = "") -> Dict[str, str]:
    """
    Isolated multi-language code execution service.
    Supports python, javascript, java, c, cpp, sql, html, and css.
    - Uses external CODE_SANDBOX_URL (Piston/Judge0) when configured.
    - Otherwise executes safely in an isolated temp workspace with static guards & strict timeout.
    """
    lang = (language or "python").strip().lower()
    if len(code) > 12000:
        return {"stdout": "", "stderr": "Code exceeds 12,000 character limit.", "mode": "guard"}

    if lang in ("html", "css"):
        return {
            "stdout": f"{lang.upper()} ready for sandboxed iframe preview.",
            "stderr": "",
            "mode": "browser_sandbox",
        }

    if lang == "sql":
        return _execute_readonly_oracle_sql(code)

    sandbox_url = getattr(settings, "CODE_SANDBOX_URL", "").strip()
    if sandbox_url:
        try:
            headers = {"Content-Type": "application/json"}
            api_key = getattr(settings, "CODE_SANDBOX_API_KEY", "").strip()
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            resp = requests.post(
                sandbox_url,
                json={"language": lang, "version": "*", "files": [{"content": code}], "stdin": stdin_data},
                headers=headers,
                timeout=8,
            )
            data = resp.json()
            run_info = data.get("run", {})
            return {
                "stdout": (run_info.get("stdout") or "").strip(),
                "stderr": (run_info.get("stderr") or "").strip(),
                "mode": "external_sandbox",
            }
        except Exception as exc:
            return {
                "stdout": "",
                "stderr": f"External sandbox service unavailable: {exc}",
                "mode": "external_sandbox_error",
            }

    if lang == "python":
        ast_err = _check_python_ast_safe(code)
        if ast_err:
            return {"stdout": "", "stderr": ast_err, "mode": "isolated_subprocess"}

        with tempfile.TemporaryDirectory(prefix="lms_py_") as tmpdir:
            script_path = os.path.join(tmpdir, "solution.py")
            with open(script_path, "w", encoding="utf-8") as fh:
                fh.write(code)
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", script_path],
                    input=stdin_data,
                    cwd=tmpdir,
                    env={"PATH": ""},
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                return {"stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip(), "mode": "isolated_subprocess"}
            except subprocess.TimeoutExpired:
                return {"stdout": "", "stderr": "Execution timed out (3s limit).", "mode": "timeout"}
            except Exception as exc:
                return {"stdout": "", "stderr": str(exc), "mode": "error"}

    if lang == "javascript":
        node_bin = shutil.which("node")
        if not node_bin:
            return {"stdout": "", "stderr": "Node.js runtime not found on server for JavaScript sandbox.", "mode": "unconfigured"}
        for pattern in BLOCKED_JS_PATTERNS:
            if re.search(pattern, code):
                return {"stdout": "", "stderr": "Security guard: restricted Node API detected.", "mode": "isolated_subprocess"}

        with tempfile.TemporaryDirectory(prefix="lms_js_") as tmpdir:
            script_path = os.path.join(tmpdir, "solution.js")
            with open(script_path, "w", encoding="utf-8") as fh:
                fh.write(code)
            try:
                proc = subprocess.run(
                    [node_bin, script_path],
                    input=stdin_data,
                    cwd=tmpdir,
                    env={"PATH": os.path.dirname(node_bin)},
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                return {"stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip(), "mode": "isolated_subprocess"}
            except subprocess.TimeoutExpired:
                return {"stdout": "", "stderr": "Execution timed out (3s limit).", "mode": "timeout"}
            except Exception as exc:
                return {"stdout": "", "stderr": str(exc), "mode": "error"}

    if lang == "java":
        javac_bin = shutil.which("javac")
        java_bin = shutil.which("java")
        if not (javac_bin and java_bin):
            return {"stdout": "", "stderr": "JDK (javac/java) not found on server.", "mode": "unconfigured"}
        for pattern in BLOCKED_JAVA_PATTERNS:
            if re.search(pattern, code):
                return {"stdout": "", "stderr": "Security guard: restricted Java system/network API detected.", "mode": "isolated_subprocess"}

        with tempfile.TemporaryDirectory(prefix="lms_java_") as tmpdir:
            src = os.path.join(tmpdir, "Main.java")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(code)
            try:
                comp = subprocess.run([javac_bin, src], cwd=tmpdir, capture_output=True, text=True, timeout=6)
                if comp.returncode != 0:
                    return {"stdout": "", "stderr": (comp.stderr or comp.stdout or "Compilation error").strip(), "mode": "isolated_subprocess"}
                proc = subprocess.run(
                    [java_bin, "-Xmx128m", "-cp", tmpdir, "Main"],
                    input=stdin_data,
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=4,
                )
                return {"stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip(), "mode": "isolated_subprocess"}
            except subprocess.TimeoutExpired:
                return {"stdout": "", "stderr": "Java execution timed out.", "mode": "timeout"}
            except Exception as exc:
                return {"stdout": "", "stderr": str(exc), "mode": "error"}

    if lang in ("c", "cpp"):
        for pattern in BLOCKED_CPP_PATTERNS:
            if re.search(pattern, code):
                return {"stdout": "", "stderr": "Security guard: restricted C/C++ system call or header detected.", "mode": "isolated_subprocess"}
        compiler = _find_compiler("gcc" if lang == "c" else "g++")
        if not compiler:
            return {
                "stdout": "",
                "stderr": (
                    f"{lang.upper()} compiler ({'gcc' if lang == 'c' else 'g++'}) is not installed locally and external CODE_SANDBOX_URL is unset. "
                    "Python, Java, JavaScript, Oracle SQL, HTML, and CSS run directly."
                ),
                "mode": "unconfigured",
            }
        with tempfile.TemporaryDirectory(prefix=f"lms_{lang}_") as tmpdir:
            ext = "c" if lang == "c" else "cpp"
            src = os.path.join(tmpdir, f"main.{ext}")
            exe = os.path.join(tmpdir, "main.exe" if os.name == "nt" else "main")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(code)
            try:
                comp = subprocess.run([compiler, src, "-O2", "-o", exe], cwd=tmpdir, capture_output=True, text=True, timeout=6)
                if comp.returncode != 0:
                    return {"stdout": "", "stderr": (comp.stderr or "Compilation failed").strip(), "mode": "isolated_subprocess"}
                proc = subprocess.run([exe], input=stdin_data, cwd=tmpdir, capture_output=True, text=True, timeout=3)
                return {"stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip(), "mode": "isolated_subprocess"}
            except subprocess.TimeoutExpired:
                return {"stdout": "", "stderr": "Execution timed out (3s limit).", "mode": "timeout"}
            except Exception as exc:
                return {"stdout": "", "stderr": str(exc), "mode": "error"}

    return {"stdout": "", "stderr": f"Unsupported language '{lang}'.", "mode": "guard"}


def run_test_cases(language: str, code: str, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Evaluate student code against automated test cases cleanly.
    """
    results = []
    passed = 0
    for idx, tc in enumerate(test_cases, start=1):
        tc_in = str(tc.get("input", ""))
        expected = str(tc.get("expected", "")).strip()
        exec_res = execute_sandboxed_code(language, code, stdin_data=tc_in)
        actual = (exec_res.get("stdout") or "").strip()
        stderr = (exec_res.get("stderr") or "").strip()
        ok = not stderr and actual == expected
        if ok:
            passed += 1
        results.append(
            {
                "case_number": idx,
                "input": tc_in,
                "expected": expected,
                "actual": actual,
                "stderr": stderr,
                "passed": ok,
            }
        )
    return {"passed": passed, "total": len(test_cases), "results": results}

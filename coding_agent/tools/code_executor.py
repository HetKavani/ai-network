"""
Sandboxed Python Code Execution Tool.
Executes Python code snippets in a separate, isolated sub-process with strict security restrictions:
- 5.0 second timeout limit
- Clean, empty environment variables (zero access to GEMINI_API_KEY or application secrets)
- Isolated temporary file context
- Captures stdout/stderr safely without affecting the main FastAPI process
"""

import sys
import os
import tempfile
import subprocess
import logging
from typing import List, Tuple
from coding_agent.models import TestResult

logger = logging.getLogger("coding_agent.code_executor")


def execute_python_code_safely(
    code_snippet: str,
    test_cases: List[Tuple[str, str]] = [],
    timeout_seconds: float = 5.0
) -> Tuple[bool, str, str, List[TestResult]]:
    """
    Executes Python code in a sandboxed subprocess.
    
    Args:
        code_snippet: Python code string to execute
        test_cases: List of (input_str, expected_output_str) tuples
        timeout_seconds: Execution timeout in seconds
        
    Returns:
        Tuple of (success: bool, stdout: str, stderr: str, test_results: List[TestResult])
    """
    if not code_snippet or not code_snippet.strip():
        return False, "", "Empty code snippet provided.", []

    # Prepare temporary file in scratch/isolated directory
    temp_dir = tempfile.gettempdir()
    temp_file_path = os.path.join(temp_dir, f"sandbox_exec_{os.getpid()}_{hash(code_snippet) & 0xffffffff}.py")

    # Construct test wrapper if test cases are provided
    execution_script = code_snippet + "\n"
    if test_cases:
        execution_script += "\n# --- AUTOMATED TEST RUNNER ---\n"
        for idx, (t_in, t_exp) in enumerate(test_cases, 1):
            execution_script += f"\ntry:\n"
            execution_script += f"    print(f'__TEST_START_{idx}__')\n"
            if t_in.strip():
                execution_script += f"    res = {t_in}\n"
                execution_script += f"    print(f'__TEST_RESULT_{idx}__:', res)\n"
            else:
                execution_script += f"    print(f'__TEST_RESULT_{idx}__: OK')\n"
            execution_script += f"except Exception as te:\n"
            execution_script += f"    print(f'__TEST_ERROR_{idx}__:', te)\n"

    try:
        with open(temp_file_path, "w", encoding="utf-8") as f:
            f.write(execution_script)

        # STRICT SECURITY ENFORCEMENT:
        # 1. Isolated Python executable sub-process
        # 2. env={"PYTHONPATH": "", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")} -> NO API KEYS PASSED
        # 3. Timeout enforced via subprocess timeout parameter
        restricted_env = {
            "PYTHONUNBUFFERED": "1",
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
            "PATH": os.environ.get("PATH", "")
        }

        process = subprocess.run(
            [sys.executable, "-I", "-B", temp_file_path],  # -I: isolated mode, -B: don't write bytecode
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            env=restricted_env,
            cwd=temp_dir
        )

        stdout = process.stdout or ""
        stderr = process.stderr or ""
        success = (process.returncode == 0)

        # Parse test results from stdout
        test_results: List[TestResult] = []
        for idx, (t_in, t_exp) in enumerate(test_cases, 1):
            marker = f"__TEST_RESULT_{idx}__:"
            err_marker = f"__TEST_ERROR_{idx}__:"
            
            actual_val = "Execution Error"
            passed = False

            if marker in stdout:
                actual_val = stdout.split(marker)[1].split("\n")[0].strip()
                # Check match
                passed = (actual_val == t_exp.strip())
            elif err_marker in stdout:
                actual_val = stdout.split(err_marker)[1].split("\n")[0].strip()
                passed = False

            test_results.append(
                TestResult(
                    input=t_in,
                    expected=t_exp,
                    actual=actual_val,
                    passed=passed
                )
            )

        return success, stdout, stderr, test_results

    except subprocess.TimeoutExpired:
        logger.warning(f"Sandboxed execution timed out after {timeout_seconds}s.")
        return False, "", f"Execution timed out after {timeout_seconds} seconds (resource limit exceeded).", []
    except Exception as exc:
        logger.error(f"Sandboxed execution error: {exc}")
        return False, "", f"Execution failed: {str(exc)}", []
    finally:
        if os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except OSError:
                pass

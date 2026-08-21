"""
Code Analyzer Tool for static AST analysis, syntax checking, and code structure inspection.
"""

import ast
import re
import logging
from typing import Dict, Any, List

logger = logging.getLogger("coding_agent.code_analyzer")


def analyze_code_structure(code: str, language: str = "python") -> Dict[str, Any]:
    """
    Performs static analysis on code snippet.
    Returns analysis dictionary containing syntax status, function count, loop depth, recursion detection.
    """
    analysis_result = {
        "language": language.lower(),
        "valid_syntax": True,
        "syntax_error": None,
        "functions": [],
        "has_recursion": False,
        "max_loop_depth": 0,
        "line_count": len(code.splitlines()) if code else 0
    }

    if not code or not code.strip():
        return analysis_result

    # Python AST Analysis
    if language.lower() in ["python", "py"]:
        try:
            tree = ast.parse(code)
            
            functions = []
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(node.name)
            
            analysis_result["functions"] = functions
            
            # Simple AST visitor for loop depth & recursion
            class StructuralVisitor(ast.NodeVisitor):
                def __init__(self):
                    self.current_depth = 0
                    self.max_depth = 0
                    self.recursion_found = False
                    self.current_func = None

                def visit_FunctionDef(self, node):
                    old_func = self.current_func
                    self.current_func = node.name
                    self.generic_visit(node)
                    self.current_func = old_func

                def visit_Call(self, node):
                    if isinstance(node.func, ast.Name) and node.func.id == self.current_func:
                        self.recursion_found = True
                    self.generic_visit(node)

                def visit_For(self, node):
                    self.current_depth += 1
                    self.max_depth = max(self.max_depth, self.current_depth)
                    self.generic_visit(node)
                    self.current_depth -= 1

                def visit_While(self, node):
                    self.current_depth += 1
                    self.max_depth = max(self.max_depth, self.current_depth)
                    self.generic_visit(node)
                    self.current_depth -= 1

            visitor = StructuralVisitor()
            visitor.visit(tree)

            analysis_result["max_loop_depth"] = visitor.max_depth
            analysis_result["has_recursion"] = visitor.recursion_found

        except SyntaxError as syn_err:
            analysis_result["valid_syntax"] = False
            analysis_result["syntax_error"] = f"Line {syn_err.lineno}: {syn_err.msg}"
        except Exception as err:
            logger.warning(f"AST analysis warning: {err}")

    else:
        # Regex heuristics for C++, Java, JS, etc.
        func_regex = r'\b[a-zA-Z_][a-zA-Z0-9_]*\s+[a-zA-Z_][a-zA-Z0-9_]*\s*\([^)]*\)\s*\{'
        functions = re.findall(func_regex, code)
        analysis_result["functions"] = [f.split("(")[0].strip() for f in functions]

    return analysis_result

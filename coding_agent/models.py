"""
Pydantic data models for the Coding Specialist Agent.
Defines structured data representations for code issues, test results, complexity info, and task output payloads.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class CodeIssue(BaseModel):
    """Represents a single bug, vulnerability, or code smell identified in code."""
    description: str = Field(..., description="Description of the bug or issue")
    location: Optional[str] = Field(None, description="Line number or function where issue occurs")
    severity: Literal["low", "medium", "high"] = Field("medium", description="Issue severity level")


class TestResult(BaseModel):
    """Result of running a sandboxed test case against executed code."""
    input: str = Field(..., description="Test case input parameters or function arguments")
    expected: str = Field(..., description="Expected output")
    actual: str = Field(..., description="Actual output returned from sandboxed execution")
    passed: bool = Field(..., description="Whether actual matches expected output")


class ComplexityInfo(BaseModel):
    """Time and space complexity analysis."""
    time: str = Field(..., description="Big-O time complexity (e.g. O(n log n))")
    space: str = Field(..., description="Big-O space complexity (e.g. O(1))")


class CodingTaskResult(BaseModel):
    """Structured response payload returned inside the A2A Artifact."""
    task_type: Literal[
        "code-generation",
        "code-debugging",
        "code-review",
        "code-explanation",
        "algorithm-analysis"
    ] = Field(..., description="Category of coding task performed")
    language: str = Field("python", description="Programming language of the code")
    analysis: str = Field(..., description="Comprehensive analysis and explanation")
    issues: List[CodeIssue] = Field(default_factory=list, description="Identified bugs or code issues")
    solution: Optional[str] = Field(None, description="Step-by-step solution approach")
    corrected_code: Optional[str] = Field(None, description="Generated or corrected source code")
    tests: List[TestResult] = Field(default_factory=list, description="Test execution results if applicable")
    complexity: Optional[ComplexityInfo] = Field(None, description="Algorithm time and space complexity info")
    error: Optional[str] = Field(None, description="Error message if task execution failed")

"""Test Results Models - Pydantic models for test execution results"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class TestStatus(str, Enum):
    """Test execution status"""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"
    RUNNING = "running"


class ActionResult(BaseModel):
    """Result of a single action or operation"""
    success: bool = Field(description="Whether the action succeeded")
    message: str = Field(description="Human-readable result message")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional details")


class TestResult(BaseModel):
    """Result of a single test execution"""
    test_name: str = Field(description="Name of the test")
    status: TestStatus = Field(description="Test execution status")
    duration_ms: int = Field(description="Test execution time in milliseconds")
    started_at: datetime = Field(description="Test start time")
    completed_at: Optional[datetime] = Field(default=None, description="Test completion time")
    message: str = Field(description="Test result message")
    error: Optional[str] = Field(default=None, description="Error message if failed")
    screenshot_path: Optional[str] = Field(default=None, description="Path to screenshot")
    video_path: Optional[str] = Field(default=None, description="Path to video recording")
    console_logs: List[str] = Field(default_factory=list, description="Browser console logs")
    network_requests: int = Field(default=0, description="Number of network requests captured")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional test details")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ValidationResult(BaseModel):
    """Result of a validation check"""
    check_name: str = Field(description="Name of the validation check")
    passed: bool = Field(description="Whether validation passed")
    expected: Optional[str] = Field(default=None, description="Expected value")
    actual: Optional[str] = Field(default=None, description="Actual value")
    message: str = Field(description="Validation message")


class SuiteReport(BaseModel):
    """Report for a complete test suite execution"""
    suite_name: str = Field(description="Name of the test suite")
    started_at: datetime = Field(description="Suite start time")
    completed_at: Optional[datetime] = Field(default=None, description="Suite completion time")
    total_tests: int = Field(description="Total number of tests")
    passed: int = Field(default=0, description="Number of passed tests")
    failed: int = Field(default=0, description="Number of failed tests")
    skipped: int = Field(default=0, description="Number of skipped tests")
    errors: int = Field(default=0, description="Number of tests with errors")
    duration_ms: int = Field(default=0, description="Total suite duration in milliseconds")
    test_results: List[TestResult] = Field(default_factory=list, description="Individual test results")
    summary: str = Field(description="Human-readable summary")
    report_path: Optional[str] = Field(default=None, description="Path to generated report file")

    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage"""
        if self.total_tests == 0:
            return 0.0
        return (self.passed / self.total_tests) * 100

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

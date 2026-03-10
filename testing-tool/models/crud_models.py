"""CRUD Models - Pydantic models for CRUD testing"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class CRUDOperationType(str, Enum):
    """CRUD operation types"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LIST = "list"


class CRUDOperationStatus(str, Enum):
    """CRUD operation status"""
    SUCCESS = "success"
    FAILED = "failed"
    VALIDATION_ERROR = "validation_error"
    NOT_FOUND = "not_found"
    UNAUTHORIZED = "unauthorized"
    ERROR = "error"


class CRUDOperation(BaseModel):
    """Single CRUD operation test"""
    operation: CRUDOperationType = Field(description="Type of CRUD operation")
    entity_name: str = Field(description="Name of the entity being tested")
    status: CRUDOperationStatus = Field(description="Operation status")
    success: bool = Field(description="Whether operation was successful")
    duration_ms: int = Field(description="Operation duration in milliseconds")
    test_data: Optional[Dict[str, Any]] = Field(default=None, description="Test data used")
    response_data: Optional[Dict[str, Any]] = Field(default=None, description="Response data")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    validation_errors: Optional[List[str]] = Field(default_factory=list, description="Validation errors")
    endpoint_url: Optional[str] = Field(default=None, description="API endpoint if applicable")
    http_status_code: Optional[int] = Field(default=None, description="HTTP status code")
    screenshot_path: Optional[str] = Field(default=None, description="Path to screenshot")
    tested_at: datetime = Field(description="Test timestamp")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional details")


class CRUDTestResult(BaseModel):
    """Complete CRUD test results for an entity"""
    entity_name: str = Field(description="Name of the entity")
    base_url: str = Field(description="Base URL for CRUD operations")
    create: Optional[CRUDOperation] = Field(default=None, description="Create operation result")
    read: Optional[CRUDOperation] = Field(default=None, description="Read operation result")
    update: Optional[CRUDOperation] = Field(default=None, description="Update operation result")
    delete: Optional[CRUDOperation] = Field(default=None, description="Delete operation result")
    list: Optional[CRUDOperation] = Field(default=None, description="List operation result")
    all_passed: bool = Field(description="Whether all CRUD operations passed")
    total_operations: int = Field(description="Total number of operations tested")
    passed_operations: int = Field(description="Number of successful operations")
    failed_operations: int = Field(description="Number of failed operations")
    duration_ms: int = Field(description="Total test duration in milliseconds")
    tested_at: datetime = Field(description="Test timestamp")
    issues: List[str] = Field(default_factory=list, description="Issues discovered")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional details")


class CRUDTestSuite(BaseModel):
    """Complete CRUD test suite for multiple entities"""
    suite_name: str = Field(description="Name of the test suite")
    started_at: datetime = Field(description="Suite start time")
    completed_at: Optional[datetime] = Field(default=None, description="Suite completion time")
    base_url: str = Field(description="Base URL for testing")
    entity_results: List[CRUDTestResult] = Field(default_factory=list, description="Results per entity")
    total_entities: int = Field(description="Total number of entities tested")
    total_operations: int = Field(description="Total number of operations")
    passed_operations: int = Field(description="Number of successful operations")
    failed_operations: int = Field(description="Number of failed operations")
    duration_ms: int = Field(description="Total suite duration in milliseconds")
    summary: str = Field(description="Human-readable summary")
    report_path: Optional[str] = Field(default=None, description="Path to generated report")

    @property
    def success_rate(self) -> float:
        """Calculate success rate percentage"""
        if self.total_operations == 0:
            return 0.0
        return (self.passed_operations / self.total_operations) * 100

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

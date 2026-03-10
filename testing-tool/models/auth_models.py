"""Authentication Models - Pydantic models for authentication testing"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class AuthMethod(str, Enum):
    """Authentication methods"""
    FORM = "form"
    API = "api"
    SESSION = "session"
    OAUTH = "oauth"
    SAML = "saml"
    BASIC_AUTH = "basic_auth"
    TOKEN = "token"


class AuthStatus(str, Enum):
    """Authentication test status"""
    SUCCESS = "success"
    FAILED = "failed"
    LOCKED = "locked"
    REQUIRES_MFA = "requires_mfa"
    ERROR = "error"
    SKIPPED = "skipped"


class AuthTestResult(BaseModel):
    """Result of authentication testing"""
    method: AuthMethod = Field(description="Authentication method tested")
    status: AuthStatus = Field(description="Authentication test status")
    username: str = Field(description="Username used for testing")
    login_url: str = Field(description="Login page URL")
    success: bool = Field(description="Whether authentication was successful")
    session_token: Optional[str] = Field(default=None, description="Session token if successful")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
    redirect_url: Optional[str] = Field(default=None, description="URL redirected to after login")
    mfa_required: bool = Field(default=False, description="Whether MFA is required")
    mfa_method: Optional[str] = Field(default=None, description="MFA method if required")
    attempts: int = Field(default=1, description="Number of login attempts")
    duration_ms: int = Field(description="Test duration in milliseconds")
    tested_at: datetime = Field(description="Test timestamp")
    screenshot_path: Optional[str] = Field(default=None, description="Path to login page screenshot")
    form_fields: Optional[List[Dict[str, Any]]] = Field(default=None, description="Form fields detected")
    network_requests: int = Field(default=0, description="Number of network requests")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional details")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

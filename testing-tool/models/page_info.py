"""Page Info Models - Pydantic models for page structure analysis"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class InputType(str, Enum):
    """Form input field types"""
    TEXT = "text"
    EMAIL = "email"
    PASSWORD = "password"
    NUMBER = "number"
    TEL = "tel"
    URL = "url"
    DATE = "date"
    TIME = "time"
    DATETIME_LOCAL = "datetime-local"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    SELECT = "select"
    TEXTAREA = "textarea"
    FILE = "file"
    HIDDEN = "hidden"
    SEARCH = "search"


class FormField(BaseModel):
    """Represents a single form field"""
    name: Optional[str] = Field(default=None, description="Field name attribute")
    field_type: InputType = Field(description="Field input type")
    label: Optional[str] = Field(default=None, description="Associated label text")
    placeholder: Optional[str] = Field(default=None, description="Placeholder text")
    required: bool = Field(default=False, description="Whether field is required")
    id: Optional[str] = Field(default=None, description="Field ID attribute")
    value: Optional[str] = Field(default=None, description="Current/default value")
    options: Optional[List[str]] = Field(default=None, description="Options for select/radio")
    selector: str = Field(description="CSS selector for the field")
    validation: Optional[str] = Field(default=None, description="Validation pattern/message")


class FormInfo(BaseModel):
    """Information about a form on the page"""
    form_id: Optional[str] = Field(default=None, description="Form ID")
    action: Optional[str] = Field(default=None, description="Form action URL")
    method: str = Field(default="POST", description="Form method (GET/POST)")
    fields: List[FormField] = Field(default_factory=list, description="Form fields")
    submit_button: Optional[str] = Field(default=None, description="Submit button selector")
    has_validation: bool = Field(default=False, description="Whether form has validation")
    selector: str = Field(description="CSS selector for the form")


class ModalInfo(BaseModel):
    """Information about a modal/dialog on the page"""
    modal_id: Optional[str] = Field(default=None, description="Modal ID")
    title: Optional[str] = Field(default=None, description="Modal title text")
    content: Optional[str] = Field(default=None, description="Modal content preview")
    close_button: Optional[str] = Field(default=None, description="Close button selector")
    is_open: bool = Field(default=False, description="Whether modal is currently open")
    selector: str = Field(description="CSS selector for the modal")
    trigger: Optional[str] = Field(default=None, description="Element that opens the modal")


class LinkInfo(BaseModel):
    """Information about a link on the page"""
    text: str = Field(description="Link text")
    href: str = Field(description="Link URL")
    is_external: bool = Field(default=False, description="Whether link is external")
    selector: str = Field(description="CSS selector for the link")
    title: Optional[str] = Field(default=None, description="Link title attribute")


class PaginationInfo(BaseModel):
    """Information about pagination controls"""
    current_page: int = Field(default=1, description="Current page number")
    total_pages: Optional[int] = Field(default=None, description="Total number of pages")
    next_button: Optional[str] = Field(default=None, description="Next button selector")
    prev_button: Optional[str] = Field(default=None, description="Previous button selector")
    page_selector: Optional[str] = Field(default=None, description="Page number selector")
    items_per_page: Optional[int] = Field(default=None, description="Items per page")
    total_items: Optional[int] = Field(default=None, description="Total number of items")
    has_next: bool = Field(default=False, description="Whether next page exists")
    has_prev: bool = Field(default=False, description="Whether previous page exists")


class SortingInfo(BaseModel):
    """Information about sorting controls"""
    column_name: str = Field(description="Column being sorted")
    sort_direction: str = Field(description="Sort direction (asc/desc)")
    selector: str = Field(description="CSS selector for sort control")
    is_active: bool = Field(default=False, description="Whether sort is active")


class SearchInfo(BaseModel):
    """Information about search functionality"""
    search_input_selector: str = Field(description="Search input selector")
    search_button_selector: Optional[str] = Field(default=None, description="Search button selector")
    placeholder: Optional[str] = Field(default=None, description="Search input placeholder")
    has_autocomplete: bool = Field(default=False, description="Whether search has autocomplete")
    result_selector: Optional[str] = Field(default=None, description="Search results selector")


class FilterInfo(BaseModel):
    """Information about filter controls"""
    filter_type: str = Field(description="Filter type (dropdown/checkbox/range)")
    filter_name: str = Field(description="Filter name/label")
    selector: str = Field(description="CSS selector for filter")
    options: Optional[List[str]] = Field(default=None, description="Available filter options")
    selected_options: List[str] = Field(default_factory=list, description="Selected filter values")


class TableInfo(BaseModel):
    """Information about a table on the page"""
    table_id: Optional[str] = Field(default=None, description="Table ID")
    row_count: int = Field(description="Number of data rows")
    column_count: int = Field(description="Number of columns")
    headers: List[str] = Field(default_factory=list, description="Column headers")
    has_sorting: bool = Field(default=False, description="Whether table has sortable columns")
    has_pagination: bool = Field(default=False, description="Whether table has pagination")
    has_filtering: bool = Field(default=False, description="Whether table has filtering")
    sortable_columns: List[str] = Field(default_factory=list, description="Sortable column names")
    selector: str = Field(description="CSS selector for the table")


class PageInfo(BaseModel):
    """Complete information about a page"""
    url: str = Field(description="Page URL")
    title: str = Field(description="Page title")
    forms: List[FormInfo] = Field(default_factory=list, description="Forms on the page")
    modals: List[ModalInfo] = Field(default_factory=list, description="Modals on the page")
    links: List[LinkInfo] = Field(default_factory=list, description="Links on the page")
    pagination: Optional[PaginationInfo] = Field(default=None, description="Pagination info if present")
    tables: List[TableInfo] = Field(default_factory=list, description="Tables on the page")
    search: Optional[SearchInfo] = Field(default=None, description="Search functionality if present")
    filters: List[FilterInfo] = Field(default_factory=list, description="Filters on the page")
    sorting: List[SortingInfo] = Field(default_factory=list, description="Sorting controls on the page")
    has_authentication: bool = Field(default=False, description="Whether page has auth forms")
    is_login_page: bool = Field(default=False, description="Whether this is a login page")
    load_time_ms: Optional[int] = Field(default=None, description="Page load time in milliseconds")
    screenshot_path: Optional[str] = Field(default=None, description="Path to page screenshot")
    analyzed_at: Optional[str] = Field(default=None, description="Analysis timestamp")

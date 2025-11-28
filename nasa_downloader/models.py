"""Pydantic models for NASA CMR data."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class TemporalExtent(BaseModel):
    """Temporal coverage of a dataset."""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class SpatialExtent(BaseModel):
    """Spatial bounding box."""
    west: float = Field(..., ge=-180, le=180)
    east: float = Field(..., ge=-180, le=180)
    south: float = Field(..., ge=-90, le=90)
    north: float = Field(..., ge=-90, le=90)


class DataGranule(BaseModel):
    """
    A single data granule (file) from NASA.

    Represents one file in a collection, with metadata about
    temporal/spatial coverage and download URLs.
    """
    concept_id: str = Field(..., description="Unique CMR identifier")
    title: str = Field(..., description="Granule title/name")
    producer_granule_id: Optional[str] = Field(
        None, description="Original file ID / producer granule ID"
    )

    # Temporal info
    time_start: Optional[datetime] = None
    time_end: Optional[datetime] = None

    # Spatial info (optional - not all granules have this)
    bounding_box: Optional[SpatialExtent] = None

    # Download URLs (directly from CMR JSON)
    links: List[Dict[str, Any]] = Field(default_factory=list)

    # File info
    size_mb: Optional[float] = Field(None, description="File size in MB")

    @property
    def download_url(self) -> Optional[str]:
        """Extract primary download URL from links."""
        # Look for "data" rel first
        for link in self.links:
            if link.get("rel") == "http://esipfed.org/ns/fedsearch/1.1/data#":
                href = link.get("href")
                if href:
                    return href

        # Fallback: any href
        for link in self.links:
            href = link.get("href")
            if href:
                return href

        return None

    @property
    def filename(self) -> str:
        """Extract filename from URL or use granule ID."""
        if self.download_url:
            # Strip query parameters if present
            return self.download_url.split("/")[-1].split("?")[0]
        return f"{self.producer_granule_id or self.concept_id}.nc"


class SearchParams(BaseModel):
    """Parameters for CMR granule search."""
    collection_concept_id: Optional[str] = None
    short_name: Optional[str] = None

    # Temporal filters
    temporal_start: Optional[datetime] = None
    temporal_end: Optional[datetime] = None

    # Spatial filters (bounding box)
    bounding_box: Optional[SpatialExtent] = None

    # Pagination
    page_size: int = Field(default=100, ge=1, le=2000)
    page_num: int = Field(default=1, ge=1)

    def to_cmr_params(self) -> Dict[str, Any]:
        """Convert to CMR API query parameters."""
        params: Dict[str, Any] = {
            "page_size": self.page_size,
            "page_num": self.page_num,
        }

        if self.collection_concept_id:
            params["collection_concept_id"] = self.collection_concept_id

        if self.short_name:
            params["short_name"] = self.short_name

        if self.temporal_start:
            temporal = self.temporal_start.isoformat()
            if self.temporal_end:
                temporal += f",{self.temporal_end.isoformat()}"
            params["temporal"] = temporal

        if self.bounding_box:
            # Format: west,south,east,north
            params["bounding_box"] = (
                f"{self.bounding_box.west:g},{self.bounding_box.south:g},"
                f"{self.bounding_box.east:g},{self.bounding_box.north:g}"
            )

        return params


class DownloadResult(BaseModel):
    """Result of a file download."""
    granule_id: str
    filename: str
    file_path: str
    size_bytes: int
    download_time_seconds: float
    success: bool
    error: Optional[str] = None

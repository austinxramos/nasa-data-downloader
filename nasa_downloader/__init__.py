"""NASA Earthdata / CMR data downloader."""

from .cmr_client import CMRClient
from .downloader import DataDownloader
from .models import (
    DataGranule,
    SearchParams,
    DownloadResult,
    SpatialExtent,
    TemporalExtent,
)

__all__ = [
    "CMRClient",
    "DataDownloader",
    "DataGranule",
    "SearchParams",
    "DownloadResult",
    "SpatialExtent",
    "TemporalExtent",
]

__version__ = "0.1.0"

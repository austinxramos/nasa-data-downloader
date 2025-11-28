"""Configuration for NASA data downloader."""

from pathlib import Path

# NASA CMR API
CMR_BASE_URL = "https://cmr.earthdata.nasa.gov/search"
CMR_GRANULE_ENDPOINT = f"{CMR_BASE_URL}/granules.json"
CMR_COLLECTION_ENDPOINT = f"{CMR_BASE_URL}/collections.json"

# Common oceanographic data collections (for docs/examples)
PODAAC_COLLECTIONS = {
    "GHRSST": "GHRSST Level 4 MUR Global Foundation Sea Surface Temperature",
    "MODIS_AQUA": "MODIS Aqua Ocean Color",
    "SMAP": "SMAP Sea Surface Salinity",
    "AVISO": "AVISO+ Sea Surface Height",
}

# Rate limiting
REQUESTS_PER_SECOND = 5  # CMR allows up to ~10/sec; we stay conservative
REQUEST_TIMEOUT = 30  # seconds

# Download settings
CHUNK_SIZE = 8192  # bytes per chunk for streaming downloads
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds

# Cache (future extension)
DEFAULT_CACHE_DIR = Path.home() / ".nasa_cache"
DEFAULT_DATA_DIR = Path.home() / "nasa_data"

# User agent
USER_AGENT = "NASA-Downloader/0.1.0 (Research; xramos2@illinois.edu"
# NASA Data Downloader

**Automated workflow for downloading oceanographic and climate data from NASA's Earth science archives.**

Directly addresses: "automated workflows for downloading, managing, visualizing and locally querying data from public sources such as NASA or NOAA via their APIs"

---

## Features

✅ **CMR API Integration** - Search NASA's Common Metadata Repository  
✅ **Oceanographic Data** - Focus on PO.DAAC ocean datasets  
✅ **Rate Limiting** - Automatic compliance with NASA API guidelines  
✅ **Progress Tracking** - tqdm progress bars for downloads  
✅ **Error Handling** - Retry logic with exponential backoff  
✅ **Resume Downloads** - Skip already-downloaded files  
✅ **Type Safety** - Pydantic models for data validation  

---

## Quick Start

### Installation
```bash
pip install -e .
```

### Python API
```python
from nasa_downloader.cmr_client import CMRClient
from nasa_downloader.downloader import DataDownloader
from datetime import datetime

# Search for ocean data
client = CMRClient()
granules = client.search_granules(
    short_name="MUR-JPL-L4-GLOB-v4.1",  # Sea surface temperature
    temporal_start=datetime(2023, 1, 1),
    temporal_end=datetime(2023, 1, 7)
)

print(f"Found {len(granules)} files")

# Download
downloader = DataDownloader(output_dir="./data")
results = downloader.download_batch(granules)
```

### CLI
```bash
# Search for data
nasa-download search \
    --short-name "MUR-JPL-L4-GLOB-v4.1" \
    --start-date 2023-01-01 \
    --end-date 2023-01-07

# Download data
nasa-download download \
    --short-name "MUR-JPL-L4-GLOB-v4.1" \
    --start-date 2023-01-01 \
    --end-date 2023-01-07 \
    -o ./ocean_data

# Get collection info
nasa-download info "MUR-JPL-L4-GLOB-v4.1"
```

---

## Supported Data Collections

Focus on **PO.DAAC** (Physical Oceanography) datasets relevant to microbial ecology:

| Short Name | Description | Use Case |
|------------|-------------|----------|
| MUR-JPL-L4-GLOB-v4.1 | Sea Surface Temperature (0.01° resolution) | Ocean thermal gradients |
| MODIS_A-JPL-L2P-v2019.0 | Ocean color (chlorophyll, phytoplankton) | Primary productivity |
| RSS_SMAP_SSS_L3_8DAY_V5 | Sea Surface Salinity | Ocean stratification |
| AVISO+ | Sea surface height, currents | Ocean circulation patterns |

---

## Architecture
```
nasa_downloader/
├── cmr_client.py     # NASA CMR API client
├── downloader.py     # File download with progress
├── models.py         # Pydantic data models
├── cli.py            # Click CLI
└── config.py         # Configuration
```

### Design Highlights

**CMR Integration**: Uses NASA's Common Metadata Repository JSON API; handles pagination automatically; supports temporal and spatial filtering

**Download Strategy**: Streaming downloads for large files (>1GB common); resume capability (checks if file exists); progress tracking with tqdm

**Error Handling**: Tenacity retry with exponential backoff; graceful degradation (continues on single file failure); comprehensive logging

**Type Safety**: Pydantic models validate CMR responses; handles NASA's inconsistent field presence; extracts download URLs from nested link structures

---

## Example Workflows

### 1. Download Week of Ocean Temperature Data
```python
from nasa_downloader.cmr_client import CMRClient
from nasa_downloader.downloader import DataDownloader
from datetime import datetime, timedelta

client = CMRClient()
downloader = DataDownloader(output_dir="./sst_data")

# Get 7 days of SST data
start = datetime(2023, 1, 1)
end = start + timedelta(days=7)

granules = client.search_granules(
    short_name="MUR-JPL-L4-GLOB-v4.1",
    temporal_start=start,
    temporal_end=end
)

results = downloader.download_batch(granules)
print(f"Downloaded {sum(r.success for r in results)} files")
```

### 2. Regional Data (Bounding Box)
```python
# Pacific Ocean region
granules = client.search_granules(
    short_name="MUR-JPL-L4-GLOB-v4.1",
    temporal_start=datetime(2023, 1, 1),
    temporal_end=datetime(2023, 1, 3),
    bounding_box=(-180, -60, -120, 60)  # west, south, east, north
)
```

### 3. Batch Processing Pipeline
```python
from pathlib import Path

def download_monthly_data(year, month, collection):
    """Download all data for a given month."""
    from calendar import monthrange
    
    start = datetime(year, month, 1)
    _, last_day = monthrange(year, month)
    end = datetime(year, month, last_day)
    
    output_dir = Path(f"./data/{year}/{month:02d}")
    
    client = CMRClient()
    granules = client.search_granules(
        short_name=collection,
        temporal_start=start,
        temporal_end=end
    )
    
    downloader = DataDownloader(output_dir=output_dir)
    return downloader.download_batch(granules)

# Download Jan-Mar 2023
for month in range(1, 4):
    results = download_monthly_data(2023, month, "MUR-JPL-L4-GLOB-v4.1")
    print(f"Month {month}: {sum(r.success for r in results)} files")
```

---

## Performance

| Dataset | File Size | Download Time* |
|---------|-----------|----------------|
| MUR SST (daily) | ~200 MB | ~30s |
| MODIS Ocean Color | ~50 MB | ~10s |
| SMAP Salinity | ~30 MB | ~5s |

*Times vary by network speed and NASA server load

---

## Extending for Louca Lab Use Cases

**For microbial dispersal modeling:**
```python
# Download ocean circulation data (currents)
granules = client.search_granules(
    short_name="AVISO_L4_DAILY",
    temporal_start=datetime(2023, 1, 1),
    temporal_end=datetime(2023, 12, 31),
    bounding_box=(-180, -90, 180, 90)  # Global
)

# These NetCDF files can then be:
# 1. Read with xarray
# 2. Fed into dispersal models
# 3. Correlated with metagenomic data
```

**Adding NOAA data sources:**

The same pattern applies to NOAA APIs:
- Replace CMR endpoint with NOAA ERDDAP
- Adjust query parameters
- Use same download/caching logic

---

## Testing
```bash
pytest tests/ -v
```

---

## Requirements

- Python 3.9+
- Internet connection for NASA Earthdata
- ~10 GB free space (for typical ocean datasets)

---

## Author

**Xavier Ramos**  
xramos2@illinois.edu

Built to demonstrate:
- REST API integration (NASA CMR)
- Handling large file downloads
- Error-resilient data pipelines
- Rate limiting and retry logic
- Production-ready Python packaging

---

## License

MIT License

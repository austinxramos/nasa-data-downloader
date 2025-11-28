#!/usr/bin/env python3
"""
Example: Search and download ocean temperature data.

Demonstrates complete workflow:
1. Search NASA CMR for ocean data
2. Filter by date range
3. Download files locally
"""

import logging
from datetime import datetime
from pathlib import Path

from nasa_downloader.cmr_client import CMRClient
from nasa_downloader.downloader import DataDownloader

logging.basicConfig(level=logging.INFO)


def main() -> None:
    cmr = CMRClient()
    downloader = DataDownloader(output_dir=Path("./ocean_data"))

    print("Searching for GHRSST ocean temperature data...")

    granules = cmr.search_granules(
        short_name="MUR-JPL-L4-GLOB-v4.1",
        temporal_start=datetime(2023, 1, 1),
        temporal_end=datetime(2023, 1, 3),
        max_results=5,
    )

    print(f"\nFound {len(granules)} files:")
    for g in granules:
        size = f"{g.size_mb:.1f} MB" if g.size_mb is not None else "unknown size"
        print(f"  - {g.filename} ({size})")

    print("\nDownloading files...")
    results = downloader.download_batch(granules)

    successful = [r for r in results if r.success]
    print(f"\nDownloaded {len(successful)}/{len(results)} files successfully")

    for result in successful:
        print(
            f"  ✓ {result.filename} "
            f"({result.size_bytes / 1024 / 1024:.1f} MB) -> {result.file_path}"
        )


if __name__ == "__main__":
    main()

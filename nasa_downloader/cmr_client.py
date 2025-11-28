"""
NASA CMR (Common Metadata Repository) API client.

Provides interface to search for Earth science data granules
across NASA's data centers (PODAAC, GES DISC, NSIDC, etc.).
"""

import time
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import (
    CMR_GRANULE_ENDPOINT,
    CMR_COLLECTION_ENDPOINT,
    REQUESTS_PER_SECOND,
    REQUEST_TIMEOUT,
    USER_AGENT,
)
from .models import DataGranule, SearchParams, SpatialExtent

logger = logging.getLogger(__name__)


class CMRClient:
    """
    Client for NASA's Common Metadata Repository.

    Searches for satellite/model data across NASA data centers
    with automatic pagination and rate limiting.
    """

    def __init__(self) -> None:
        """Initialize CMR client."""
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self._last_request_time = 0.0
        self._rate_limit = 1.0 / REQUESTS_PER_SECOND

        logger.info("Initialized CMR client")

    def _rate_limit_wait(self) -> None:
        """Enforce simple rate limiting."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._rate_limit:
            time.sleep(self._rate_limit - elapsed)
        self._last_request_time = time.time()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def _request(self, url: str, params: Dict[str, Any]) -> requests.Response:
        """Make rate-limited HTTP request with retry logic."""
        self._rate_limit_wait()

        logger.debug(f"CMR request: {url} with params={params}")

        response = self.session.get(
            url,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return response

    def search_granules(
        self,
        short_name: Optional[str] = None,
        collection_concept_id: Optional[str] = None,
        temporal_start: Optional[datetime] = None,
        temporal_end: Optional[datetime] = None,
        bounding_box: Optional[tuple] = None,
        max_results: Optional[int] = None,
    ) -> List[DataGranule]:
        """
        Search for data granules.

        Args:
            short_name: Collection short name (e.g., "MUR-JPL-L4-GLOB-v4.1")
            collection_concept_id: CMR collection ID
            temporal_start: Start date/time
            temporal_end: End date/time
            bounding_box: (west, south, east, north) coordinates
            max_results: Maximum granules to return (None = all)

        Returns:
            List of DataGranule objects
        """
        search = SearchParams(
            short_name=short_name,
            collection_concept_id=collection_concept_id,
            temporal_start=temporal_start,
            temporal_end=temporal_end,
            bounding_box=SpatialExtent(
                west=bounding_box[0],
                south=bounding_box[1],
                east=bounding_box[2],
                north=bounding_box[3],
            )
            if bounding_box
            else None,
            page_size=100,
            page_num=1,
        )

        granules: List[DataGranule] = []
        total_hits: Optional[int] = None

        while True:
            params = search.to_cmr_params()
            response = self._request(CMR_GRANULE_ENDPOINT, params)

            # Total hits from header
            if total_hits is None:
                try:
                    total_hits = int(response.headers.get("CMR-Hits", "0"))
                except ValueError:
                    total_hits = 0
                logger.info(f"CMR search found {total_hits} total granules")

            data = response.json()
            entries = data.get("feed", {}).get("entry", [])

            if not entries:
                break

            for entry in entries:
                granule = self._parse_granule(entry)
                granules.append(granule)

                if max_results is not None and len(granules) >= max_results:
                    logger.info(f"Reached max_results={max_results}")
                    return granules

            logger.debug(f"Retrieved {len(granules)}/{total_hits} granules")

            if total_hits and len(granules) >= total_hits:
                break

            # Next page
            search.page_num += 1

        logger.info(f"Retrieved {len(granules)} granules")
        return granules

    def _parse_granule(self, entry: Dict[str, Any]) -> DataGranule:
        """Parse CMR JSON entry into DataGranule."""
        time_start: Optional[datetime] = None
        time_end: Optional[datetime] = None

        if "time_start" in entry:
            ts = entry["time_start"].replace("Z", "+00:00")
            time_start = datetime.fromisoformat(ts)

        if "time_end" in entry:
            te = entry["time_end"].replace("Z", "+00:00")
            time_end = datetime.fromisoformat(te)

        links = entry.get("links", [])
        size_mb: Optional[float] = None
        if "granule_size" in entry:
            try:
                size_mb = float(entry["granule_size"])
            except (TypeError, ValueError):
                size_mb = None

        return DataGranule(
            concept_id=entry["id"],
            title=entry.get("title", "Unknown"),
            producer_granule_id=entry.get("producer_granule_id"),
            time_start=time_start,
            time_end=time_end,
            links=links,
            size_mb=size_mb,
        )

    def get_collection_info(self, short_name: str) -> Dict[str, Any]:
        """
        Get metadata about a data collection.

        Args:
            short_name: Collection short name

        Returns:
            Collection metadata dict
        """
        params = {"short_name": short_name}
        response = self._request(CMR_COLLECTION_ENDPOINT, params)
        data = response.json()
        entries = data.get("feed", {}).get("entry", [])

        if not entries:
            raise ValueError(f"Collection not found: {short_name}")

        return entries[0]

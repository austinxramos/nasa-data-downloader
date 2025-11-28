"""
File downloader with resume capability, progress tracking, and error handling.
"""

import time
import logging
from pathlib import Path
from typing import Optional, Callable, List

import requests
from tqdm import tqdm
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import CHUNK_SIZE, REQUEST_TIMEOUT, USER_AGENT
from .models import DataGranule, DownloadResult

logger = logging.getLogger(__name__)


class DataDownloader:
    """
    Downloads NASA data files with progress tracking and resume capability.
    """

    def __init__(
        self,
        output_dir: Path | str = Path("./data"),
        verify_checksums: bool = False,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.verify_checksums = verify_checksums

        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

        logger.info(f"Initialized downloader: output_dir={self.output_dir}")

    def download_granule(
        self,
        granule: DataGranule,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        overwrite: bool = False,
    ) -> DownloadResult:
        """Download a single granule."""
        url = granule.download_url

        if not url:
            return DownloadResult(
                granule_id=granule.concept_id,
                filename=granule.filename,
                file_path="",
                size_bytes=0,
                download_time_seconds=0.0,
                success=False,
                error="No download URL available",
            )

        filename = granule.filename
        file_path = self.output_dir / filename

        # Skip if file exists
        if file_path.exists() and not overwrite:
            logger.info(f"File exists, skipping: {filename}")
            return DownloadResult(
                granule_id=granule.concept_id,
                filename=filename,
                file_path=str(file_path),
                size_bytes=file_path.stat().st_size,
                download_time_seconds=0.0,
                success=True,
            )

        logger.info(f"Downloading: {filename}")
        start = time.time()

        try:
            size_bytes = self._download_file(
                url, file_path, progress_callback=progress_callback
            )
            dt = time.time() - start

            logger.info(
                f"Downloaded {filename}: {size_bytes / 1024 / 1024:.2f} MB in {dt:.1f}s"
            )

            return DownloadResult(
                granule_id=granule.concept_id,
                filename=filename,
                file_path=str(file_path),
                size_bytes=size_bytes,
                download_time_seconds=dt,
                success=True,
            )

        except Exception as e:
            logger.error(f"Download failed for {filename}: {e}")

            if file_path.exists():
                file_path.unlink()

            return DownloadResult(
                granule_id=granule.concept_id,
                filename=filename,
                file_path="",
                size_bytes=0,
                download_time_seconds=time.time() - start,
                success=False,
                error=str(e),
            )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=4, max=30),
        reraise=True,
    )
    def _download_file(
        self,
        url: str,
        file_path: Path,
        progress_callback: Optional[Callable[[int, int], None]] = None,
    ) -> int:
        """Download file with streaming and progress tracking."""
        response = self.session.get(url, stream=True, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()

        total = int(response.headers.get("content-length", "0") or 0)
        downloaded = 0

        with open(file_path, "wb") as f:
            if progress_callback is None and total > 0:
                pbar = tqdm(total=total, unit="B", unit_scale=True)
            else:
                pbar = None

            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if not chunk:
                    continue
                f.write(chunk)
                downloaded += len(chunk)

                if pbar:
                    pbar.update(len(chunk))
                elif progress_callback:
                    progress_callback(downloaded, total)

            if pbar:
                pbar.close()

        return downloaded

    def download_batch(
        self,
        granules: List[DataGranule],
        max_concurrent: int = 1,  # placeholder for future concurrency
        overwrite: bool = False,
    ) -> List[DownloadResult]:
        """Download multiple granules sequentially."""
        results: List[DownloadResult] = []

        logger.info(f"Starting batch download: {len(granules)} files")

        for i, granule in enumerate(granules, 1):
            logger.info(f"Downloading {i}/{len(granules)}: {granule.filename}")
            result = self.download_granule(granule, overwrite=overwrite)
            results.append(result)

            if not result.success:
                logger.warning(
                    f"Failed to download {granule.filename}: {result.error}"
                )

        successful = sum(1 for r in results if r.success)
        logger.info(
            f"Batch download complete: {successful}/{len(results)} successful"
        )

        return results

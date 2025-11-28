"""Tests for DataDownloader (no real HTTP requests)."""

from pathlib import Path

from nasa_downloader.models import DataGranule
from nasa_downloader.downloader import DataDownloader


class DummyDownloader(DataDownloader):
    """Subclass that bypasses real HTTP for testing."""

    def _download_file(self, url: str, file_path: Path, progress_callback=None) -> int:
        data = b"test-data"
        file_path.write_bytes(data)
        return len(data)


def test_download_granule_success(tmp_path):
    granule = DataGranule(
        concept_id="G1",
        title="Test Granule",
        producer_granule_id="TEST_G",
        links=[{"href": "https://example.com/test.nc"}],
    )

    downloader = DummyDownloader(output_dir=tmp_path)
    result = downloader.download_granule(granule, overwrite=True)

    assert result.success
    assert Path(result.file_path).exists()
    assert result.size_bytes == len(b"test-data")

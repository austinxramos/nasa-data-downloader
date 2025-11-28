"""Tests for CMR client and search params (no real HTTP)."""

from nasa_downloader.models import SearchParams, SpatialExtent
from nasa_downloader.cmr_client import CMRClient


def test_search_params_to_cmr_params():
    box = SpatialExtent(west=-10, south=-5, east=10, north=5)
    params = SearchParams(short_name="MUR", bounding_box=box).to_cmr_params()

    assert params["short_name"] == "MUR"
    assert "bounding_box" in params
    assert params["bounding_box"] == "-10,-5,10,5"


def test_cmr_client_initializes_session():
    client = CMRClient()
    assert "User-Agent" in client.session.headers

#!/usr/bin/env python3
"""Command-line interface for NASA data downloader."""

import logging
from pathlib import Path
from datetime import datetime

import click

from .cmr_client import CMRClient
from .downloader import DataDownloader
from .config import DEFAULT_DATA_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


@click.group()
def cli() -> None:
    """NASA Data Downloader - Search and download Earth science data."""
    pass


@cli.command()
@click.option("--short-name", required=True, help="Collection short name")
@click.option("--start-date", help="Start date (YYYY-MM-DD)")
@click.option("--end-date", help="End date (YYYY-MM-DD)")
@click.option("--bbox", help="Bounding box: west,south,east,north")
@click.option("--max-results", type=int, help="Maximum results to return")
def search(short_name, start_date, end_date, bbox, max_results) -> None:
    """Search for data granules."""
    client = CMRClient()

    temporal_start = datetime.fromisoformat(start_date) if start_date else None
    temporal_end = datetime.fromisoformat(end_date) if end_date else None

    bounding_box = None
    if bbox:
        coords = [float(x) for x in bbox.split(",")]
        if len(coords) != 4:
            click.echo("Error: bbox must be west,south,east,north", err=True)
            return
        bounding_box = tuple(coords)

    click.echo(f"Searching CMR for: {short_name}")

    granules = client.search_granules(
        short_name=short_name,
        temporal_start=temporal_start,
        temporal_end=temporal_end,
        bounding_box=bounding_box,
        max_results=max_results,
    )

    click.echo(f"\nFound {len(granules)} granules:\n")

    for i, granule in enumerate(granules[:20], 1):
        click.echo(f"{i}. {granule.filename}")
        if granule.time_start:
            click.echo(f"   Time: {granule.time_start}")
        if granule.size_mb is not None:
            click.echo(f"   Size: {granule.size_mb:.2f} MB")

    if len(granules) > 20:
        click.echo(f"\n... and {len(granules) - 20} more")


@cli.command()
@click.option("--short-name", required=True, help="Collection short name")
@click.option("--start-date", required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end-date", required=True, help="End date (YYYY-MM-DD)")
@click.option(
    "--output-dir",
    "-o",
    type=click.Path(),
    default=str(DEFAULT_DATA_DIR),
)
@click.option("--max-files", type=int, help="Maximum files to download")
@click.option("--overwrite", is_flag=True, help="Overwrite existing files")
def download(short_name, start_date, end_date, output_dir, max_files, overwrite):
    """Search and download data files."""
    client = CMRClient()

    temporal_start = datetime.fromisoformat(start_date)
    temporal_end = datetime.fromisoformat(end_date)

    click.echo(f"Searching for {short_name} data...")

    granules = client.search_granules(
        short_name=short_name,
        temporal_start=temporal_start,
        temporal_end=temporal_end,
        max_results=max_files,
    )

    if not granules:
        click.echo("No granules found.")
        return

    click.echo(f"Found {len(granules)} files\n")

    downloader = DataDownloader(output_dir=Path(output_dir))

    click.echo(f"Downloading to: {output_dir}\n")

    results = downloader.download_batch(granules, overwrite=overwrite)

    successful = sum(1 for r in results if r.success)
    total_mb = sum(r.size_bytes for r in results if r.success) / 1024 / 1024

    click.echo("\n" + "=" * 50)
    click.echo("Download Complete")
    click.echo("=" * 50)
    click.echo(f"Successful: {successful}/{len(results)}")
    click.echo(f"Total size: {total_mb:.2f} MB")
    click.echo(f"Output directory: {output_dir}")


@cli.command()
@click.argument("collection_short_name")
def info(collection_short_name) -> None:
    """Get information about a data collection."""
    client = CMRClient()

    try:
        info = client.get_collection_info(collection_short_name)

        click.echo(f"\nCollection: {info.get('title', 'Unknown')}")
        click.echo(f"Short name: {collection_short_name}")
        click.echo("\nSummary:")
        click.echo(info.get("summary", "No summary available"))

    except ValueError as e:
        click.echo(f"Error: {e}", err=True)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()

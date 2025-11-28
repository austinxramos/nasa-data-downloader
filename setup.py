from setuptools import setup, find_packages

setup(
    name="nasa-data-downloader",
    version="0.1.0",
    description="NASA Earth science data downloader with CMR API integration",
    author="Xavier Ramos",
    author_email="xramos2@illinois.edu",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
        "pydantic>=2.5.0",
        "click>=8.1.0",
        "tenacity>=8.2.0",
        "tqdm>=4.65.0",
    ],
    entry_points={
        "console_scripts": [
            "nasa-download=nasa_downloader.cli:main",
        ],
    },
    python_requires=">=3.9",
)

#!/usr/bin/env python3
"""
NSE SPAN File Downloader
Downloads daily SPAN risk-parameter files published by NSE Clearing (NSCCL)
for use with margin calculation tools like marginism.
"""

import os
import zipfile
import requests
from datetime import date, timedelta
from pathlib import Path
import logging
from typing import Optional
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

# NSE SPAN file URL patterns — tried in order until one succeeds.
# Format: nsccl.YYYYMMDD.s.zip  (contains nsccl.YYYYMMDD.s.spn inside)
SPAN_URL_PATTERNS = [
    "https://archives.nseindia.com/archives/nsccl/mwpl/nsccl.{date}.s.zip",
    "https://www.nseclearing.in/NSEClearing/downloadFile?filePath=/NSCCL/SPAN/nsccl.{date}.s.zip",
]

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/zip,application/octet-stream,*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseclearing.in/",
}


class SPANDownloader:
    """Downloads and caches NSE SPAN files for offline margin calculation."""

    def __init__(self, download_dir: str = "span_files"):
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(exist_ok=True)

        retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
        adapter = HTTPAdapter(max_retries=retry)
        self.session = requests.Session()
        self.session.headers.update(_HEADERS)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def download_span_file(self, for_date: Optional[date] = None) -> Optional[Path]:
        """Download SPAN file for *for_date* (defaults to today).

        Returns the local path to the extracted .spn file, or None if
        every URL pattern fails.
        """
        if for_date is None:
            for_date = date.today()

        date_str = for_date.strftime("%Y%m%d")
        local_spn = self.download_dir / f"nsccl.{date_str}.s.spn"

        if local_spn.exists():
            logger.info(f"Using cached SPAN file: {local_spn}")
            return local_spn

        for pattern in SPAN_URL_PATTERNS:
            url = pattern.format(date=date_str)
            spn = self._try_download(url, date_str, local_spn)
            if spn:
                return spn

        logger.error(f"Could not download SPAN file for {for_date}")
        return None

    def download_with_fallback(
        self,
        for_date: Optional[date] = None,
        lookback_days: int = 5,
    ) -> Optional[Path]:
        """Try *for_date* then step back through recent weekdays.

        Falls back to the newest locally-cached file if every attempt fails.
        """
        if for_date is None:
            for_date = date.today()

        for offset in range(lookback_days + 1):
            d = for_date - timedelta(days=offset)
            if d.weekday() >= 5:  # skip Saturday (5) and Sunday (6)
                continue
            spn = self.download_span_file(d)
            if spn:
                return spn

        return self.find_latest_local()

    def find_latest_local(self) -> Optional[Path]:
        """Return the most recently downloaded .spn file, or None."""
        files = sorted(self.download_dir.glob("nsccl.*.s.spn"), reverse=True)
        return files[0] if files else None

    def list_local_files(self):
        """Return all locally cached .spn files sorted newest-first."""
        return sorted(self.download_dir.glob("nsccl.*.s.spn"), reverse=True)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _try_download(self, url: str, date_str: str, dest_spn: Path) -> Optional[Path]:
        logger.info(f"Trying SPAN URL: {url}")
        try:
            resp = self.session.get(url, timeout=90, stream=True)
            if resp.status_code != 200:
                logger.debug(f"HTTP {resp.status_code} for {url}")
                return None

            content_type = resp.headers.get("content-type", "")
            if "text/html" in content_type:
                logger.debug(f"Got HTML instead of file from {url}")
                return None

            zip_path = self.download_dir / f"nsccl.{date_str}.s.zip"
            with open(zip_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    f.write(chunk)

            spn = self._extract_spn(zip_path, dest_spn)
            zip_path.unlink(missing_ok=True)
            if spn:
                logger.info(f"SPAN file saved: {spn}")
            return spn

        except Exception as exc:
            logger.warning(f"Download failed ({url}): {exc}")
            return None

    def _extract_spn(self, zip_path: Path, dest_spn: Path) -> Optional[Path]:
        try:
            with zipfile.ZipFile(zip_path, "r") as z:
                spn_names = [n for n in z.namelist() if n.lower().endswith(".spn")]
                if not spn_names:
                    logger.warning(f"No .spn file inside {zip_path.name}")
                    return None
                data = z.read(spn_names[0])
            dest_spn.write_bytes(data)
            return dest_spn
        except zipfile.BadZipFile:
            logger.warning(f"{zip_path.name} is not a valid ZIP (site may have returned HTML)")
            return None
        except Exception as exc:
            logger.warning(f"Extraction failed: {exc}")
            return None

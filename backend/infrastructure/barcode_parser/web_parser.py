"""Barcode parser that scrapes disai.org.

Single Responsibility: only web-scraping logic for barcode lookup.
Liskov Substitution: drop-in for any BarcodeParserInterface.
"""
import asyncio
from typing import Dict, Optional

import aiohttp
from bs4 import BeautifulSoup

from backend.infrastructure.barcode_parser.interfaces import BarcodeParserInterface


class DisaiBarcodeParser(BarcodeParserInterface):
    """Scrapes https://ru.disai.org/ for product names by barcode."""

    def __init__(self) -> None:
        self._session: Optional[aiohttp.ClientSession] = None
        self._semaphore = asyncio.Semaphore(1)
        self._cache: Dict[int, Optional[str]] = {}
        self._headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:145.0) "
                "Gecko/20100101 Firefox/145.0"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3",
            "Content-Type": "application/x-www-form-urlencoded",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Sec-GPC": "1",
            "Priority": "u=0, i",
        }

    async def _ensure_session(self) -> None:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(headers=self._headers)

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def parse(self, barcode: int) -> Optional[str]:
        if barcode in self._cache:
            return self._cache[barcode]

        async with self._semaphore:
            await self._ensure_session()
            data = {"search_query": str(barcode)}
            result: Optional[str] = None

            async with self._session.post("https://ru.disai.org/", data=data) as response:
                text = await response.text(encoding="utf-8")
                soup = BeautifulSoup(text, "html.parser")

                tables = soup.find_all("table")
                for table in tables:
                    header_row = table.find("tr", {"bgcolor": "#525252"})
                    if header_row:
                        headers = header_row.find_all("td")
                        for i, header in enumerate(headers):
                            if (
                                "Варианты" in header.get_text()
                                and "наименования" in header.get_text()
                            ):
                                data_rows = table.find_all("tr", {"bgcolor": "#e0e8f2"})
                                for row in data_rows:
                                    cells = row.find_all("td")
                                    if len(cells) > i:
                                        result = cells[i].get_text(strip=True)
                                        break
                                if result:
                                    break

            await asyncio.sleep(0.1)
            self._cache[barcode] = result
            return result

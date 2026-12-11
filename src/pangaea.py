# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Access to PANGAEA: search, download, and parse heterogeneous sediment datasets.

PANGAEA serves each dataset as a text file with a metadata block and a tab separated table.
The metadata block carries a Parameter(s) line in which every column is described as

    Aluminium [mg/kg] (Al)

that is, full name, unit in brackets, and the short name the table uses as its header. That line is
the whole reason this project is possible: it lets a downloader recover the element and its unit
without a hand-written mapping per dataset.
"""
from __future__ import annotations

import io
import json
import time
import urllib.error
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

SEARCH = "https://www.pangaea.de/advanced/search.php"
TEXTFILE = "https://doi.pangaea.de/{doi}?format=textfile"
USER_AGENT = "sedchem/0.1 (research software; contact via repository)"


@dataclass
class Dataset:
    doi: str
    title: str
    text: str = ""
    params: dict[str, dict] = field(default_factory=dict)
    header: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    meta: dict[str, str] = field(default_factory=dict)


def _get(url: str, timeout: int = 90, attempts: int = 4) -> str:
    """Fetch with backoff. PANGAEA intermittently closes connections under load, and a
    retry recovers most of those; a hard failure is usually a genuinely missing DOI."""
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
            break
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in (400, 404):
                raise
            time.sleep(1.5 * (attempt + 1))
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    else:
        raise last if last else RuntimeError("unreachable")
    return _decode(raw)
    return None


def _decode(raw: bytes) -> str:
    for enc in ("utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def search(query: str, count: int = 50, offset: int = 0) -> dict:
    """Search PANGAEA. Returns the raw JSON, whose 'results' carry URIs like doi:10.1594/PANGAEA.123."""
    url = SEARCH + "?" + urllib.parse.urlencode({"q": query, "count": count, "offset": offset})
    return json.loads(_get(url))


def search_dois(query: str, limit: int = 200, page: int = 100) -> list[str]:
    """Collect dataset DOIs for a query, paging until the limit is reached."""
    out: list[str] = []
    offset = 0
    while len(out) < limit:
        n = min(page, limit - len(out))
        try:
            payload = search(query, count=n, offset=offset)
        except Exception:
            break
        results = payload.get("results") or []
        if not results:
            break
        for r in results:
            uri = r.get("URI") or ""
            if uri.startswith("doi:"):
                out.append(uri[4:])
        if len(results) < n:
            break
        offset += n
    return out


PARAM_RE = re.compile(r"([^*(]+?)\s*\[([^\]]*)\]\s*\(([^)]*)\)")


def parse(text: str, doi: str = "", title: str = "") -> Dataset:
    """Split a PANGAEA text file into metadata, a parameter map, and rows."""
    ds = Dataset(doi=doi, title=title, text=text)
    if not text:
        return ds

    end = text.find("*/")
    block = text[:end] if end >= 0 else ""
    body = text[end + 2:] if end >= 0 else text

    # Keys look like "Parameter(s):" at the start of a line; anything else is a continuation
    # of the previous value, which is how PANGAEA wraps long parameter lists.
    key = None
    for line in block.splitlines():
        m = re.match(r"^([A-Z][A-Za-z()/ ]{2,30}):\s*(.*)$", line)
        if m:
            key = m.group(1).strip()
            ds.meta[key] = m.group(2).strip()
        elif key and line.strip():
            ds.meta[key] = (ds.meta[key] + " " + line.strip()).strip()

    params_line = ds.meta.get("Parameter(s)", "")
    for chunk in params_line.split("*"):
        m = PARAM_RE.search(chunk)
        if m:
            full, unit, short = (s.strip() for s in m.groups())
            ds.params[short] = {"name": full, "unit": unit}

    lines = [ln for ln in body.splitlines() if ln.strip()]
    if not lines:
        return ds
    ds.header = lines[0].split("\t")
    # The header itself carries "Al [mg/kg]", so parameters can be recovered from it even
    # when the metadata block is missing or truncated.
    for col in ds.header:
        m = re.match(r"^(.+?)\s*\[([^\]]*)\]$", col.strip())
        if m and m.group(1) not in ds.params:
            ds.params[m.group(1).strip()] = {"name": m.group(1).strip(), "unit": m.group(2).strip()}
    for ln in lines[1:]:
        parts = ln.split("\t")
        if len(parts) == len(ds.header):
            ds.rows.append(parts)
    return ds


def download(doi: str, timeout: int = 120) -> Dataset:
    text = _get(TEXTFILE.format(doi=doi), timeout=timeout)
    return parse(text, doi=doi)

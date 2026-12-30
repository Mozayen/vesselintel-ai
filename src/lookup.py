"""Shared lookup decisions for the terminal and the map."""

from dataclasses import dataclass
import re

from src import vessel_api
from src.position import normalize_position


@dataclass(frozen=True)
class Candidate:
    name: str
    kind: str
    identifier: str

    @property
    def label(self):
        return f"{self.name} | {self.kind.upper()} {self.identifier}"


@dataclass(frozen=True)
class Search:
    candidates: tuple[Candidate, ...]
    more: bool = False
    needs_choice: bool = False


def search(query):
    """A number or unique exact name can go directly to a position."""
    query = query.strip()
    if not query:
        raise ValueError("Enter a vessel name, IMO or MMSI.")
    if re.match(r"(?i)^(?:bearer\s|vessel_api_key\s*=|[a-f0-9]{48,}$)", query):
        raise ValueError("Keep credentials in .env. Search with a vessel name or ID.")
    if query.isdigit():
        for kind in ("imo", "mmsi"):
            if vessel_api.valid_id(query, kind):
                return Search((Candidate("", kind, query),))
        raise ValueError("Use a seven-digit IMO or nine-digit MMSI.")

    rows, more = vessel_api.search_vessels(query)
    candidates = tuple(
        Candidate("".join(c for c in str(name) if c.isprintable()).strip(), kind, identifier)
        for name, kind, identifier in rows
    )
    exact = len(candidates) == 1 and candidates[0].name.casefold() == query.casefold()
    return Search(candidates, more=more, needs_choice=more or not exact)


def position(candidate):
    data = vessel_api.get_vessel_position(candidate.identifier, candidate.kind)
    return normalize_position(data, candidate.identifier, candidate.kind)


def navigation_status(report):
    if report.get("status"):
        return report["status"]
    code = report.get("nav_status")
    if code is None:
        return "Unavailable"
    return {0: "Under way using engine", 1: "At anchor", 5: "Moored"}.get(
        code, f"AIS code {code}"
    )

"""Loading and validation of the PAE school universe.

The source spreadsheet has Spanish headers with accents. Headers and
``Sostenimiento`` values are matched after removing accents, case and extra
whitespace. Problems are reported, never silently dropped.
"""

from __future__ import annotations

import logging
import unicodedata
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

PAE_SOSTENIMIENTO = ("Fiscal", "Fiscomisional", "Municipal")
# Generous bounding box around Imbabura province (degrees).
IMBABURA_BBOX = {"lat": (0.0, 0.95), "lon": (-79.3, -77.7)}
OUTPUT_COLUMNS = ("amie", "name", "canton", "parish", "lat", "lon", "precision")

# Normalized source header -> canonical column, with the original header for messages.
_COLUMNS = {
    "amie": ("amie", "AMIE"),
    "nombre de la institucion": ("name", "Nombre de la Institución"),
    "canton": ("canton", "Cantón"),
    "parroquia": ("parish", "Parroquia"),
    "sostenimiento": ("sostenimiento", "Sostenimiento"),
    "latitud": ("lat", "Latitud"),
    "longitud": ("lon", "Longitud"),
    "precision": ("precision", "Precisión"),
}
_OPTIONAL = {"precision"}


class DataValidationError(ValueError):
    """The school data cannot be used as it is."""


def normalize_text(value: Any) -> str:
    """Lower-case, accent-free, single-spaced text (empty for missing values)."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.casefold().split())


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename the known source headers to canonical column names."""
    rename: dict[Any, str] = {}
    for column in df.columns:
        match = _COLUMNS.get(normalize_text(column))
        if match and match[0] not in rename.values():
            rename[column] = match[0]
    found = set(rename.values())
    missing = [header for canonical, header in _COLUMNS.values() if canonical not in found and canonical not in _OPTIONAL]
    if missing:
        raise DataValidationError(
            f"missing required column(s): {', '.join(missing)}; found: {', '.join(map(str, df.columns))}"
        )
    return df.rename(columns=rename)


def filter_pae(df: pd.DataFrame, allowed: Iterable[str] = PAE_SOSTENIMIENTO) -> pd.DataFrame:
    """Keep rows whose ``sostenimiento`` is one of ``allowed`` (ignoring case and accents)."""
    allowed_norm = {normalize_text(value) for value in allowed}
    mask = df["sostenimiento"].map(normalize_text).isin(allowed_norm)
    return df.loc[mask].copy()


def _clean_text(series: pd.Series) -> pd.Series:
    return series.map(lambda v: "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v).strip())


def _to_float(series: pd.Series) -> pd.Series:
    if series.dtype == object or pd.api.types.is_string_dtype(series):
        series = series.astype(str).str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(series, errors="coerce").astype(float)


def validate_schools(
    df: pd.DataFrame,
    expected_count: int | None = None,
    bbox: dict[str, tuple[float, float]] = IMBABURA_BBOX,
) -> list[str]:
    """Raise ``DataValidationError`` on fatal problems; return non-fatal warnings."""
    errors: list[str] = []
    no_code = df["amie"] == ""
    if no_code.any():
        errors.append(f"{int(no_code.sum())} row(s) without an AMIE code (rows {list(df.index[no_code])})")
    null = df["lat"].isna() | df["lon"].isna()
    if null.any():
        errors.append("null or non-numeric coordinates for AMIE: " + ", ".join(df.loc[null, "amie"]))
    (lat_min, lat_max), (lon_min, lon_max) = bbox["lat"], bbox["lon"]
    inside = df["lat"].between(lat_min, lat_max) & df["lon"].between(lon_min, lon_max)
    outside = ~null & ~inside
    if outside.any():
        rows = df.loc[outside]
        listed = ", ".join(f"{a} ({lat:.5f}, {lon:.5f})" for a, lat, lon in zip(rows["amie"], rows["lat"], rows["lon"]))
        errors.append(
            f"coordinates outside the Imbabura bounding box lat {lat_min}..{lat_max}, "
            f"lon {lon_min}..{lon_max}: {listed}"
        )
    duplicated = df["amie"].duplicated(keep=False) & ~no_code
    if duplicated.any():
        errors.append("duplicate AMIE codes: " + ", ".join(sorted(set(df.loc[duplicated, "amie"]))))
    if errors:
        raise DataValidationError("school data failed validation:\n- " + "\n- ".join(errors))

    warnings: list[str] = []
    if expected_count is not None and len(df) != expected_count:
        message = f"expected {expected_count} PAE schools but found {len(df)}; all rows are kept"
        logger.warning(message)
        warnings.append(message)
    return warnings


def prepare_schools(
    raw: pd.DataFrame,
    allowed: Iterable[str] = PAE_SOSTENIMIENTO,
    expected_count: int | None = None,
    bbox: dict[str, tuple[float, float]] = IMBABURA_BBOX,
) -> pd.DataFrame:
    """Standardize, filter to the PAE universe, validate and sort by AMIE."""
    df = standardize_columns(raw)
    total = len(df)
    df = filter_pae(df, allowed)
    logger.info("PAE filter kept %d of %d institutions", len(df), total)
    out = pd.DataFrame(
        {
            "amie": _clean_text(df["amie"]),
            "name": _clean_text(df["name"]),
            "canton": _clean_text(df["canton"]),
            "parish": _clean_text(df["parish"]),
            "lat": _to_float(df["lat"]),
            "lon": _to_float(df["lon"]),
            "precision": _clean_text(df["precision"]) if "precision" in df else "",
        },
        columns=list(OUTPUT_COLUMNS),
    )
    validate_schools(out, expected_count, bbox)
    return out.sort_values("amie", kind="stable").reset_index(drop=True)


def load_schools(
    path: str | Path,
    sheet: str | int = 0,
    allowed: Iterable[str] = PAE_SOSTENIMIENTO,
    expected_count: int | None = None,
) -> pd.DataFrame:
    """Read the institutions spreadsheet and return the clean PAE schools."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"institutions file not found: {path}")
    raw = pd.read_excel(path, sheet_name=sheet)
    return prepare_schools(raw, allowed, expected_count)

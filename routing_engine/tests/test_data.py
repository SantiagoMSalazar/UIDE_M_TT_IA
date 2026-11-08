import logging

import pandas as pd
import pytest

from pae_routing.data import (
    OUTPUT_COLUMNS,
    DataValidationError,
    filter_pae,
    load_schools,
    normalize_text,
    prepare_schools,
    standardize_columns,
)

PAE = ("Fiscal", "Fiscomisional", "Municipal")


def raw_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "AMIE": ["10H00003", "10H00001", " 10H00002 ", "10H00004", "10H00005"],
            "Nombre de la Institución": ["Escuela C", "Escuela A", "Escuela B", "Escuela D", "Escuela E"],
            "Provincia": ["IMBABURA"] * 5,
            "Cantón": ["IBARRA", "OTAVALO", "COTACACHI", "URCUQUÍ", "PIMAMPIRO"],
            "Parroquia": ["SAN FRANCISCO", "JORDÁN", "SAGRARIO", "URCUQUÍ", "PIMAMPIRO"],
            "Sostenimiento": ["Fiscal", "PARTICULAR", "fiscomisional ", "Municipal", "Particular"],
            "Latitud": [0.35, 0.23, 0.30, 0.48, 0.39],
            "Longitud": [-78.12, -78.26, -78.27, -78.20, -77.94],
            "Precisión": ["Alta", "Alta", "Media", "Aproximada", "Alta"],
        }
    )


def test_normalize_text_strips_accents_case_and_spaces():
    assert normalize_text("  Precisión ") == "precision"
    assert normalize_text("NOMBRE DE LA   INSTITUCIÓN") == "nombre de la institucion"
    assert normalize_text(None) == ""


def test_standardize_columns_matches_accented_and_plain_headers():
    raw = raw_frame().rename(columns={"Nombre de la Institución": "NOMBRE DE LA INSTITUCION", "Cantón": "Canton"})
    out = standardize_columns(raw)
    for column in ("amie", "name", "canton", "parish", "sostenimiento", "lat", "lon", "precision"):
        assert column in out.columns


def test_standardize_columns_reports_missing_columns():
    raw = raw_frame().drop(columns=["Latitud"])
    with pytest.raises(DataValidationError, match="Latitud"):
        standardize_columns(raw)


def test_filter_pae_ignores_case_accents_and_whitespace():
    out = filter_pae(standardize_columns(raw_frame()), PAE)
    assert sorted(out["amie"].str.strip()) == ["10H00002", "10H00003", "10H00004"]


def test_prepare_schools_returns_clean_sorted_frame():
    out = prepare_schools(raw_frame(), PAE, expected_count=3)
    assert list(out.columns) == list(OUTPUT_COLUMNS)
    assert list(out["amie"]) == ["10H00002", "10H00003", "10H00004"]
    assert list(out.index) == [0, 1, 2]
    assert out["lat"].dtype == float


def test_null_coordinate_is_an_error():
    raw = raw_frame()
    raw.loc[0, "Latitud"] = None
    with pytest.raises(DataValidationError, match="10H00003"):
        prepare_schools(raw, PAE)


def test_coordinate_outside_imbabura_is_an_error():
    raw = raw_frame()
    raw.loc[3, "Longitud"] = -80.5
    with pytest.raises(DataValidationError, match="10H00004"):
        prepare_schools(raw, PAE)


def test_duplicate_amie_is_an_error():
    raw = raw_frame()
    raw.loc[3, "AMIE"] = "10H00003"
    with pytest.raises(DataValidationError, match="10H00003"):
        prepare_schools(raw, PAE)


def test_unexpected_count_warns_but_keeps_rows(caplog):
    with caplog.at_level(logging.WARNING):
        out = prepare_schools(raw_frame(), PAE, expected_count=229)
    assert len(out) == 3
    assert "229" in caplog.text


def test_load_schools_reads_excel_sheet(tmp_path):
    path = tmp_path / "schools.xlsx"
    with pd.ExcelWriter(path) as writer:
        raw_frame().to_excel(writer, sheet_name="Instituciones Imbabura", index=False)
        pd.DataFrame({"x": [1]}).to_excel(writer, sheet_name="Resumen", index=False)
    out = load_schools(path, "Instituciones Imbabura", PAE, expected_count=3)
    assert list(out["amie"]) == ["10H00002", "10H00003", "10H00004"]
    assert out.loc[2, "canton"] == "URCUQUÍ"

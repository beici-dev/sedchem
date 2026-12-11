# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 beici-dev
"""Tests that pin down the decisions the harmoniser makes.

These are not smoke tests. Each one corresponds to a failure mode that was observed in the real
archive: a unit error, a quality-control column sitting next to the measurement, pore water hiding
among the sediments, and a header with a note after the unit.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import harmonise
import pangaea


def make_dataset(header, rows, coverage="LATITUDE: 10.0 * LONGITUDE: 20.0"):
    ds = pangaea.Dataset(doi="10.1594/PANGAEA.TEST", title="test")
    ds.header = header
    ds.rows = rows
    ds.meta = {"Coverage": coverage, "Parameter(s)": ""}
    return ds


def test_header_with_note_is_parsed():
    base, unit, note = harmonise.parse_header("Li [mg/kg] (LOQ=0.18)")
    assert base == "Li"
    assert unit == "mg/kg"
    assert "LOQ" in note


def test_quality_control_column_is_dropped():
    assert harmonise.is_qc("(average measured values NIST-)")
    assert harmonise.is_qc("(std dev)")
    # a limit of quantification describes the measurement, not a replicate
    assert not harmonise.is_qc("(LOQ=0.18)")


def test_quality_control_column_does_not_reach_the_table():
    ds = make_dataset(
        ["Depth sed [m]", "Al [mg/kg]", "Al [mg/kg] (average measured values NIST-)"],
        [["0.1", "80000", "999999"], ["0.2", "82000", "999999"]])
    frame, why = harmonise.harmonise(ds)
    assert why == "ok"
    assert set(frame.species) == {"Al"}
    assert frame.value.max() == 82000


def test_pore_water_is_rejected():
    ds = make_dataset(
        ["Depth sed [m]", "Br- [mmol/l]", "Cl- [mmol/l]", "S [mmol/l]"],
        [["0.1", "0.8", "560", "28"]])
    frame, why = harmonise.harmonise(ds)
    assert frame.empty
    assert "solution" in why


def test_percent_reported_as_ppm_is_corrected():
    # a column labelled ppm holding weight percent: iron around 3 should become 30,000 ppm
    ds = make_dataset(
        ["Depth sed [m]", "Al [mg/kg]", "Fe [mg/kg]"],
        [["0.1", "8.0", "3.0"], ["0.2", "8.2", "3.1"], ["0.3", "7.9", "2.9"]])
    frame, why = harmonise.harmonise(ds)
    assert why == "ok"
    fe = frame[frame.species == "Fe"].value
    assert fe.median() > 20000, fe.median()
    assert fe.median() < 40000


def test_plausible_values_are_left_alone():
    # calcium at 16 wt% is a carbonate sediment, not a unit error
    ds = make_dataset(
        ["Depth sed [m]", "Al [mg/kg]", "Ca [mg/kg]"],
        [["0.1", "31000", "160000"], ["0.2", "32000", "161000"], ["0.3", "30000", "159000"]])
    frame, why = harmonise.harmonise(ds)
    ca = frame[frame.species == "Ca"].value
    assert 150000 < ca.median() < 170000


def test_detection_limit_is_kept_as_a_value():
    assert harmonise.clean_number("<0.01") == 0.01
    assert np.isnan(harmonise.clean_number(""))


def test_coordinates_come_from_the_metadata():
    ds = make_dataset(["Depth sed [m]", "Al [mg/kg]"], [["0.1", "80000"]],
                      coverage="LATITUDE: -25.551000 * LONGITUDE: 33.203000")
    frame, _ = harmonise.harmonise(ds)
    assert frame.lat.iloc[0] == pytest.approx(-25.551)
    assert frame.lon.iloc[0] == pytest.approx(33.203)

def test_cleaning_changes_the_tail_not_the_median():
    """Guards the sensitivity result in the README: the centre is stable, the tail is not.

    If a future change to the calibration starts moving medians, this fails, which is the signal
    that the corrections have become large enough to reshape the distribution rather than fix units.
    """
    import pathlib as _p
    import pandas as _pd
    import sys as _s

    _s.path.insert(0, str(_p.Path(__file__).resolve().parent.parent / "src"))
    import analysis
    import sensitivity

    root = _p.Path(__file__).resolve().parent.parent
    frame = _pd.read_parquet(root / "data" / "sediment_long.parquet")
    cal = _pd.read_csv(root / "out" / "calibration_log.csv")

    table, pairs = sensitivity.compare(frame, cal)
    # medians move by at most about 1.9 in absolute terms, against a tail that moves by a factor
    # of twenty; the test asserts the ratio, not an absolute threshold
    assert table["median_change"].abs().max() < 2.5
    assert pairs["raw"][1] > 2 * pairs["corrected"][1]     # the tail count at least doubles

def test_corrections_do_not_silently_flatten_neighbour_contrasts():
    """The limitation documented in the README, pinned so a change to the calibration is noticed.

    A reader objected that moving suspect columns onto a plausible window could compress real
    geographic differences. The measurable form of that risk is the gap between a corrected dataset
    and an uncorrected neighbour. If a future change makes the correction pull neighbours much
    harder, this fails, and the README claim no longer holds.
    """
    import pathlib as _p
    import pandas as _pd
    import sys as _s

    _s.path.insert(0, str(_p.Path(__file__).resolve().parent.parent / "src"))
    import neighbour_risk

    root = _p.Path(__file__).resolve().parent.parent
    frame = _pd.read_parquet(root / "data" / "sediment_long.parquet")
    calibration = _pd.read_csv(root / "out" / "calibration_log.csv")

    table = neighbour_risk.neighbour_shift(frame, calibration)
    assert len(table) > 30
    # the median shift toward the neighbour stays small: well under a decade
    assert table.change.median() > -0.6
    assert abs(table.log10_gap_after.median()) < 2.0

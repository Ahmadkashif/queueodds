import datetime as dt

import pytest
from helpers import project, workbook

from queueodds.features import NAMES, Snapshot
from queueodds.queue import process, read, station, technology, voltage
from queueodds.train import person_years

D = dt.date


def test_names_for_the_same_place_match():
    assert station("Devers Substation 230kV Bus") == station("DEVERS 500 kV Switchyard") == "devers"
    assert station("Dairyland-Mendota 115 kV Line") == "dairyland mendota"
    assert voltage("Tesla Sub 230kV Bus E") == 230 and voltage("Somewhere") is None


def test_a_battery_added_to_a_generator_does_not_change_its_type():
    assert technology(["Solar", "Battery"]) == technology(["Battery", "Solar", None]) == "solar"
    assert technology(["Battery"]) == "battery" and technology([None]) == "other"


@pytest.mark.parametrize("name, kind", [("C14", "cluster"), ("TC", "cluster"), ("SGIP-TC", "fast"), ("ISP", "fast"),
                                        ("Serial LGIP", "serial"), (None, "serial")])  # fmt: skip
def test_study_process(name, kind):
    assert process(name) == kind


def test_reading_a_report(tmp_path):
    rows = [project("1", "active", D(2020, 1, 1)), project("2", "operating", D(2010, 1, 1), D(2015, 6, 1)),
            project("3", "withdrawn", D(2010, 1, 1), D(2012, 6, 1)), project("4", "withdrawn", D(2004, 1, 1)),
            project("5", "operating", D(2010, 1, 1), D(2009, 1, 1))]  # fmt: skip
    got, day, dropped = read(workbook(tmp_path / "q.xlsx", rows))
    assert [p["id"] for p in got] == ["1", "2", "3"] and day == D(2026, 12, 30)
    assert dropped == {"operating": 1, "withdrawn": 1}  # no date, or an end before the start
    assert got[1]["end"] == D(2015, 6, 1) and got[0]["lead"] == pytest.approx(4, abs=0.01)


def test_wrong_workbook_is_refused(tmp_path):
    import openpyxl

    openpyxl.Workbook().save(tmp_path / "x.xlsx")
    with pytest.raises(ValueError, match="not a California ISO queue report"):
        read(tmp_path / "x.xlsx")


def records(tmp_path, rows):
    return read(workbook(tmp_path / "q.xlsx", rows))[0]


def test_a_snapshot_does_not_see_later_events(tmp_path):
    a = project("1", "active", D(2012, 1, 1))
    early = [a, project("2", "active", D(2012, 2, 1)), project("3", "active", D(2012, 3, 1))]
    late = [a, project("2", "withdrawn", D(2012, 2, 1), D(2018, 1, 1)), project("3", "operating", D(2012, 3, 1), D(2017, 1, 1)),
            project("4", "active", D(2019, 1, 1))]  # fmt: skip
    seen = [Snapshot(records(tmp_path, r), D(2016, 1, 1)) for r in (early, late)]
    x = [s.features(s.waiting[0]) for s in seen]
    assert x[0] == x[1] and len(x[0]) == len(NAMES)
    after = Snapshot(records(tmp_path, late), D(2020, 1, 1))
    named = dict(zip(NAMES, after.features(after.waiting[0]), strict=True))
    assert named["built before at the same station"] > 0 and named["withdrawn before at the same station"] > 0


def test_training_uses_only_years_that_have_finished(tmp_path):
    ps = records(tmp_path, [project("1", "withdrawn", D(2009, 1, 1), D(2015, 9, 1))])
    # The withdrawal in September 2015 is not known on 1 July 2015.
    assert sum(r[2] for r in person_years(ps, D(2015, 7, 1))) == 0
    assert sum(r[2] for r in person_years(ps, D(2016, 1, 1))) == 1
    assert sum(r[2] for r in person_years(ps, D(2020, 1, 1))) == 2  # two half-year rows see the same event

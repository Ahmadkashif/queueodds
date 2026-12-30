import csv
import datetime as dt
import io
import json
import math
import os
import re

import pytest
from helpers import invented_queue, project, workbook

from queueodds import demo, metrics
from queueodds.cli import main
from queueodds.demo import CROWD, MADE_UP
from queueodds.features import NAMES
from queueodds.model import DATA, load, score
from queueodds.odds import outlook, yearly
from queueodds.train import run


def test_three_outcomes_always_add_up_to_one():
    models = load()
    last = (0.0, 0.0)
    for built, gone, left in outlook(models, MADE_UP, 0, CROWD, 10):
        assert built + gone + left == pytest.approx(1) and 0 <= left <= 1
        assert built >= last[0] and gone >= last[1]
        last = (built, gone)


def test_two_large_yearly_risks_are_scaled_to_fit():
    sure = {"bias": 3.0, "weight": [0.0], "mean": [0.0], "scale": [1.0], "fill": [0.0]}
    built, gone = yearly({"built": sure, "withdrawn": sure}, [1.0])
    assert built + gone == pytest.approx(1) and built == gone


def test_reasons_add_up_to_the_score():
    m = load()["built"]
    p, pushes = score(m, [None] * len(NAMES))
    assert math.log(p / (1 - p)) == pytest.approx(m["bias"] + sum(pushes))


def test_training_finds_a_planted_signal(tmp_path):
    r = run(workbook(tmp_path / "q.xlsx", invented_queue()), tmp_path / "out")
    ways = r["operating"]["ways"]
    assert ways["model"]["auc"] > 0.8 and ways["model"]["auc"] > ways["waiting time only"]["auc"] + 0.1
    assert ways["model"]["brier"] < r["operating"]["brier_best_constant"]


def test_metrics_on_known_answers():
    y = [1, 0, 1, 0]
    assert metrics.auc([4, 3, 2, 1], y) == 0.75 and metrics.brier([1, 0, 1, 0], y) == 0
    assert metrics.interval(metrics.auc, [(y, [4, 3, 2, 1], [4, 3, 2, 1])], rounds=40) == [0, 0]


def test_recorded_results_admit_the_gain_is_unproven():
    r = json.loads((DATA / "results.json").read_text())
    low, high = r["operating"]["auc_gain_95"]
    assert low < 0 < high
    assert "barely helped" in (DATA / "page.html").read_text()
    assert sum(b[2] for b in r["operating"]["calibration"]) == sum(t["waiting"] for t in r["tests"])


def queue_file(tmp_path):
    return workbook(tmp_path / "q.xlsx", invented_queue(300) + [
        project("SCE-1", "active", dt.date(2024, 1, 1), Utility="SCE")])  # fmt: skip


def test_rank_command(tmp_path, capsys):
    assert main(["rank", "--queue", queue_file(tmp_path)]) == 0
    out = capsys.readouterr()
    rows = list(csv.DictReader(io.StringIO(out.out)))
    chance = [float(r["built in 5 years"]) for r in rows]
    assert chance == sorted(chance, reverse=True) and "2026-12-30" in out.err
    assert "MADE UP" not in out.out  # project names are not repeated
    assert main(["rank", "--queue", queue_file(tmp_path), "--utility", "sce"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 2


@pytest.mark.parametrize("args, message", [(["--utility", "NOPE"], "no waiting projects"), (["--top", "0"], "1 or more")])
def test_bad_arguments_are_explained(args, message, tmp_path, capsys):
    assert main(["rank", "--queue", queue_file(tmp_path), *args]) == 2
    assert message in capsys.readouterr().err


def test_wrong_files_are_explained(tmp_path, capsys):
    fake = tmp_path / "fake.xlsx"
    fake.write_text("hello")
    for path, message in ((str(fake), "not an Excel workbook"), (__file__, "not an .xlsx"), ("gone.xlsx", "gone.xlsx")):
        assert main(["rank", "--queue", path]) == 2
        assert message in capsys.readouterr().err


def test_demo_is_self_contained_and_labelled(tmp_path):
    out = tmp_path / "p.html"
    text = demo.run(out)
    page = out.read_text()
    assert not re.search(r"""(src|href)=|https?://|@import|url\(""", page)
    assert "Recorded results" in text and "made-up" in text and "made up" in page and "California ISO" in page


def test_no_queue_records_are_shipped():
    assert sorted(p.name for p in DATA.iterdir()) == ["model.json", "page.html", "results.json"]


@pytest.mark.skipif("QUEUE_REPORT" not in os.environ, reason="set QUEUE_REPORT to the 2026-12-30 queue report to repeat the real test")
def test_published_results_repeat_on_the_real_file(tmp_path):
    got = run(os.environ["QUEUE_REPORT"], tmp_path)
    want = json.loads((DATA / "results.json").read_text())
    for s in ("operating", "withdrawn"):
        assert got[s]["ways"]["model"]["auc"] == pytest.approx(want[s]["ways"]["model"]["auc"], abs=0.002)

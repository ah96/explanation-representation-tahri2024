"""The reported numbers of the user studies, computed from the reported means and standard deviations."""

from pathlib import Path

import pytest

from explanation_representation.evaluate_studies import load_groups, report
from explanation_representation.statistics import anova, tukey

STUDIES = Path(__file__).resolve().parents[1] / "data" / "studies"


@pytest.fixture(scope="module")
def groups():
    return load_groups(STUDIES / "main_study.csv")


def test_the_analysis_of_variance_is_the_reported_one(groups):
    a = anova(groups)
    assert (a.df_between, a.df_within) == (2, 153)
    assert a.ss_between == pytest.approx(5.342, abs=0.005)
    assert a.ss_within == pytest.approx(36.390, abs=0.005)
    assert a.f == pytest.approx(11.231, abs=0.01)
    assert a.p < 0.001


@pytest.mark.parametrize("pair, mean, t, p", [
    (("visual_textual", "textual"), 0.453, 4.738, 0.0), (("visual_textual", "visual"), 0.237, 2.476, 0.038),
    (("textual", "visual"), -0.216, -2.261, 0.064)])
def test_the_post_hoc_test_is_the_reported_one(groups, pair, mean, t, p):
    d = next(d for d in tukey(groups) if (d.first, d.second) == pair)
    assert d.mean == pytest.approx(mean, abs=0.0005)
    assert d.se == pytest.approx(0.096, abs=0.0005)
    assert d.t == pytest.approx(t, abs=0.005)
    assert d.p == pytest.approx(p, abs=0.0011)


def test_the_report_has_both_studies():
    text = report(STUDIES)
    assert "Pilot study" in text and "Main study" in text

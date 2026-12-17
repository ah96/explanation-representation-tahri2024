"""Prints the results of the two user studies.

    ros2 run explanation_representation evaluate_studies

The means and standard deviations are those of the publication, in ``data/studies``.
The analysis of variance and the post hoc test of the main study are computed from them.
"""

from __future__ import annotations

import csv
from pathlib import Path

from ament_index_python.packages import get_package_share_directory

from .schemes import PILOT_SCHEMES
from .statistics import Group, anova, tukey


def _rows(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def load_groups(path: Path) -> list[Group]:
    return [Group(r["representation"], int(r["n"]), float(r["mean"]), float(r["sd"])) for r in _rows(path)]


def _p(p: float) -> str:
    return "< .001" if p < 0.001 else f"= {p:.3f}".replace("0.", ".", 1)


def report(folder: Path) -> str:
    lines = ["Pilot study: share of participants who ranked a scheme best"]
    for row in _rows(folder / "pilot_ranking.csv"):
        scheme = PILOT_SCHEMES[int(row["scenario"])]
        lines.append(f"  scenario {row['scenario']}  {scheme.colours:<17} path as {scheme.path:<7} "
                     f"{row['ranked_best_percent']:>3} %")
    lines += ["", "Pilot study: satisfaction with scenario 6 where it was ranked best"]
    lines += [f"  {r['question']}  M = {r['mean']}  SD = {r['sd']}" for r in _rows(folder / "pilot_satisfaction.csv")]
    groups = load_groups(folder / "main_study.csv")
    lines += ["", "Main study: satisfaction"]
    lines += [f"  {g.name:<15} N = {g.n}  M = {g.mean:.3f}  SD = {g.sd:.3f}" for g in groups]
    a = anova(groups)
    lines += ["", "Main study: one-way analysis of variance",
              f"  condition  SS = {a.ss_between:6.3f}  df = {a.df_between:3d}  MS = {a.ms_between:.3f}  "
              f"F = {a.f:.3f}  p {_p(a.p)}",
              f"  residuals  SS = {a.ss_within:6.3f}  df = {a.df_within:3d}  MS = {a.ms_within:.3f}",
              "", "Main study: Tukey's post hoc test"]
    lines += [f"  {d.first:<15} {d.second:<9} difference = {d.mean:6.3f}  SE = {d.se:.3f}  t = {d.t:6.3f}  p {_p(d.p)}"
              for d in tukey(groups)]
    return "\n".join(lines)


def main() -> None:
    print(report(Path(get_package_share_directory("explanation_representation")) / "data" / "studies"))


if __name__ == "__main__":
    main()

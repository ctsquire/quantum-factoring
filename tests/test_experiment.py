"""Tests for the command-line wrapper, with the quantum simulator stubbed out."""

from __future__ import annotations

import pytest

from quantum_factoring import experiment
from quantum_factoring.experiment import (
    _as_ints,
    build_parser,
    format_report,
    main,
    summarise,
)


def test_summarise_counts_and_success_rate() -> None:
    summary = summarise(7, [0, 64, 64, 128, 192, 192, 192, 0])
    assert summary.shots == 8
    assert summary.counts == {0: 2, 64: 2, 128: 1, 192: 3}
    assert [o.measurement for o in summary.outcomes] == [0, 64, 128, 192]
    assert summary.successful_shots == 5  # 64 and 192 succeed


def test_format_report_mentions_factors_and_rate() -> None:
    report = format_report(summarise(7, [64, 128]))
    assert "15 = 3 x 5" in report
    assert "no factors (retry)" in report
    assert "1/2 shots (50%)" in report


def test_as_ints_validates_results() -> None:
    assert _as_ints([1, 2, 3]) == [1, 2, 3]
    with pytest.raises(TypeError):
        _as_ints((1, 2))
    with pytest.raises(TypeError):
        _as_ints([1, "2"])
    with pytest.raises(TypeError):
        _as_ints([True])


def test_estimate_phases_validates_arguments() -> None:
    with pytest.raises(ValueError, match="base"):
        experiment.estimate_phases(5, 10)
    with pytest.raises(ValueError, match="shots"):
        experiment.estimate_phases(7, 0)


def test_parser_rejects_non_coprime_base() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["experiment", "--base", "5"])


def test_main_experiment_prints_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(experiment, "estimate_phases", lambda base, shots: [64] * shots)
    assert main(["experiment", "--base", "7", "--shots", "4"]) == 0
    assert "4/4 shots (100%)" in capsys.readouterr().out


def test_main_factor_prints_factors(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(experiment, "factor", lambda: (3, 5))
    assert main(["factor"]) == 0
    assert capsys.readouterr().out.strip() == "15 = 3 x 5"

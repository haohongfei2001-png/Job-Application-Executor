"""Regression coverage for preserving paused/terminal application plans."""

import pytest

from executor.audit import AuditStore
from executor.models import ApplicationPlan, ApplicationStage
from executor.recovery import recover_execution


@pytest.mark.parametrize(
    "stage",
    [
        ApplicationStage.SUBMITTED,
        ApplicationStage.VERIFIED,
        ApplicationStage.CANCELLED,
        ApplicationStage.BLOCKED,
        ApplicationStage.NEEDS_USER_INPUT,
        ApplicationStage.NEEDS_USER_ACTION,
        ApplicationStage.READY_TO_SUBMIT,
    ],
)
def test_recovery_preserves_paused_or_terminal_plan(tmp_path, monkeypatch, stage):
    monkeypatch.setattr("executor.audit.ROOT", tmp_path / "applications")

    def unexpected_runner(*args, **kwargs):
        pytest.fail("Recovery attempted to reopen a paused or terminal application")

    monkeypatch.setattr("executor.recovery.ApplicationExecutor", unexpected_runner)
    plan = ApplicationPlan(
        execution_id="preservation-fixture",
        target_url="https://example.test/apply",
        site_id="generic_web",
        stage=stage,
        metadata={"fixture_evidence": "preserve-original"},
    )
    path = AuditStore(plan.execution_id).save_plan(plan)
    original = path.read_bytes()

    recovered = recover_execution(plan.execution_id, tmp_path / "missing-profile.json")

    assert recovered.model_dump() == plan.model_dump()
    assert path.read_bytes() == original

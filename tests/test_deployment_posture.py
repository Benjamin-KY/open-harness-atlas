"""N/A inference scores must not determine independent deployment posture."""

import pytest

from scripts.compute_deployment_posture import classify


@pytest.mark.parametrize(
    "description",
    [
        "Claude Code requires an account",
        "Docker deployment",
        "A policy-only control",
    ],
)
def test_non_inference_preserves_declared_posture(description):
    posture, confidence, signals = classify(
        {
            "id": "control",
            "category": "governance",
            "model_agnostic_score": None,
            "model_interface": "model-independent",
            "deployment_posture": "local-first",
            "description": description,
        }
    )
    assert posture == "local-first"
    assert confidence < 0.7
    assert "mas-not-applicable" in signals


def test_non_inference_does_not_invent_posture():
    with pytest.raises(ValueError, match="explicit deployment posture"):
        classify({"id": "control", "model_agnostic_score": None})

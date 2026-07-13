from app.schemas.analysis import AnalysisResponse


def test_analysis_schema_is_strict_at_root() -> None:
    schema = AnalysisResponse.model_json_schema()

    assert schema["additionalProperties"] is False


def test_analysis_response_validates_expected_payload() -> None:
    payload = {
        "swimmer_detected": True,
        "stroke": "freestyle",
        "overall_summary": "Body line is stable, with visible breathing timing issues.",
        "confidence": 0.72,
        "video_quality": {
            "usable": True,
            "confidence": 0.8,
            "issues": ["No underwater view."],
        },
        "findings": [
            {
                "phase": "breathing",
                "issue": "Head appears to lift during breathing.",
                "evidence": "Frames show the head rising above the body line.",
                "severity": "medium",
                "correction": "Rotate with the body and keep one goggle near the water.",
            }
        ],
        "drills": [
            {
                "name": "Bubble-bubble-breathe",
                "objective": "Improve exhale timing.",
                "instructions": ["Exhale continuously in the water.", "Rotate to breathe without lifting."],
                "priority": "medium",
            }
        ],
        "safety_notes": ["Use coach supervision for major technique changes."],
        "next_analysis_suggestions": ["Capture a side view and an underwater view."],
    }

    result = AnalysisResponse.model_validate(payload)

    assert result.stroke == "freestyle"


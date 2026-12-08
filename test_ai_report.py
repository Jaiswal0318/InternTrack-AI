"""
test_ai_report.py — pytest tests for ai_report.py

Run with:  pytest test_ai_report.py -v

The IBM watsonx.ai SDK is never called for real — ModelInference is
monkeypatched so these tests run without credentials or network access.
"""

import os
import types
import sys

import pytest


# ── Mock the SDK before importing ai_report ───────────────────────────────────

@pytest.fixture(autouse=True)
def mock_sdk(monkeypatch):
    """Replace ibm_watsonx_ai.foundation_models.ModelInference with a stub."""
    fake_pkg = types.ModuleType("ibm_watsonx_ai")
    fake_fm  = types.ModuleType("ibm_watsonx_ai.foundation_models")

    class FakeModelInference:
        def __init__(self, model_id, credentials, project_id):
            self.model_id   = model_id
            self.credentials = credentials
            self.project_id  = project_id

        def generate_text(self, prompt):
            return "**Summary**\nTest summary.\n**Tasks Completed**\n- Task\n**Total Hours**\n2.0\n**Next Steps**\n- Next"

    fake_fm.ModelInference = FakeModelInference
    fake_pkg.foundation_models = fake_fm
    monkeypatch.setitem(sys.modules, "ibm_watsonx_ai", fake_pkg)
    monkeypatch.setitem(sys.modules, "ibm_watsonx_ai.foundation_models", fake_fm)

    # Force re-import with the mock in place
    sys.modules.pop("ai_report", None)


@pytest.fixture
def valid_env(monkeypatch):
    """Set all required env vars to dummy values."""
    monkeypatch.setenv("WATSONX_APIKEY",     "test-key")
    monkeypatch.setenv("WATSONX_URL",        "https://test.ml.cloud.ibm.com")
    monkeypatch.setenv("WATSONX_PROJECT_ID", "test-project")
    monkeypatch.setenv("WATSONX_MODEL_ID",   "ibm/granite-test")


@pytest.fixture
def sample_entries():
    return [
        {"date": "2026-12-02", "task": "Wrote unit tests", "hours": 2.5, "notes": "auth module"},
        {"date": "2026-12-03", "task": "Code review",      "hours": 1.0, "notes": ""},
        {"date": "2026-12-05", "task": "Documentation",    "hours": 1.5, "notes": "README update"},
    ]


# ── generate_report: missing env vars ────────────────────────────────────────

class TestMissingEnvVars:
    def test_missing_all_vars_returns_error_string(self, monkeypatch, sample_entries):
        for v in ["WATSONX_APIKEY", "WATSONX_URL", "WATSONX_PROJECT_ID", "WATSONX_MODEL_ID"]:
            monkeypatch.delenv(v, raising=False)
        import ai_report
        result = ai_report.generate_report(sample_entries)
        assert "environment variables are not set" in result

    def test_names_missing_vars_in_message(self, monkeypatch, sample_entries):
        for v in ["WATSONX_APIKEY", "WATSONX_URL", "WATSONX_PROJECT_ID", "WATSONX_MODEL_ID"]:
            monkeypatch.delenv(v, raising=False)
        import ai_report
        result = ai_report.generate_report(sample_entries)
        assert "WATSONX_APIKEY" in result

    def test_partial_missing_still_errors(self, monkeypatch, sample_entries):
        monkeypatch.setenv("WATSONX_APIKEY", "key")
        for v in ["WATSONX_URL", "WATSONX_PROJECT_ID", "WATSONX_MODEL_ID"]:
            monkeypatch.delenv(v, raising=False)
        import ai_report
        result = ai_report.generate_report(sample_entries)
        assert "environment variables are not set" in result


# ── generate_report: empty entries ───────────────────────────────────────────

class TestEmptyEntries:
    def test_empty_list_returns_error_string(self, valid_env):
        import ai_report
        result = ai_report.generate_report([])
        assert "No entries" in result


# ── generate_report: success path ────────────────────────────────────────────

class TestGenerateReportSuccess:
    def test_returns_string(self, valid_env, sample_entries):
        import ai_report
        result = ai_report.generate_report(sample_entries)
        assert isinstance(result, str)

    def test_result_is_not_empty(self, valid_env, sample_entries):
        import ai_report
        result = ai_report.generate_report(sample_entries)
        assert result.strip() != ""

    def test_model_called_with_correct_credentials(self, valid_env, sample_entries, monkeypatch):
        """Verify ModelInference receives the env var values."""
        captured = {}

        import ai_report
        OriginalModel = sys.modules["ibm_watsonx_ai.foundation_models"].ModelInference

        class CapturingModel(OriginalModel):
            def __init__(self, **kwargs):
                captured.update(kwargs)
                super().__init__(**kwargs)

        monkeypatch.setattr(
            sys.modules["ibm_watsonx_ai.foundation_models"],
            "ModelInference",
            CapturingModel,
        )
        sys.modules.pop("ai_report", None)
        import ai_report as ar2
        ar2.generate_report(sample_entries)
        assert captured.get("project_id") == "test-project"
        assert captured.get("credentials", {}).get("apikey") == "test-key"


# ── _build_prompt ─────────────────────────────────────────────────────────────

class TestBuildPrompt:
    def test_contains_all_tasks(self, sample_entries):
        import ai_report
        prompt = ai_report._build_prompt(sample_entries)
        assert "Wrote unit tests" in prompt
        assert "Code review" in prompt
        assert "Documentation" in prompt

    def test_contains_total_hours(self, sample_entries):
        import ai_report
        prompt = ai_report._build_prompt(sample_entries)
        assert "Total hours logged: 5.0" in prompt

    def test_notes_included_when_present(self, sample_entries):
        import ai_report
        prompt = ai_report._build_prompt(sample_entries)
        assert "auth module" in prompt
        assert "README update" in prompt

    def test_empty_notes_not_appended(self, sample_entries):
        import ai_report
        prompt = ai_report._build_prompt(sample_entries)
        # "Code review" entry has no notes — no trailing dash for it
        assert "Code review (1.0 hrs) —" not in prompt

    def test_contains_required_sections(self, sample_entries):
        import ai_report
        prompt = ai_report._build_prompt(sample_entries)
        for section in ["**Summary**", "**Tasks Completed**", "**Total Hours**", "**Next Steps**"]:
            assert section in prompt

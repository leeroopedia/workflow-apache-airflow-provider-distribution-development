"""Tests for provider structure validation."""

import pytest
import yaml
from pathlib import Path

from src.testing.structure_checker import StructureChecker
from src.scaffolding.generator import ProviderScaffolder


class TestStructureChecker:
    """Tests for StructureChecker."""

    @pytest.fixture
    def scaffolded_provider(self, tmp_path: Path) -> Path:
        """Create a scaffolded provider for testing."""
        scaffolder = ProviderScaffolder("test_svc", "Test Service")
        return scaffolder.generate(str(tmp_path))

    def test_scaffolded_provider_passes(self, scaffolded_provider: Path) -> None:
        """Test that a freshly scaffolded provider passes structure checks."""
        checker = StructureChecker(scaffolded_provider)
        report = checker.check()
        assert report.is_valid, f"Failures: {report.failures}"

    def test_missing_provider_yaml_fails(self, tmp_path: Path) -> None:
        """Test that missing provider.yaml is detected."""
        (tmp_path / "src").mkdir()
        (tmp_path / "tests").mkdir()
        (tmp_path / "pyproject.toml").write_text("[project]\nname='test'")

        checker = StructureChecker(tmp_path)
        report = checker.check()
        assert not report.is_valid
        assert any("provider.yaml" in f for f in report.failures)

    def test_missing_src_directory_fails(self, tmp_path: Path) -> None:
        """Test that missing src/ directory is detected."""
        (tmp_path / "tests").mkdir()
        (tmp_path / "provider.yaml").write_text("package-name: test")
        (tmp_path / "pyproject.toml").write_text("[project]\nname='test'")

        checker = StructureChecker(tmp_path)
        report = checker.check()
        assert not report.is_valid
        assert any("src" in f for f in report.failures)

    def test_report_summary_format(self, scaffolded_provider: Path) -> None:
        """Test that report summary is properly formatted."""
        checker = StructureChecker(scaffolded_provider)
        report = checker.check()
        summary = report.summary()

        assert "Structure Check:" in summary
        assert "Passed:" in summary
        assert "Failed:" in summary
        assert "Warnings:" in summary

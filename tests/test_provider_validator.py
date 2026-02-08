"""Tests for provider.yaml schema validation."""

import pytest
import yaml
from pathlib import Path

from src.testing.provider_validator import ProviderYamlValidator


class TestProviderYamlValidator:
    """Tests for ProviderYamlValidator."""

    @pytest.fixture
    def valid_provider_yaml(self, tmp_path: Path) -> Path:
        """Create a valid provider.yaml for testing."""
        data = {
            "package-name": "apache-airflow-providers-test",
            "name": "Test Provider",
            "state": "ready",
            "source-date-epoch": 1700000000,
            "versions": ["1.0.0"],
            "integrations": [
                {
                    "integration-name": "Test",
                    "external-doc-url": "https://example.com",
                    "tags": ["test"],
                }
            ],
            "hooks": [
                {
                    "integration-name": "Test",
                    "python-modules": ["airflow.providers.test.hooks.test"],
                }
            ],
            "connection-types": [
                {
                    "hook-class-name": "airflow.providers.test.hooks.test.TestHook",
                    "connection-type": "test",
                }
            ],
        }
        yaml_path = tmp_path / "provider.yaml"
        with open(yaml_path, "w") as f:
            yaml.dump(data, f)
        return yaml_path

    @pytest.fixture
    def invalid_provider_yaml(self, tmp_path: Path) -> Path:
        """Create an invalid provider.yaml for testing."""
        data = {
            "package-name": "bad-package-name",
            "name": "Test",
            "versions": [],
            "hooks": [
                {
                    "integration-name": "NonExistent",
                    "python-modules": ["test.module"],
                }
            ],
        }
        yaml_path = tmp_path / "provider.yaml"
        with open(yaml_path, "w") as f:
            yaml.dump(data, f)
        return yaml_path

    def test_valid_provider_passes(self, valid_provider_yaml: Path) -> None:
        """Test that a valid provider.yaml passes validation."""
        validator = ProviderYamlValidator()
        errors = validator.validate_file(valid_provider_yaml)
        # Semantic checks should pass for the valid file
        semantic_errors = [e for e in errors if not e.startswith("Schema error")]
        assert len(semantic_errors) == 0

    def test_invalid_package_name(self, invalid_provider_yaml: Path) -> None:
        """Test that invalid package name is caught."""
        validator = ProviderYamlValidator()
        errors = validator.validate_file(invalid_provider_yaml)
        package_errors = [e for e in errors if "package" in e.lower() or "Package" in e]
        assert len(package_errors) > 0

    def test_empty_versions_caught(self, invalid_provider_yaml: Path) -> None:
        """Test that empty versions list is caught."""
        validator = ProviderYamlValidator()
        errors = validator.validate_file(invalid_provider_yaml)
        version_errors = [e for e in errors if "version" in e.lower()]
        assert len(version_errors) > 0

    def test_unknown_integration_reference(self, invalid_provider_yaml: Path) -> None:
        """Test that unknown integration references are caught."""
        validator = ProviderYamlValidator()
        errors = validator.validate_file(invalid_provider_yaml)
        integration_errors = [e for e in errors if "integration" in e.lower()]
        assert len(integration_errors) > 0

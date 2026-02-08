"""Tests for the provider scaffolding generator."""

import pytest
import yaml
from pathlib import Path

from src.scaffolding.generator import ProviderScaffolder


class TestProviderScaffolder:
    """Tests for ProviderScaffolder."""

    def test_generate_creates_directory_structure(self, tmp_path: Path) -> None:
        """Test that scaffold creates the expected directory tree."""
        scaffolder = ProviderScaffolder("test_service", "Test Service")
        output = scaffolder.generate(str(tmp_path))

        assert output.exists()
        assert (output / "provider.yaml").exists()
        assert (output / "pyproject.toml").exists()
        assert (output / "src" / "airflow" / "providers" / "test_service").is_dir()
        assert (output / "tests" / "unit").is_dir()

    def test_generate_creates_component_directories(self, tmp_path: Path) -> None:
        """Test that requested components get their own directories."""
        scaffolder = ProviderScaffolder(
            "test_service",
            "Test Service",
            components=["hooks", "operators", "sensors", "triggers"],
        )
        output = scaffolder.generate(str(tmp_path))
        src_root = output / "src" / "airflow" / "providers" / "test_service"

        assert (src_root / "hooks").is_dir()
        assert (src_root / "operators").is_dir()
        assert (src_root / "sensors").is_dir()
        assert (src_root / "triggers").is_dir()

    def test_provider_yaml_content(self, tmp_path: Path) -> None:
        """Test that generated provider.yaml has correct structure."""
        scaffolder = ProviderScaffolder("my_api", "My API")
        output = scaffolder.generate(str(tmp_path))

        with open(output / "provider.yaml") as f:
            data = yaml.safe_load(f)

        assert data["package-name"] == "apache-airflow-providers-my-api"
        assert data["name"] == "My API"
        assert data["state"] == "ready"
        assert "1.0.0" in data["versions"]
        assert len(data.get("hooks", [])) > 0
        assert len(data.get("operators", [])) > 0
        assert len(data.get("sensors", [])) > 0

    def test_provider_yaml_connection_types(self, tmp_path: Path) -> None:
        """Test that connection types reference the correct hook class."""
        scaffolder = ProviderScaffolder("my_db", "My Database")
        output = scaffolder.generate(str(tmp_path))

        with open(output / "provider.yaml") as f:
            data = yaml.safe_load(f)

        conn_types = data.get("connection-types", [])
        assert len(conn_types) == 1
        assert conn_types[0]["connection-type"] == "my_db"
        assert "MyDbHook" in conn_types[0]["hook-class-name"]

    def test_pyproject_toml_content(self, tmp_path: Path) -> None:
        """Test that generated pyproject.toml has correct content."""
        scaffolder = ProviderScaffolder("test_svc", "Test SVC")
        output = scaffolder.generate(str(tmp_path))

        content = (output / "pyproject.toml").read_text()
        assert "apache-airflow-providers-test-svc" in content
        assert "hatchling" in content
        assert "apache_airflow_provider" in content

    def test_hook_stub_is_generated(self, tmp_path: Path) -> None:
        """Test that hook stub file is generated with class definition."""
        scaffolder = ProviderScaffolder("example", "Example")
        output = scaffolder.generate(str(tmp_path))

        hook_file = (
            output / "src" / "airflow" / "providers" / "example" / "hooks" / "example.py"
        )
        assert hook_file.exists()
        content = hook_file.read_text()
        assert "class ExampleHook" in content
        assert "def get_conn" in content
        assert "def test_connection" in content

    def test_class_name_generation(self) -> None:
        """Test PascalCase conversion for class names."""
        scaffolder = ProviderScaffolder("my_cool_service", "My Cool Service")
        assert scaffolder._to_class_name() == "MyCoolService"

    def test_no_triggers_when_not_requested(self, tmp_path: Path) -> None:
        """Test that triggers are not scaffolded when not in components."""
        scaffolder = ProviderScaffolder(
            "basic", "Basic", components=["hooks", "operators"]
        )
        output = scaffolder.generate(str(tmp_path))
        src_root = output / "src" / "airflow" / "providers" / "basic"

        assert not (src_root / "triggers").exists()

        with open(output / "provider.yaml") as f:
            data = yaml.safe_load(f)
        assert "triggers" not in data

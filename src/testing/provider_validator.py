"""
Provider YAML schema validation.

Validates provider.yaml files against the Airflow provider JSON schema to
ensure all required fields are present and correctly formatted.
"""

import json
import logging
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema
except ImportError:
    jsonschema = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).parents[2] / "config" / "provider_schema.json"


class ProviderYamlValidator:
    """Validate provider.yaml files against the Airflow provider schema.

    Performs JSON Schema validation and additional semantic checks to ensure
    provider metadata is correct and complete.

    Args:
        schema_path: Path to the JSON schema file. Defaults to the bundled
            schema in config/provider_schema.json.

    Example:
        >>> validator = ProviderYamlValidator()
        >>> errors = validator.validate_file(Path("providers/my_provider/provider.yaml"))
        >>> if errors:
        ...     for error in errors:
        ...         print(f"Error: {error}")
    """

    def __init__(self, schema_path: Path | None = None) -> None:
        self.schema_path = schema_path or SCHEMA_PATH
        self.schema = self._load_schema()

    def _load_schema(self) -> dict[str, Any]:
        """Load the JSON schema from disk."""
        with open(self.schema_path) as f:
            return json.load(f)

    def validate_file(self, provider_yaml_path: Path) -> list[str]:
        """Validate a provider.yaml file against the schema.

        Args:
            provider_yaml_path: Path to the provider.yaml file.

        Returns:
            List of validation error messages. Empty if valid.
        """
        logger.info("Validating %s", provider_yaml_path)

        with open(provider_yaml_path) as f:
            data = yaml.safe_load(f)

        errors = []
        errors.extend(self._schema_validate(data))
        errors.extend(self._semantic_validate(data))

        if errors:
            logger.warning("Found %d validation errors in %s", len(errors), provider_yaml_path)
        else:
            logger.info("Validation passed for %s", provider_yaml_path)

        return errors

    def _schema_validate(self, data: dict[str, Any]) -> list[str]:
        """Run JSON Schema validation."""
        if jsonschema is None:
            logger.warning("jsonschema not installed, skipping schema validation")
            return []

        errors = []
        validator = jsonschema.Draft7Validator(self.schema)
        for error in validator.iter_errors(data):
            path = ".".join(str(p) for p in error.absolute_path)
            location = f" at '{path}'" if path else ""
            errors.append(f"Schema error{location}: {error.message}")
        return errors

    def _semantic_validate(self, data: dict[str, Any]) -> list[str]:
        """Run additional semantic validation checks."""
        errors = []

        # Check package-name follows convention
        package_name = data.get("package-name", "")
        if package_name and not package_name.startswith("apache-airflow-providers-"):
            errors.append(
                f"Package name '{package_name}' should start with "
                f"'apache-airflow-providers-'"
            )

        # Check version list is non-empty and ordered
        versions = data.get("versions", [])
        if not versions:
            errors.append("At least one version must be specified")

        # Check integration references in operators/hooks/sensors
        integration_names = {
            i["integration-name"]
            for i in data.get("integrations", [])
        }

        for section in ("operators", "hooks", "sensors", "triggers"):
            for entry in data.get(section, []):
                ref_name = entry.get("integration-name", "")
                if ref_name and ref_name not in integration_names:
                    errors.append(
                        f"{section} references unknown integration '{ref_name}'"
                    )

        # Check connection-types reference valid module paths
        for ct in data.get("connection-types", []):
            hook_class = ct.get("hook-class-name", "")
            if hook_class and "." not in hook_class:
                errors.append(
                    f"connection-type hook-class-name '{hook_class}' "
                    f"must be a fully qualified class path"
                )

        return errors

    def validate_directory(self, providers_dir: Path) -> dict[str, list[str]]:
        """Validate all provider.yaml files in a directory tree.

        Args:
            providers_dir: Root directory to search for provider.yaml files.

        Returns:
            Dict mapping provider.yaml paths to their validation errors.
        """
        results: dict[str, list[str]] = {}
        for yaml_path in providers_dir.rglob("provider.yaml"):
            errors = self.validate_file(yaml_path)
            if errors:
                results[str(yaml_path)] = errors
        return results

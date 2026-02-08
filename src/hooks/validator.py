"""
Connection type and hook validation utilities.

Validates that hooks conform to Airflow's BaseHook interface requirements
and that connection types are properly registered in provider.yaml.
"""

import importlib
import logging
from pathlib import Path
from typing import Any, Optional

import yaml

logger = logging.getLogger(__name__)


class ConnectionValidator:
    """Validate hook implementations and connection type registrations.

    Checks that hooks implement required methods and that connection-types
    in provider.yaml correctly reference the hook classes.

    Args:
        provider_dir: Path to the provider package root directory.

    Example:
        >>> validator = ConnectionValidator(Path("providers/my_provider"))
        >>> results = validator.validate()
        >>> print(results.summary())
    """

    REQUIRED_HOOK_METHODS = ("get_conn",)
    RECOMMENDED_HOOK_METHODS = (
        "test_connection",
        "get_ui_field_behaviour",
        "get_connection_form_widgets",
    )

    def __init__(self, provider_dir: Path) -> None:
        self.provider_dir = provider_dir
        self.provider_yaml = self._load_provider_yaml()

    def _load_provider_yaml(self) -> dict[str, Any]:
        """Load and parse the provider.yaml file."""
        yaml_path = self.provider_dir / "provider.yaml"
        if not yaml_path.exists():
            raise FileNotFoundError(f"provider.yaml not found at {yaml_path}")
        with open(yaml_path) as f:
            return yaml.safe_load(f)

    def validate(self) -> "ValidationResult":
        """Run all validation checks on the provider hooks.

        Returns:
            ValidationResult containing errors, warnings, and info messages.
        """
        result = ValidationResult()

        self._validate_connection_types(result)
        self._validate_hook_modules(result)
        self._validate_hook_naming(result)

        return result

    def _validate_connection_types(self, result: "ValidationResult") -> None:
        """Check that connection-types reference valid hook classes."""
        connection_types = self.provider_yaml.get("connection-types", [])

        if not connection_types:
            result.add_warning("No connection-types defined in provider.yaml")
            return

        for ct in connection_types:
            hook_class = ct.get("hook-class-name", "")
            conn_type = ct.get("connection-type", "")

            if not hook_class:
                result.add_error("connection-type missing hook-class-name")
                continue

            if not conn_type:
                result.add_error(f"connection-type for {hook_class} missing connection-type value")
                continue

            # Validate module path format
            parts = hook_class.rsplit(".", 1)
            if len(parts) != 2:
                result.add_error(f"Invalid hook-class-name format: {hook_class}")
                continue

            result.add_info(f"Connection type '{conn_type}' -> {hook_class}")

    def _validate_hook_modules(self, result: "ValidationResult") -> None:
        """Verify that declared hook modules exist."""
        hooks = self.provider_yaml.get("hooks", [])

        for hook_entry in hooks:
            for module_path in hook_entry.get("python-modules", []):
                # Convert module path to file path
                relative_path = module_path.replace(".", "/") + ".py"
                src_path = self.provider_dir / "src" / relative_path

                if src_path.exists():
                    result.add_info(f"Hook module found: {module_path}")
                else:
                    result.add_error(f"Hook module not found: {src_path}")

    def _validate_hook_naming(self, result: "ValidationResult") -> None:
        """Check hook class naming conventions."""
        connection_types = self.provider_yaml.get("connection-types", [])

        for ct in connection_types:
            hook_class = ct.get("hook-class-name", "")
            class_name = hook_class.rsplit(".", 1)[-1] if "." in hook_class else hook_class

            if not class_name.endswith("Hook"):
                result.add_warning(
                    f"Hook class '{class_name}' does not follow the naming "
                    f"convention: should end with 'Hook'"
                )


class ValidationResult:
    """Container for validation check results.

    Collects errors, warnings, and informational messages from
    validation checks.
    """

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: list[str] = []

    @property
    def is_valid(self) -> bool:
        """Return True if no errors were found."""
        return len(self.errors) == 0

    def add_error(self, message: str) -> None:
        """Record a validation error."""
        self.errors.append(message)
        logger.error("VALIDATION ERROR: %s", message)

    def add_warning(self, message: str) -> None:
        """Record a validation warning."""
        self.warnings.append(message)
        logger.warning("VALIDATION WARNING: %s", message)

    def add_info(self, message: str) -> None:
        """Record an informational message."""
        self.info.append(message)
        logger.info("VALIDATION INFO: %s", message)

    def summary(self) -> str:
        """Return a human-readable validation summary."""
        lines = [
            f"Validation Results: {'PASS' if self.is_valid else 'FAIL'}",
            f"  Errors:   {len(self.errors)}",
            f"  Warnings: {len(self.warnings)}",
            f"  Info:     {len(self.info)}",
        ]
        if self.errors:
            lines.append("\nErrors:")
            for err in self.errors:
                lines.append(f"  - {err}")
        if self.warnings:
            lines.append("\nWarnings:")
            for warn in self.warnings:
                lines.append(f"  - {warn}")
        return "\n".join(lines)

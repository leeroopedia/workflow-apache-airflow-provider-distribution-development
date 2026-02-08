"""
Provider package structure validation.

Checks that the directory structure of a provider package conforms to the
standard layout expected by Airflow's provider discovery and build system.
"""

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


class StructureChecker:
    """Validate provider package directory structure.

    Ensures the provider follows the standard layout with required files
    and directories as documented in MANAGING_PROVIDERS_LIFECYCLE.rst.

    Args:
        provider_dir: Path to the provider package root directory.

    Example:
        >>> checker = StructureChecker(Path("providers/my_provider"))
        >>> report = checker.check()
        >>> print(report.summary())
    """

    REQUIRED_FILES = (
        "provider.yaml",
        "pyproject.toml",
    )

    REQUIRED_DIRECTORIES = (
        "src",
        "tests",
    )

    EXPECTED_DIRECTORIES = (
        "tests/unit",
        "docs",
    )

    def __init__(self, provider_dir: Path) -> None:
        self.provider_dir = provider_dir

    def check(self) -> "StructureReport":
        """Run all structure checks.

        Returns:
            StructureReport with findings from all checks.
        """
        report = StructureReport(str(self.provider_dir))

        self._check_required_files(report)
        self._check_required_directories(report)
        self._check_expected_directories(report)
        self._check_source_layout(report)
        self._check_init_files(report)
        self._check_component_alignment(report)

        return report

    def _check_required_files(self, report: "StructureReport") -> None:
        """Check presence of required files."""
        for filename in self.REQUIRED_FILES:
            path = self.provider_dir / filename
            if path.exists():
                report.add_pass(f"Required file found: {filename}")
            else:
                report.add_fail(f"Required file missing: {filename}")

    def _check_required_directories(self, report: "StructureReport") -> None:
        """Check presence of required directories."""
        for dirname in self.REQUIRED_DIRECTORIES:
            path = self.provider_dir / dirname
            if path.is_dir():
                report.add_pass(f"Required directory found: {dirname}")
            else:
                report.add_fail(f"Required directory missing: {dirname}")

    def _check_expected_directories(self, report: "StructureReport") -> None:
        """Check presence of expected (but not strictly required) directories."""
        for dirname in self.EXPECTED_DIRECTORIES:
            path = self.provider_dir / dirname
            if path.is_dir():
                report.add_pass(f"Expected directory found: {dirname}")
            else:
                report.add_warn(f"Expected directory missing: {dirname}")

    def _check_source_layout(self, report: "StructureReport") -> None:
        """Verify src-layout with proper namespace packages."""
        src_dir = self.provider_dir / "src" / "airflow" / "providers"
        if not src_dir.is_dir():
            report.add_fail("Source layout missing: src/airflow/providers/")
            return

        # Find provider package directories
        provider_dirs = [d for d in src_dir.iterdir() if d.is_dir() and not d.name.startswith("_")]
        if not provider_dirs:
            report.add_fail("No provider package found under src/airflow/providers/")
            return

        for pdir in provider_dirs:
            report.add_pass(f"Provider package found: {pdir.name}")

            # Check for __init__.py
            init_file = pdir / "__init__.py"
            if init_file.exists():
                report.add_pass(f"Package __init__.py found in {pdir.name}")
            else:
                report.add_warn(f"No __init__.py in {pdir.name} (namespace package?)")

    def _check_init_files(self, report: "StructureReport") -> None:
        """Check that Python package directories have __init__.py files."""
        src_dir = self.provider_dir / "src"
        if not src_dir.is_dir():
            return

        for py_file in src_dir.rglob("*.py"):
            if py_file.name == "__init__.py":
                continue
            package_dir = py_file.parent
            init_file = package_dir / "__init__.py"
            if not init_file.exists():
                report.add_warn(
                    f"Directory {package_dir.relative_to(self.provider_dir)} "
                    f"contains .py files but no __init__.py"
                )

    def _check_component_alignment(self, report: "StructureReport") -> None:
        """Check that components declared in provider.yaml have source files."""
        yaml_path = self.provider_dir / "provider.yaml"
        if not yaml_path.exists():
            return

        with open(yaml_path) as f:
            provider_data = yaml.safe_load(f)

        for section in ("operators", "hooks", "sensors", "triggers", "transfers"):
            entries = provider_data.get(section, [])
            for entry in entries:
                for module_path in entry.get("python-modules", []):
                    relative = module_path.replace(".", "/") + ".py"
                    source_file = self.provider_dir / "src" / relative
                    if source_file.exists():
                        report.add_pass(f"{section} module exists: {module_path}")
                    else:
                        report.add_fail(
                            f"{section} module declared in provider.yaml "
                            f"but not found: {source_file}"
                        )


class StructureReport:
    """Report of structure validation findings.

    Categorizes findings as pass, fail, or warn.
    """

    def __init__(self, provider_path: str) -> None:
        self.provider_path = provider_path
        self.passes: list[str] = []
        self.failures: list[str] = []
        self.warnings: list[str] = []

    @property
    def is_valid(self) -> bool:
        """Return True if no failures were found."""
        return len(self.failures) == 0

    def add_pass(self, message: str) -> None:
        """Record a passing check."""
        self.passes.append(message)

    def add_fail(self, message: str) -> None:
        """Record a failing check."""
        self.failures.append(message)
        logger.error("STRUCTURE FAIL: %s", message)

    def add_warn(self, message: str) -> None:
        """Record a warning."""
        self.warnings.append(message)
        logger.warning("STRUCTURE WARN: %s", message)

    def summary(self) -> str:
        """Return a human-readable summary."""
        status = "PASS" if self.is_valid else "FAIL"
        lines = [
            f"Structure Check: {status} ({self.provider_path})",
            f"  Passed:   {len(self.passes)}",
            f"  Failed:   {len(self.failures)}",
            f"  Warnings: {len(self.warnings)}",
        ]
        if self.failures:
            lines.append("\nFailures:")
            for f in self.failures:
                lines.append(f"  - {f}")
        if self.warnings:
            lines.append("\nWarnings:")
            for w in self.warnings:
                lines.append(f"  - {w}")
        return "\n".join(lines)

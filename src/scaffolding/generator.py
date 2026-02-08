"""
Provider package scaffolding generator.

Creates the directory structure, provider.yaml, pyproject.toml, and stub
source files for a new Apache Airflow provider distribution package.

Usage:
    from src.scaffolding.generator import ProviderScaffolder
    scaffolder = ProviderScaffolder("my_service", "My Service")
    scaffolder.generate("output/")
"""

import logging
import time
from pathlib import Path
from typing import Optional

import yaml
from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)


class ProviderScaffolder:
    """Generates a complete Airflow provider package scaffold.

    Creates the standard directory structure, metadata files, and stub
    implementations following the conventions defined in
    MANAGING_PROVIDERS_LIFECYCLE.rst.

    Args:
        provider_name: Short identifier (e.g., "my_service"). Used in
            directory names and Python module paths.
        display_name: Human-readable name (e.g., "My Service"). Used in
            documentation and provider.yaml metadata.
        components: Provider components to scaffold. Defaults to
            ["hooks", "operators", "sensors"].
        min_airflow_version: Minimum supported Airflow version.

    Example:
        >>> scaffolder = ProviderScaffolder("example_api", "Example API")
        >>> scaffolder.generate("output/")
    """

    STANDARD_COMPONENTS = ("hooks", "operators", "sensors", "triggers", "transfers")

    def __init__(
        self,
        provider_name: str,
        display_name: str,
        components: Optional[list[str]] = None,
        min_airflow_version: str = "3.0.0",
    ) -> None:
        self.provider_name = provider_name.lower().replace("-", "_")
        self.display_name = display_name
        self.components = components or ["hooks", "operators", "sensors"]
        self.min_airflow_version = min_airflow_version

        # Derived names
        self.package_name = f"apache-airflow-providers-{self.provider_name.replace('_', '-')}"
        self.module_path = f"airflow.providers.{self.provider_name}"

    def generate(self, output_dir: str) -> Path:
        """Generate the complete provider package scaffold.

        Args:
            output_dir: Root directory where the provider directory will be
                created.

        Returns:
            Path to the generated provider directory.
        """
        base = Path(output_dir) / self.provider_name
        logger.info("Scaffolding provider '%s' at %s", self.provider_name, base)

        self._create_directory_structure(base)
        self._generate_provider_yaml(base)
        self._generate_pyproject_toml(base)
        self._generate_source_stubs(base)
        self._generate_test_stubs(base)

        logger.info("Provider scaffold complete: %s", base)
        return base

    def _create_directory_structure(self, base: Path) -> None:
        """Create the standard provider directory tree."""
        src_root = base / "src" / "airflow" / "providers" / self.provider_name

        directories = [
            base,
            base / "src" / "airflow" / "providers",
            src_root,
            base / "tests" / "unit",
            base / "tests" / "integration",
            base / "tests" / "system",
            base / "docs",
        ]

        for component in self.components:
            if component in self.STANDARD_COMPONENTS:
                directories.append(src_root / component)
                directories.append(base / "tests" / "unit" / component)

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug("Created directory: %s", directory)

    def _generate_provider_yaml(self, base: Path) -> None:
        """Generate the provider.yaml metadata file."""
        provider_data = {
            "package-name": self.package_name,
            "name": self.display_name,
            "description": f"Apache Airflow provider for {self.display_name}",
            "state": "ready",
            "source-date-epoch": int(time.time()),
            "versions": ["1.0.0"],
            "integrations": [
                {
                    "integration-name": self.display_name,
                    "external-doc-url": f"https://example.com/{self.provider_name}",
                    "tags": [self.provider_name],
                }
            ],
        }

        # Add component sections
        if "hooks" in self.components:
            provider_data["hooks"] = [
                {
                    "integration-name": self.display_name,
                    "python-modules": [
                        f"{self.module_path}.hooks.{self.provider_name}",
                    ],
                }
            ]
            provider_data["connection-types"] = [
                {
                    "hook-class-name": (
                        f"{self.module_path}.hooks.{self.provider_name}"
                        f".{self._to_class_name()}Hook"
                    ),
                    "connection-type": self.provider_name,
                }
            ]

        if "operators" in self.components:
            provider_data["operators"] = [
                {
                    "integration-name": self.display_name,
                    "python-modules": [
                        f"{self.module_path}.operators.{self.provider_name}",
                    ],
                }
            ]

        if "sensors" in self.components:
            provider_data["sensors"] = [
                {
                    "integration-name": self.display_name,
                    "python-modules": [
                        f"{self.module_path}.sensors.{self.provider_name}",
                    ],
                }
            ]

        if "triggers" in self.components:
            provider_data["triggers"] = [
                {
                    "integration-name": self.display_name,
                    "python-modules": [
                        f"{self.module_path}.triggers.{self.provider_name}",
                    ],
                }
            ]

        yaml_path = base / "provider.yaml"
        with open(yaml_path, "w") as f:
            yaml.dump(provider_data, f, default_flow_style=False, sort_keys=False)
        logger.info("Generated provider.yaml: %s", yaml_path)

    def _generate_pyproject_toml(self, base: Path) -> None:
        """Generate the pyproject.toml build configuration."""
        content = f"""[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "{self.package_name}"
version = "1.0.0"
description = "Apache Airflow provider for {self.display_name}"
readme = "README.md"
license = "Apache-2.0"
requires-python = ">=3.10"
dependencies = [
    "apache-airflow>={self.min_airflow_version}",
]

[project.entry-points."apache_airflow_provider"]
provider_info = "{self.module_path}:get_provider_info"

[tool.hatch.build.targets.wheel]
packages = ["src/airflow"]
"""
        pyproject_path = base / "pyproject.toml"
        with open(pyproject_path, "w") as f:
            f.write(content)
        logger.info("Generated pyproject.toml: %s", pyproject_path)

    def _generate_source_stubs(self, base: Path) -> None:
        """Generate stub source files for each component."""
        src_root = base / "src" / "airflow" / "providers" / self.provider_name
        class_name = self._to_class_name()

        # __init__.py with get_provider_info
        init_content = f'''"""Apache Airflow provider for {self.display_name}."""

from pathlib import Path

import yaml


def get_provider_info() -> dict:
    """Return provider metadata from provider.yaml."""
    provider_yaml = Path(__file__).parents[4] / "provider.yaml"
    with open(provider_yaml) as f:
        return yaml.safe_load(f)
'''
        self._write_file(src_root / "__init__.py", init_content)

        # Hook stub
        if "hooks" in self.components:
            hook_content = f'''"""Hook for {self.display_name} integration."""

from __future__ import annotations

import logging
from typing import Any

from airflow.sdk.bases.hook import BaseHook

logger = logging.getLogger(__name__)


class {class_name}Hook(BaseHook):
    """Hook for interacting with {self.display_name}.

    Manages authentication and API client lifecycle for {self.display_name}.

    Args:
        conn_id: The Airflow connection ID to use for authentication.

    Example:
        >>> hook = {class_name}Hook(conn_id="{self.provider_name}_default")
        >>> client = hook.get_conn()
    """

    conn_name_attr = "conn_id"
    default_conn_name = "{self.provider_name}_default"
    conn_type = "{self.provider_name}"
    hook_name = "{self.display_name}"

    def __init__(self, conn_id: str = default_conn_name) -> None:
        super().__init__()
        self.conn_id = conn_id
        self._client: Any = None

    def get_conn(self) -> Any:
        """Establish and return a connection to {self.display_name}.

        Returns:
            API client or connection object for {self.display_name}.
        """
        if self._client is not None:
            return self._client

        connection = self.get_connection(self.conn_id)
        logger.info("Connecting to %s (host=%s)", self.hook_name, connection.host)

        # TODO: Initialize your API client here using connection attributes:
        #   connection.host, connection.login, connection.password,
        #   connection.port, connection.extra_dejson
        self._client = {{"host": connection.host, "login": connection.login}}
        return self._client

    @classmethod
    def get_ui_field_behaviour(cls) -> dict:
        """Customize the connection form in the Airflow UI."""
        return {{
            "hidden_fields": ["schema"],
            "relabeling": {{
                "login": "API Key",
                "password": "API Secret",
            }},
            "placeholders": {{
                "host": "https://api.example.com",
                "login": "your-api-key",
                "extra": '{{"timeout": 30}}',
            }},
        }}

    def test_connection(self) -> tuple[bool, str]:
        """Test the connection to {self.display_name}.

        Returns:
            Tuple of (success: bool, message: str).
        """
        try:
            self.get_conn()
            return True, f"Successfully connected to {self.display_name}"
        except Exception as e:
            return False, f"Connection failed: {{e}}"
'''
            self._write_file(src_root / "hooks" / "__init__.py", "")
            self._write_file(
                src_root / "hooks" / f"{self.provider_name}.py", hook_content
            )

        # Operator stub
        if "operators" in self.components:
            operator_content = f'''"""Operators for {self.display_name} integration."""

from __future__ import annotations

import logging
from typing import Any, Sequence

from airflow.sdk.bases.operator import BaseOperator

logger = logging.getLogger(__name__)


class {class_name}Operator(BaseOperator):
    """Execute an action on {self.display_name}.

    This operator connects to {self.display_name} and performs the specified
    action using the configured hook.

    Args:
        conn_id: The Airflow connection ID for {self.display_name}.
        action: The action to perform.
        parameters: Additional parameters for the action.

    Example:
        >>> task = {class_name}Operator(
        ...     task_id="run_action",
        ...     conn_id="{self.provider_name}_default",
        ...     action="process",
        ... )
    """

    template_fields: Sequence[str] = ("action", "parameters")
    ui_color = "#e8f0fe"

    def __init__(
        self,
        *,
        conn_id: str = "{self.provider_name}_default",
        action: str,
        parameters: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.conn_id = conn_id
        self.action = action
        self.parameters = parameters or {{}}

    def execute(self, context: Any) -> Any:
        """Execute the operator action.

        Args:
            context: Airflow task execution context.

        Returns:
            Result from the {self.display_name} action.
        """
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        hook = {class_name}Hook(conn_id=self.conn_id)
        client = hook.get_conn()

        logger.info(
            "Executing action '%s' on %s with parameters: %s",
            self.action,
            "{self.display_name}",
            self.parameters,
        )

        # TODO: Implement the actual action execution logic
        result = {{"action": self.action, "status": "executed", "params": self.parameters}}
        logger.info("Action '%s' completed successfully", self.action)
        return result
'''
            self._write_file(src_root / "operators" / "__init__.py", "")
            self._write_file(
                src_root / "operators" / f"{self.provider_name}.py",
                operator_content,
            )

        # Sensor stub
        if "sensors" in self.components:
            sensor_content = f'''"""Sensors for {self.display_name} integration."""

from __future__ import annotations

import logging
from typing import Any, Sequence

from airflow.sdk.bases.sensor import BaseSensorOperator

logger = logging.getLogger(__name__)


class {class_name}Sensor(BaseSensorOperator):
    """Wait for a condition on {self.display_name}.

    Polls {self.display_name} at the configured interval until the specified
    condition is met or timeout is reached.

    Args:
        conn_id: The Airflow connection ID for {self.display_name}.
        resource_id: Identifier of the resource to monitor.
        expected_status: The status to wait for.

    Example:
        >>> sensor = {class_name}Sensor(
        ...     task_id="wait_for_ready",
        ...     conn_id="{self.provider_name}_default",
        ...     resource_id="my-resource",
        ...     expected_status="ready",
        ... )
    """

    template_fields: Sequence[str] = ("resource_id", "expected_status")
    ui_color = "#d4edda"

    def __init__(
        self,
        *,
        conn_id: str = "{self.provider_name}_default",
        resource_id: str,
        expected_status: str = "ready",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.conn_id = conn_id
        self.resource_id = resource_id
        self.expected_status = expected_status

    def poke(self, context: Any) -> bool:
        """Check if the condition on {self.display_name} is met.

        Args:
            context: Airflow task execution context.

        Returns:
            True if the condition is met, False otherwise.
        """
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        hook = {class_name}Hook(conn_id=self.conn_id)
        client = hook.get_conn()

        logger.info(
            "Checking resource '%s' for status '%s'",
            self.resource_id,
            self.expected_status,
        )

        # TODO: Implement the actual status check logic
        # current_status = client.get_resource_status(self.resource_id)
        # return current_status == self.expected_status

        return False
'''
            self._write_file(src_root / "sensors" / "__init__.py", "")
            self._write_file(
                src_root / "sensors" / f"{self.provider_name}.py",
                sensor_content,
            )

        # Trigger stub
        if "triggers" in self.components:
            trigger_content = f'''"""Triggers for {self.display_name} integration."""

from __future__ import annotations

import logging
from typing import Any, AsyncIterator

from airflow.triggers.base import BaseTrigger, TriggerEvent

logger = logging.getLogger(__name__)


class {class_name}Trigger(BaseTrigger):
    """Async trigger for {self.display_name} condition monitoring.

    Watches for a condition on {self.display_name} without holding a
    worker slot. Used with deferrable operators.

    Args:
        conn_id: The Airflow connection ID for {self.display_name}.
        resource_id: Identifier of the resource to monitor.
        poll_interval: Seconds between checks.
    """

    def __init__(
        self,
        conn_id: str,
        resource_id: str,
        poll_interval: float = 10.0,
    ) -> None:
        super().__init__()
        self.conn_id = conn_id
        self.resource_id = resource_id
        self.poll_interval = poll_interval

    def serialize(self) -> tuple[str, dict[str, Any]]:
        """Serialize the trigger for storage."""
        return (
            "{self.module_path}.triggers.{self.provider_name}.{class_name}Trigger",
            {{
                "conn_id": self.conn_id,
                "resource_id": self.resource_id,
                "poll_interval": self.poll_interval,
            }},
        )

    async def run(self) -> AsyncIterator[TriggerEvent]:
        """Poll for the condition asynchronously.

        Yields:
            TriggerEvent when the condition is met.
        """
        import asyncio

        while True:
            # TODO: Implement async condition check
            logger.info("Trigger checking resource '%s'", self.resource_id)
            # If condition met:
            # yield TriggerEvent({{"status": "ready", "resource_id": self.resource_id}})
            # return
            await asyncio.sleep(self.poll_interval)
'''
            self._write_file(src_root / "triggers" / "__init__.py", "")
            self._write_file(
                src_root / "triggers" / f"{self.provider_name}.py",
                trigger_content,
            )

    def _generate_test_stubs(self, base: Path) -> None:
        """Generate test stubs for each component."""
        class_name = self._to_class_name()
        test_root = base / "tests"

        # conftest.py
        conftest_content = f'''"""Shared test fixtures for {self.display_name} provider tests."""

import pytest


@pytest.fixture
def mock_connection():
    """Create a mock Airflow connection for testing."""
    from unittest.mock import MagicMock

    conn = MagicMock()
    conn.host = "https://api.example.com"
    conn.login = "test-api-key"
    conn.password = "test-api-secret"
    conn.port = 443
    conn.extra_dejson = {{"timeout": 30}}
    return conn
'''
        self._write_file(test_root / "conftest.py", conftest_content)
        self._write_file(test_root / "__init__.py", "")
        self._write_file(test_root / "unit" / "__init__.py", "")

        if "hooks" in self.components:
            hook_test = f'''"""Unit tests for {class_name}Hook."""

from unittest.mock import patch, MagicMock
import pytest


class Test{class_name}Hook:
    """Tests for {class_name}Hook."""

    @patch("{self.module_path}.hooks.{self.provider_name}.BaseHook.get_connection")
    def test_get_conn(self, mock_get_connection, mock_connection):
        """Test that get_conn returns a client."""
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        mock_get_connection.return_value = mock_connection
        hook = {class_name}Hook(conn_id="test_conn")
        client = hook.get_conn()

        assert client is not None
        mock_get_connection.assert_called_once_with("test_conn")

    def test_test_connection_success(self):
        """Test successful connection test."""
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        hook = {class_name}Hook(conn_id="test_conn")
        hook.get_conn = MagicMock(return_value={{"connected": True}})

        success, message = hook.test_connection()
        assert success is True

    def test_test_connection_failure(self):
        """Test failed connection test."""
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        hook = {class_name}Hook(conn_id="test_conn")
        hook.get_conn = MagicMock(side_effect=Exception("Connection refused"))

        success, message = hook.test_connection()
        assert success is False
        assert "Connection refused" in message

    def test_ui_field_behaviour(self):
        """Test that UI field configuration is valid."""
        from {self.module_path}.hooks.{self.provider_name} import {class_name}Hook

        behaviour = {class_name}Hook.get_ui_field_behaviour()
        assert "hidden_fields" in behaviour
        assert "relabeling" in behaviour
        assert "placeholders" in behaviour
'''
            self._write_file(test_root / "unit" / "hooks" / "__init__.py", "")
            self._write_file(
                test_root / "unit" / f"test_{self.provider_name}_hook.py",
                hook_test,
            )

        if "operators" in self.components:
            operator_test = f'''"""Unit tests for {class_name}Operator."""

from unittest.mock import patch, MagicMock
import pytest


class Test{class_name}Operator:
    """Tests for {class_name}Operator."""

    @patch("{self.module_path}.hooks.{self.provider_name}.{class_name}Hook")
    def test_execute(self, mock_hook_class):
        """Test operator execution."""
        from {self.module_path}.operators.{self.provider_name} import {class_name}Operator

        mock_hook = MagicMock()
        mock_hook.get_conn.return_value = {{"connected": True}}
        mock_hook_class.return_value = mock_hook

        operator = {class_name}Operator(
            task_id="test_task",
            action="process",
            parameters={{"key": "value"}},
        )

        result = operator.execute(context={{}})
        assert result["action"] == "process"
        assert result["status"] == "executed"
'''
            self._write_file(
                test_root / "unit" / f"test_{self.provider_name}_operator.py",
                operator_test,
            )

    def _to_class_name(self) -> str:
        """Convert provider_name to PascalCase class name."""
        return "".join(part.capitalize() for part in self.provider_name.split("_"))

    @staticmethod
    def _write_file(path: Path, content: str) -> None:
        """Write content to a file, creating parent directories as needed."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            f.write(content)

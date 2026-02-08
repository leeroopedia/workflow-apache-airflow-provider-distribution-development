"""
Provider documentation generator.

Generates Sphinx-compatible documentation files from provider.yaml metadata
and source code docstrings.
"""

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


class ProviderDocGenerator:
    """Generate documentation for an Airflow provider package.

    Creates RST documentation files from provider.yaml metadata, including
    connection setup guides, operator reference pages, and example DAG
    documentation.

    Args:
        provider_dir: Path to the provider package root.
        output_dir: Directory where generated docs will be written.

    Example:
        >>> gen = ProviderDocGenerator(
        ...     Path("providers/my_provider"),
        ...     Path("providers/my_provider/docs"),
        ... )
        >>> gen.generate()
    """

    def __init__(self, provider_dir: Path, output_dir: Path | None = None) -> None:
        self.provider_dir = provider_dir
        self.output_dir = output_dir or (provider_dir / "docs")
        self.provider_data = self._load_provider_yaml()

    def _load_provider_yaml(self) -> dict[str, Any]:
        """Load provider metadata."""
        yaml_path = self.provider_dir / "provider.yaml"
        with open(yaml_path) as f:
            return yaml.safe_load(f)

    def generate(self) -> list[Path]:
        """Generate all documentation files.

        Returns:
            List of paths to generated documentation files.
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)
        generated: list[Path] = []

        generated.append(self._generate_index())
        generated.append(self._generate_connection_guide())
        generated.append(self._generate_operators_reference())

        logger.info("Generated %d documentation files in %s", len(generated), self.output_dir)
        return generated

    def _generate_index(self) -> Path:
        """Generate the documentation index page."""
        name = self.provider_data.get("name", "Unknown")
        package = self.provider_data.get("package-name", "unknown")
        description = self.provider_data.get(
            "description", f"Apache Airflow provider for {name}"
        )

        content = f"""\
.. Licensed to the Apache Software Foundation (ASF)

``{package}``
{"=" * (len(package) + 4)}

{description}

.. toctree::
    :maxdepth: 2
    :caption: Contents

    connections
    operators

Installation
------------

.. code-block:: bash

    pip install {package}

Versions
--------

"""
        for version in self.provider_data.get("versions", []):
            content += f"- ``{version}``\n"

        path = self.output_dir / "index.rst"
        path.write_text(content)
        logger.info("Generated index: %s", path)
        return path

    def _generate_connection_guide(self) -> Path:
        """Generate the connection setup guide."""
        name = self.provider_data.get("name", "Unknown")
        conn_types = self.provider_data.get("connection-types", [])

        content = f"""\
.. Licensed to the Apache Software Foundation (ASF)

{name} Connection
{"=" * (len(name) + 11)}

The {name} connection type enables connecting to {name} from Airflow.

Connection Types
----------------

"""
        for ct in conn_types:
            conn_type = ct.get("connection-type", "")
            hook_class = ct.get("hook-class-name", "")
            content += f"""\
``{conn_type}``
    Hook class: ``{hook_class}``

"""

        content += f"""\
Configuring the Connection
--------------------------

Host
    The {name} API endpoint URL.

Login
    API key or username for authentication.

Password
    API secret or password for authentication.

Extra (JSON)
    Additional connection parameters as JSON. Example:

    .. code-block:: json

        {{
            "timeout": 30,
            "verify_ssl": true
        }}
"""

        path = self.output_dir / "connections.rst"
        path.write_text(content)
        logger.info("Generated connection guide: %s", path)
        return path

    def _generate_operators_reference(self) -> Path:
        """Generate the operators/sensors reference page."""
        name = self.provider_data.get("name", "Unknown")

        content = f"""\
.. Licensed to the Apache Software Foundation (ASF)

{name} Operators
{"=" * (len(name) + 10)}

"""
        # Operators section
        operators = self.provider_data.get("operators", [])
        if operators:
            content += "Operators\n---------\n\n"
            for op in operators:
                for module in op.get("python-modules", []):
                    class_name = module.rsplit(".", 1)[-1]
                    content += f"""\
.. automodule:: {module}
    :members:
    :undoc-members:

"""

        # Sensors section
        sensors = self.provider_data.get("sensors", [])
        if sensors:
            content += "Sensors\n-------\n\n"
            for sensor in sensors:
                for module in sensor.get("python-modules", []):
                    content += f"""\
.. automodule:: {module}
    :members:
    :undoc-members:

"""

        # Triggers section
        triggers = self.provider_data.get("triggers", [])
        if triggers:
            content += "Triggers\n--------\n\n"
            for trigger in triggers:
                for module in trigger.get("python-modules", []):
                    content += f"""\
.. automodule:: {module}
    :members:
    :undoc-members:

"""

        path = self.output_dir / "operators.rst"
        path.write_text(content)
        logger.info("Generated operators reference: %s", path)
        return path

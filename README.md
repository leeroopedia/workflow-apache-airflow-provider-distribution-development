# Apache Airflow Provider Distribution Development

> Toolkit for scaffolding, validating, documenting, and releasing Apache Airflow provider distribution packages.

## Overview

### What is this?

This project provides a structured workflow and set of tools for developing Apache Airflow provider packages. Providers are independently versioned Python packages that extend Airflow with integrations for external services -- cloud platforms, databases, messaging systems, and more. This toolkit automates the repetitive parts of creating and maintaining those packages.

### Why use this?

Creating an Airflow provider from scratch requires setting up a specific directory layout, writing a `provider.yaml` metadata file, implementing hooks/operators/sensors that conform to Airflow's base classes, writing tests at multiple levels, generating Sphinx documentation, and following the Apache release process with GPG signing. Without this toolkit, each of those steps requires consulting scattered documentation and manual file creation.

### When to use this?

Use this workflow when you need to:

- Create a new Airflow provider package for integrating with an external service
- Validate that an existing provider follows Airflow's conventions
- Generate documentation from provider metadata
- Build and sign release artifacts following Apache release conventions

**Example use cases:**

- A team building a provider for their internal API to use with Airflow
- An open-source contributor adding a new cloud integration to the Airflow ecosystem
- A release manager preparing provider distribution packages for PyPI

---

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-apache-airflow-provider-distribution-development.git
cd workflow-apache-airflow-provider-distribution-development
pip install -r requirements.txt
```

### Basic Usage

**Scaffold a new provider:**

```bash
python scripts/scaffold_provider.py \
    --name my_service \
    --display-name "My Service" \
    --components hooks operators sensors
```

**Validate the scaffolded provider:**

```bash
python scripts/validate_provider.py --provider-dir output/my_service
```

**Generate documentation:**

```bash
python scripts/generate_docs.py --provider-dir output/my_service
```

---

## Project Structure

```
workflow-apache-airflow-provider-distribution-development/
├── README.md
├── requirements.txt
├── config/
│   ├── default.yaml              # Default workflow configuration
│   └── provider_schema.json      # JSON Schema for provider.yaml validation
├── src/
│   ├── __init__.py
│   ├── scaffolding/              # Step 1: Provider package scaffolding
│   │   ├── __init__.py
│   │   └── generator.py          # ProviderScaffolder class
│   ├── hooks/                    # Step 2: Hook and connection validation
│   │   ├── __init__.py
│   │   └── validator.py          # ConnectionValidator class
│   ├── operators/                # Step 3: Operator/sensor patterns
│   │   └── __init__.py
│   ├── testing/                  # Step 4: Quality assurance tools
│   │   ├── __init__.py
│   │   ├── provider_validator.py # ProviderYamlValidator class
│   │   └── structure_checker.py  # StructureChecker class
│   ├── documentation/            # Step 5: Documentation generation
│   │   ├── __init__.py
│   │   └── doc_generator.py      # ProviderDocGenerator class
│   └── release/                  # Step 6: Release tooling
│       ├── __init__.py
│       └── builder.py            # DistributionBuilder class
├── scripts/                      # CLI entry points
│   ├── scaffold_provider.py      # Scaffold a new provider
│   ├── validate_provider.py      # Validate provider structure
│   ├── generate_docs.py          # Generate documentation
│   └── build_release.py          # Build and sign distributions
├── templates/                    # Jinja2 templates for scaffolding
│   ├── provider.yaml.j2
│   └── pyproject.toml.j2
├── examples/                     # Example DAGs and usage patterns
│   └── example_dag.py
└── tests/                        # Test suite
    ├── test_scaffolder.py
    ├── test_provider_validator.py
    └── test_structure_checker.py
```

**Why this structure?**

The `src/` directory mirrors the six steps of the provider development workflow: scaffolding, hook implementation, operator development, testing, documentation, and release. Each subdirectory contains the tools for that step. The `scripts/` directory provides CLI entry points that orchestrate the library code. This separation keeps the library logic testable and the CLI layer thin.

---

## Configuration

The workflow is configured via `config/default.yaml`. Override values by editing the file or passing CLI flags to the scripts.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `provider.min_airflow_version` | Minimum Airflow version for generated providers | `3.0.0` |
| `provider.package_prefix` | PyPI package naming prefix | `apache-airflow-providers` |
| `scaffolding.output_dir` | Where scaffolded providers are created | `output` |
| `scaffolding.default_components` | Components to generate by default | `hooks, operators, sensors` |
| `testing.coverage_threshold` | Minimum test coverage percentage | `80` |
| `release.sign_with` | GPG key identity for signing | `apache.org` |

---

## Detailed Usage

### Step 1: Scaffold a Provider

Generate the complete directory structure for a new provider:

```bash
python scripts/scaffold_provider.py \
    --name amazon_s3 \
    --display-name "Amazon S3" \
    --components hooks operators sensors triggers \
    --min-airflow-version 3.0.0
```

This creates:

```
output/amazon_s3/
├── provider.yaml
├── pyproject.toml
├── src/airflow/providers/amazon_s3/
│   ├── __init__.py
│   ├── hooks/amazon_s3.py       # AmazonS3Hook stub
│   ├── operators/amazon_s3.py   # AmazonS3Operator stub
│   ├── sensors/amazon_s3.py     # AmazonS3Sensor stub
│   └── triggers/amazon_s3.py    # AmazonS3Trigger stub
├── tests/
│   ├── conftest.py
│   └── unit/
│       ├── test_amazon_s3_hook.py
│       └── test_amazon_s3_operator.py
└── docs/
```

### Step 2: Implement Hooks

Edit the generated hook file to connect to your service:

```python
# output/amazon_s3/src/airflow/providers/amazon_s3/hooks/amazon_s3.py

def get_conn(self):
    connection = self.get_connection(self.conn_id)
    return boto3.client(
        "s3",
        aws_access_key_id=connection.login,
        aws_secret_access_key=connection.password,
        region_name=connection.extra_dejson.get("region", "us-east-1"),
    )
```

### Step 3: Implement Operators and Sensors

Fill in the `execute()` method for operators and `poke()` for sensors using the hook:

```python
# In your operator's execute() method:
hook = AmazonS3Hook(conn_id=self.conn_id)
client = hook.get_conn()
client.upload_file(self.local_path, self.bucket, self.key)
```

### Step 4: Validate

Run all validation checks:

```bash
python scripts/validate_provider.py --provider-dir output/amazon_s3 --checks all
```

For strict validation (warnings treated as errors):

```bash
python scripts/validate_provider.py --provider-dir output/amazon_s3 --strict
```

### Step 5: Generate Documentation

```bash
python scripts/generate_docs.py --provider-dir output/amazon_s3
```

### Step 6: Build Release Artifacts

Build distributions:

```bash
python scripts/build_release.py --provider-dir output/amazon_s3
```

Build with GPG signing:

```bash
python scripts/build_release.py \
    --provider-dir output/amazon_s3 \
    --sign \
    --sign-with "your.email@example.com" \
    --verify
```

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

With coverage:

```bash
pytest tests/ --cov=src --cov-report=term-missing
```

### Code Style

This project follows standard Python conventions. Use a formatter like `black` or `ruff format` for consistency.

---

## References

- [Apache Airflow Provider Documentation](https://airflow.apache.org/docs/apache-airflow-providers/index.html)
- [Managing Providers Lifecycle](https://github.com/apache/airflow/blob/main/providers/MANAGING_PROVIDERS_LIFECYCLE.rst)
- [Contributing Provider Distributions](https://github.com/apache/airflow/blob/main/contributing-docs/12_provider_distributions.rst)
- [Provider Release Process](https://github.com/apache/airflow/blob/main/dev/README_RELEASE_PROVIDERS.md)
- [Apache Airflow Source Repository](https://github.com/apache/airflow)

---

## License

Apache License 2.0

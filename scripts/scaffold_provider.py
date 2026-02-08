#!/usr/bin/env python3
"""
Scaffold a new Apache Airflow provider package.

Creates the complete directory structure, provider.yaml, pyproject.toml, and
stub implementations for a new provider distribution package.

Usage:
    python scripts/scaffold_provider.py --name my_service --display-name "My Service"
    python scripts/scaffold_provider.py --name my_service --components hooks operators sensors triggers
    python scripts/scaffold_provider.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.scaffolding.generator import ProviderScaffolder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--name",
        required=True,
        help="Provider identifier (e.g., 'my_service', 'amazon'). "
        "Used in directory names and module paths.",
    )
    parser.add_argument(
        "--display-name",
        required=True,
        help="Human-readable provider name (e.g., 'My Service', 'Amazon Web Services').",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Root directory for generated provider package. Default: output/",
    )
    parser.add_argument(
        "--components",
        nargs="+",
        default=["hooks", "operators", "sensors"],
        choices=["hooks", "operators", "sensors", "triggers", "transfers"],
        help="Provider components to scaffold. Default: hooks operators sensors",
    )
    parser.add_argument(
        "--min-airflow-version",
        default="3.0.0",
        help="Minimum supported Apache Airflow version. Default: 3.0.0",
    )

    args = parser.parse_args()

    logger.info("Scaffolding provider: %s (%s)", args.name, args.display_name)

    scaffolder = ProviderScaffolder(
        provider_name=args.name,
        display_name=args.display_name,
        components=args.components,
        min_airflow_version=args.min_airflow_version,
    )

    output_path = scaffolder.generate(args.output_dir)

    logger.info("Provider scaffolded successfully at: %s", output_path)
    logger.info("")
    logger.info("Next steps:")
    logger.info("  1. Implement hook.get_conn() in hooks/%s.py", args.name)
    logger.info("  2. Implement operator.execute() in operators/%s.py", args.name)
    logger.info("  3. Implement sensor.poke() in sensors/%s.py", args.name)
    logger.info("  4. Run validation: python scripts/validate_provider.py --provider-dir %s", output_path)


if __name__ == "__main__":
    main()

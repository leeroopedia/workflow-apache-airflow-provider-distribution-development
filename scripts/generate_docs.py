#!/usr/bin/env python3
"""
Generate documentation for an Apache Airflow provider package.

Creates Sphinx-compatible RST files from provider.yaml metadata and
source code docstrings.

Usage:
    python scripts/generate_docs.py --provider-dir output/my_service
    python scripts/generate_docs.py --provider-dir output/my_service --output-dir docs/
    python scripts/generate_docs.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.documentation.doc_generator import ProviderDocGenerator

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
        "--provider-dir",
        required=True,
        type=Path,
        help="Path to the provider package directory.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Documentation output directory. Default: <provider-dir>/docs/",
    )

    args = parser.parse_args()

    if not args.provider_dir.exists():
        logger.error("Provider directory not found: %s", args.provider_dir)
        sys.exit(1)

    generator = ProviderDocGenerator(
        provider_dir=args.provider_dir,
        output_dir=args.output_dir,
    )

    generated = generator.generate()

    logger.info("Documentation generation complete.")
    logger.info("Generated %d files:", len(generated))
    for path in generated:
        logger.info("  %s", path)


if __name__ == "__main__":
    main()

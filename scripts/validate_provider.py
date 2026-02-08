#!/usr/bin/env python3
"""
Validate an Apache Airflow provider package.

Runs schema validation on provider.yaml, checks directory structure, and
verifies hook/operator implementations.

Usage:
    python scripts/validate_provider.py --provider-dir output/my_service
    python scripts/validate_provider.py --provider-dir output/my_service --checks all
    python scripts/validate_provider.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.testing.provider_validator import ProviderYamlValidator
from src.testing.structure_checker import StructureChecker
from src.hooks.validator import ConnectionValidator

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
        "--checks",
        nargs="+",
        default=["all"],
        choices=["all", "schema", "structure", "connections"],
        help="Which validation checks to run. Default: all",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors.",
    )

    args = parser.parse_args()

    if not args.provider_dir.exists():
        logger.error("Provider directory not found: %s", args.provider_dir)
        sys.exit(1)

    checks = args.checks
    run_all = "all" in checks
    exit_code = 0

    logger.info("Validating provider at: %s", args.provider_dir)
    logger.info("")

    # Schema validation
    if run_all or "schema" in checks:
        logger.info("=" * 60)
        logger.info("SCHEMA VALIDATION")
        logger.info("=" * 60)
        yaml_path = args.provider_dir / "provider.yaml"
        if yaml_path.exists():
            validator = ProviderYamlValidator()
            errors = validator.validate_file(yaml_path)
            if errors:
                for err in errors:
                    logger.error("  %s", err)
                exit_code = 1
            else:
                logger.info("  Schema validation PASSED")
        else:
            logger.error("  provider.yaml not found")
            exit_code = 1
        logger.info("")

    # Structure validation
    if run_all or "structure" in checks:
        logger.info("=" * 60)
        logger.info("STRUCTURE VALIDATION")
        logger.info("=" * 60)
        checker = StructureChecker(args.provider_dir)
        report = checker.check()
        print(report.summary())
        if not report.is_valid:
            exit_code = 1
        if args.strict and report.warnings:
            logger.error("Strict mode: treating %d warnings as errors", len(report.warnings))
            exit_code = 1
        logger.info("")

    # Connection validation
    if run_all or "connections" in checks:
        logger.info("=" * 60)
        logger.info("CONNECTION VALIDATION")
        logger.info("=" * 60)
        try:
            conn_validator = ConnectionValidator(args.provider_dir)
            result = conn_validator.validate()
            print(result.summary())
            if not result.is_valid:
                exit_code = 1
        except FileNotFoundError as e:
            logger.error("  %s", e)
            exit_code = 1
        logger.info("")

    # Summary
    logger.info("=" * 60)
    if exit_code == 0:
        logger.info("OVERALL: ALL CHECKS PASSED")
    else:
        logger.error("OVERALL: VALIDATION FAILED (exit code %d)", exit_code)
    logger.info("=" * 60)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()

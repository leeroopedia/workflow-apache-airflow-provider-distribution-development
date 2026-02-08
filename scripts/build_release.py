#!/usr/bin/env python3
"""
Build and sign provider distribution packages.

Builds sdist and wheel distributions using hatch/build, then optionally
signs them with GPG following Apache release conventions.

Usage:
    python scripts/build_release.py --provider-dir output/my_service
    python scripts/build_release.py --provider-dir output/my_service --sign --sign-with "user@example.com"
    python scripts/build_release.py --help
"""

import argparse
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.release.builder import DistributionBuilder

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
        help="Output directory for built artifacts. Default: <provider-dir>/dist/",
    )
    parser.add_argument(
        "--formats",
        nargs="+",
        default=["sdist", "wheel"],
        choices=["sdist", "wheel"],
        help="Distribution formats to build. Default: sdist wheel",
    )
    parser.add_argument(
        "--sign",
        action="store_true",
        help="Sign artifacts with GPG after building.",
    )
    parser.add_argument(
        "--sign-with",
        default=os.environ.get("SIGN_WITH", "apache.org"),
        help="GPG key identity for signing. Default: SIGN_WITH env var or 'apache.org'.",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify signatures after signing.",
    )

    args = parser.parse_args()

    if not args.provider_dir.exists():
        logger.error("Provider directory not found: %s", args.provider_dir)
        sys.exit(1)

    builder = DistributionBuilder(
        provider_dir=args.provider_dir,
        output_dir=args.output_dir,
    )

    # Build
    logger.info("Building distributions...")
    try:
        artifacts = builder.build(formats=args.formats)
    except Exception as e:
        logger.error("Build failed: %s", e)
        sys.exit(1)

    if not artifacts:
        logger.error("No artifacts were produced")
        sys.exit(1)

    # Sign
    if args.sign:
        logger.info("Signing artifacts with GPG (key: %s)...", args.sign_with)
        signed = builder.sign(artifacts, sign_with=args.sign_with)
        logger.info("Created %d signature/checksum files", len(signed))

        # Verify
        if args.verify:
            logger.info("Verifying signatures...")
            results = builder.verify_signatures(artifacts)
            all_ok = all(results.values())
            for name, ok in results.items():
                status = "OK" if ok else "FAILED"
                logger.info("  %s: %s", name, status)
            if not all_ok:
                logger.error("Some signatures failed verification")
                sys.exit(1)

    logger.info("Build complete. Artifacts in: %s", builder.output_dir)


if __name__ == "__main__":
    main()

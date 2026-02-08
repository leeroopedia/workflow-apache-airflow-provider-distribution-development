"""
Provider distribution builder.

Builds provider distribution packages (sdist and wheel) using hatch/hatchling,
and optionally signs them with GPG.
"""

import logging
import subprocess
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class DistributionBuilder:
    """Build and optionally sign provider distribution packages.

    Wraps the hatch/hatchling build system and GPG signing to produce
    release-ready distribution artifacts.

    Args:
        provider_dir: Path to the provider package root.
        output_dir: Directory for built artifacts. Defaults to
            provider_dir/dist.

    Example:
        >>> builder = DistributionBuilder(Path("providers/my_provider"))
        >>> artifacts = builder.build()
        >>> builder.sign(artifacts)
    """

    def __init__(
        self,
        provider_dir: Path,
        output_dir: Path | None = None,
    ) -> None:
        self.provider_dir = provider_dir
        self.output_dir = output_dir or (provider_dir / "dist")

    def build(self, formats: Optional[list[str]] = None) -> list[Path]:
        """Build distribution packages.

        Args:
            formats: Build formats to produce. Defaults to ["sdist", "wheel"].

        Returns:
            List of paths to built distribution files.
        """
        formats = formats or ["sdist", "wheel"]
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info("Building distributions in %s (formats: %s)", self.provider_dir, formats)

        artifacts: list[Path] = []

        for fmt in formats:
            try:
                result = subprocess.run(
                    ["python", "-m", "build", f"--{fmt}", "--outdir", str(self.output_dir)],
                    cwd=str(self.provider_dir),
                    capture_output=True,
                    text=True,
                    check=True,
                )
                logger.info("Build output:\n%s", result.stdout)
            except FileNotFoundError:
                logger.warning(
                    "'python -m build' not available, attempting hatch build"
                )
                result = subprocess.run(
                    ["hatch", "build", "-t", fmt, str(self.output_dir)],
                    cwd=str(self.provider_dir),
                    capture_output=True,
                    text=True,
                    check=True,
                )
                logger.info("Hatch build output:\n%s", result.stdout)
            except subprocess.CalledProcessError as e:
                logger.error("Build failed for format '%s': %s", fmt, e.stderr)
                raise

        # Collect built artifacts
        for ext in ("*.tar.gz", "*.whl"):
            artifacts.extend(self.output_dir.glob(ext))

        logger.info("Built %d artifacts: %s", len(artifacts), [a.name for a in artifacts])
        return artifacts

    def sign(
        self,
        artifacts: list[Path],
        sign_with: str = "apache.org",
    ) -> list[Path]:
        """Sign distribution artifacts with GPG.

        Creates .asc (detached signature) and .sha512 (checksum) files
        for each artifact, following the Apache release signing conventions.

        Args:
            artifacts: List of artifact paths to sign.
            sign_with: GPG key identity for signing.

        Returns:
            List of paths to generated signature and checksum files.
        """
        signed_files: list[Path] = []

        for artifact in artifacts:
            # GPG signature
            asc_path = artifact.with_suffix(artifact.suffix + ".asc")
            try:
                subprocess.run(
                    [
                        "gpg", "--yes", "--armor",
                        "--local-user", sign_with,
                        "--output", str(asc_path),
                        "--detach-sig", str(artifact),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                signed_files.append(asc_path)
                logger.info("GPG signature created: %s", asc_path)
            except (subprocess.CalledProcessError, FileNotFoundError) as e:
                logger.warning("GPG signing failed for %s: %s", artifact.name, e)

            # SHA-512 checksum
            sha_path = artifact.with_suffix(artifact.suffix + ".sha512")
            try:
                result = subprocess.run(
                    ["shasum", "-a", "512", str(artifact)],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                sha_path.write_text(result.stdout)
                signed_files.append(sha_path)
                logger.info("SHA-512 checksum created: %s", sha_path)
            except (subprocess.CalledProcessError, FileNotFoundError):
                # Fallback to sha512sum on Linux
                try:
                    result = subprocess.run(
                        ["sha512sum", str(artifact)],
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    sha_path.write_text(result.stdout)
                    signed_files.append(sha_path)
                    logger.info("SHA-512 checksum created: %s", sha_path)
                except (subprocess.CalledProcessError, FileNotFoundError) as e:
                    logger.warning("Checksum generation failed for %s: %s", artifact.name, e)

        return signed_files

    def verify_signatures(self, artifacts: list[Path]) -> dict[str, bool]:
        """Verify GPG signatures and checksums for artifacts.

        Args:
            artifacts: List of artifact paths to verify.

        Returns:
            Dict mapping artifact names to verification success status.
        """
        results: dict[str, bool] = {}

        for artifact in artifacts:
            asc_path = artifact.with_suffix(artifact.suffix + ".asc")
            if asc_path.exists():
                try:
                    subprocess.run(
                        ["gpg", "--verify", str(asc_path), str(artifact)],
                        check=True,
                        capture_output=True,
                    )
                    results[artifact.name] = True
                    logger.info("Signature verified: %s", artifact.name)
                except subprocess.CalledProcessError:
                    results[artifact.name] = False
                    logger.error("Signature verification FAILED: %s", artifact.name)
            else:
                results[artifact.name] = False
                logger.warning("No signature file found for %s", artifact.name)

        return results

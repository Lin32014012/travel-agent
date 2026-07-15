"""公开发布所需工程文件的最低契约。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_required_open_source_files_exist():
    required = [
        "LICENSE",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "SECURITY.md",
        "Dockerfile",
        "docker-compose.yml",
        ".dockerignore",
        "requirements-dev.txt",
        "pyproject.toml",
        "docs/architecture.md",
        "docs/api.md",
        "docs/development.md",
        "docs/assets/logo.svg",
        "examples/sample-request.json",
        "examples/sample-output.md",
        ".github/workflows/ci.yml",
    ]

    missing = [path for path in required if not (ROOT / path).is_file()]
    assert not missing, f"缺少开源工程文件: {missing}"


def test_sensitive_and_generated_files_are_ignored():
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")

    for pattern in (".env", "data/*.db", "build/", "release/", "docs/superpowers/"):
        assert pattern in gitignore


def test_docker_does_not_copy_secrets_and_only_exposes_localhost():
    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert ".env" in dockerignore
    assert "127.0.0.1:8000:8000" in compose
    assert "USER app" in dockerfile
    assert "HEALTHCHECK" in dockerfile

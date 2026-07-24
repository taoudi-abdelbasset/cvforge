from __future__ import annotations

import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import click
import yaml

from . import compile as compiler
from . import render, schema, versioning
from .config import load_config
from .slugify import slugify

import json


def _project_root() -> Path:
    return Path.cwd()


def _templates_dir(root: Path) -> Path:
    return root / "templates"


def _load_meta(template_dir: Path) -> dict[str, Any]:
    meta_path = template_dir / "meta.yaml"
    if not meta_path.exists():
        raise click.ClickException(f"Template '{template_dir.name}' has no meta.yaml.")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = yaml.safe_load(f) or {}
    meta.setdefault("template_file", "template.tex")
    meta.setdefault("required_fields", [])
    return meta


def _discover_templates(templates_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    if not templates_dir.exists():
        return []
    found = []
    for entry in sorted(templates_dir.iterdir()):
        if entry.is_dir() and (entry / "meta.yaml").exists():
            found.append((entry.name, _load_meta(entry)))
    return found


@click.group()
def main() -> None:
    """cvforge — build versioned PDF CVs from a JSON profile and LaTeX templates."""


@main.group()
def templates() -> None:
    """Inspect available LaTeX templates."""


@templates.command("list")
def templates_list() -> None:
    """List every template found in templates/."""
    root = _project_root()
    found = _discover_templates(_templates_dir(root))
    if not found:
        click.echo("No templates found in ./templates/")
        return
    width = max(len(name) for name, _ in found)
    for name, meta in found:
        description = meta.get("description", "")
        click.echo(f"{name.ljust(width)}  {description}")


@templates.command("show")
@click.argument("name")
def templates_show(name: str) -> None:
    """Show a template's description, engine, and required JSON fields."""
    root = _project_root()
    template_dir = _templates_dir(root) / name
    if not template_dir.exists():
        raise click.ClickException(f"No such template: {name}")
    meta = _load_meta(template_dir)
    click.echo(f"name:        {meta.get('name', name)}")
    click.echo(f"description: {meta.get('description', '')}")
    click.echo(f"engine:      {meta.get('engine', '(config default)')}")
    click.echo("required_fields:")
    for field in meta.get("required_fields", []):
        click.echo(f"  - {field}")


@main.command()
@click.option("--template", "-t", required=True, help="Template name (see 'cvforge templates list').")
@click.option("--data", "-d", "data_path", required=True, type=click.Path(exists=True, dir_okay=False, path_type=Path), help="Path to a profile JSON file.")
@click.option("--out", "-o", "out_path", required=True, type=click.Path(path_type=Path), help="Output PDF path.")
@click.option("--engine", "engine_override", type=click.Choice(["pdflatex", "xelatex"]), help="Override the LaTeX engine.")
@click.option("--auto-version/--no-auto-version", default=True, help="Append _vN and log the build, or overwrite --out exactly.")
@click.option("--config", "config_path", type=click.Path(path_type=Path), help="Path to config.yaml (default: ./config.yaml).")
def build(
    template: str,
    data_path: Path,
    out_path: Path,
    engine_override: str | None,
    auto_version: bool,
    config_path: Path | None,
) -> None:
    """Render a template against --data and compile it to a PDF at --out."""
    root = _project_root()
    config = load_config(config_path or root / "config.yaml")

    template_dir = _templates_dir(root) / template
    if not template_dir.exists():
        raise click.ClickException(
            f"No such template: {template}. Run 'cvforge templates list' to see what's available."
        )
    meta = _load_meta(template_dir)

    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    try:
        schema.validate(data, meta["required_fields"])
    except schema.ValidationError as exc:
        raise click.ClickException(str(exc)) from exc

    engine = engine_override or meta.get("engine") or config["default_engine"]

    out_path = out_path if out_path.is_absolute() else root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    base, _ = versioning.parse_base_and_version(out_path.stem)
    versions_path = out_path.parent / ".versions.json"

    if auto_version:
        entries = versioning.load_versions(versions_path)
        version = versioning.next_version(entries, base)
        final_name = versioning.versioned_filename(base, version, out_path.suffix)
        final_path = out_path.parent / final_name
    else:
        final_path = out_path
        version = None

    try:
        tex_source = render.render_template(template_dir, meta["template_file"], data)
    except Exception as exc:  # jinja2 UndefinedError, TemplateSyntaxError, etc.
        raise click.ClickException(f"Failed to render template '{template}': {exc}") from exc

    job_name = slugify(base)
    with tempfile.TemporaryDirectory(prefix="cvforge-") as tmp:
        try:
            pdf_path = compiler.compile_pdf(tex_source, engine, Path(tmp), job_name=job_name)
        except compiler.CompileError as exc:
            raise click.ClickException(str(exc)) from exc
        shutil.copy(pdf_path, final_path)

    if auto_version:
        versioning.record_build(
            versions_path,
            base=base,
            version=version,
            filename=final_path.name,
            template=template,
            data_file=str(data_path),
            data_sha256=versioning.sha256_file(data_path),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        click.echo(f"Built {final_path} (v{version})")
    else:
        click.echo(f"Built {final_path}")


if __name__ == "__main__":
    main()

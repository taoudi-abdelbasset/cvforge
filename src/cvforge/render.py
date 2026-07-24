"""Renders a .tex template against profile JSON data using Jinja2 with
LaTeX-safe delimiters (curly braces are LaTeX syntax, so Jinja's defaults
would collide with it).

Template authors use:
  \\VAR{ expr }      instead of {{ expr }}
  \\BLOCK{ stmt }     instead of {% stmt %}
  \\#{ comment }      instead of {# comment #}

The whole profile dict is exposed as a single `profile` variable (not
spread into top-level names) so optional fields can be guarded with
`\\BLOCK{ if profile.website is defined }` without tripping StrictUndefined,
which only raises when an undefined value is actually used, not when it's
merely tested with `is defined`.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import jinja2

LATEX_JINJA_ENV_KWARGS = dict(
    block_start_string=r"\BLOCK{",
    block_end_string="}",
    variable_start_string=r"\VAR{",
    variable_end_string="}",
    comment_start_string=r"\#{",
    comment_end_string="}",
    line_comment_prefix="%%",
    trim_blocks=True,
    lstrip_blocks=True,
)

_LATEX_SUBS = (
    (re.compile(r"\\"), r"\\textbackslash{}"),
    (re.compile(r"([{}_#%$&])"), r"\\\1"),
    (re.compile(r"~"), r"\\textasciitilde{}"),
    (re.compile(r"\^"), r"\\textasciicircum{}"),
)


def latex_escape(value: Any) -> str:
    """Auto-applied to every \\VAR{} output so raw profile text (which may
    contain &, %, _, # etc.) can't break or inject into the LaTeX source."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return str(value)
    escaped = value
    for pattern, repl in _LATEX_SUBS:
        escaped = pattern.sub(repl, escaped)
    return escaped


def make_env(template_dir: Path) -> jinja2.Environment:
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(template_dir)),
        undefined=jinja2.StrictUndefined,
        finalize=latex_escape,
        **LATEX_JINJA_ENV_KWARGS,
    )


def render_template(template_dir: Path, template_file: str, data: dict[str, Any]) -> str:
    env = make_env(template_dir)
    template = env.get_template(template_file)
    return template.render(profile=data)

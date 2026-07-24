"""Compiles a rendered .tex source string to PDF.

Prefers `latexmk` (handles the multi-pass compilation needed for TOCs,
references, etc. automatically). Falls back to invoking the raw engine
binary (xelatex/pdflatex) twice if latexmk isn't on PATH.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

_ERROR_LINE_RE = re.compile(r"^! .*$", re.MULTILINE)


class CompileError(Exception):
    pass


def _extract_error_summary(log_text: str, max_errors: int = 5) -> str:
    errors = _ERROR_LINE_RE.findall(log_text)
    if not errors:
        return log_text[-2000:]
    return "\n".join(errors[:max_errors])


def compile_pdf(tex_source: str, engine: str, workdir: Path, job_name: str = "cv") -> Path:
    """Write `tex_source` to <workdir>/<job_name>.tex, compile it, and return
    the path to the resulting PDF (still inside `workdir`)."""
    if engine not in ("pdflatex", "xelatex"):
        raise CompileError(f"Unsupported LaTeX engine '{engine}' (expected pdflatex or xelatex).")

    workdir.mkdir(parents=True, exist_ok=True)
    tex_path = workdir / f"{job_name}.tex"
    tex_path.write_text(tex_source, encoding="utf-8")

    latexmk = shutil.which("latexmk")
    if latexmk:
        engine_flag = "-pdf" if engine == "pdflatex" else "-xelatex"
        runs = [
            [
                latexmk,
                engine_flag,
                "-interaction=nonstopmode",
                "-halt-on-error",
                f"-output-directory={workdir}",
                str(tex_path),
            ]
        ]
    else:
        binary = shutil.which(engine)
        if not binary:
            raise CompileError(
                f"Neither 'latexmk' nor '{engine}' found on PATH. Install a LaTeX "
                "distribution (e.g. TeX Live) that provides one of them."
            )
        cmd = [
            binary,
            "-interaction=nonstopmode",
            "-halt-on-error",
            f"-output-directory={workdir}",
            str(tex_path),
        ]
        runs = [cmd, cmd]  # second pass resolves refs/TOC when compiling raw engine directly

    log_output = []
    for cmd in runs:
        result = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True)
        log_output.append(result.stdout + result.stderr)
        if result.returncode != 0:
            raise CompileError(
                f"LaTeX compilation failed (engine={engine}):\n"
                + _extract_error_summary("\n".join(log_output))
            )

    pdf_path = workdir / f"{job_name}.pdf"
    if not pdf_path.exists():
        raise CompileError(
            "LaTeX compilation reported success but produced no PDF:\n"
            + "\n".join(log_output)[-2000:]
        )
    return pdf_path

# cvforge

Turn a JSON CV profile into a polished, versioned PDF using LaTeX templates.

`cvforge` does one job: take a profile JSON file + a template, render it
through LaTeX, and drop a PDF in `output/` with automatic version numbering.
It does **not** call any LLM or external API — tailoring your profile JSON
for a specific role/company is expected to happen upstream (e.g. with
whatever model you like); `cvforge` only consumes the resulting JSON.

## Install

Requires Python 3.10+ and a LaTeX distribution providing `pdflatex`/`xelatex`
(ideally also `latexmk`) — e.g. TeX Live.

```bash
pip install -e .
```

This installs the `cvforge` command (via a `console_scripts` entry point).
Run it from the repo root, since `templates/`, `config.yaml`, and `output/`
are resolved relative to the current working directory.

## Usage

```bash
# see what templates are available
cvforge templates list

# see a template's description, engine, and required JSON fields
cvforge templates show modern-tech

# build a PDF — auto-versioning is on by default
cvforge build --template modern-tech --data data/profile.example.json \
              --out output/cv.pdf
# -> output/cv_v1.pdf, then output/cv_v2.pdf on the next build, etc.

# overwrite an exact filename instead of versioning
cvforge build --template modern-tech --data data/profile.example.json \
              --out output/final.pdf --no-auto-version

# force a specific LaTeX engine
cvforge build --template classic-academic --data data/profile.example.json \
              --out output/cv.pdf --engine pdflatex
```

## Auto-versioning

`output/.versions.json` is a flat log of every build: filename, template,
timestamp, source data file, and a SHA-256 hash of that data file (so you
can tell whether the underlying JSON changed since the last build of a
given base name). `--out` always controls the *base* name; `--auto-version`
(default) decides whether a `_vN` suffix gets appended, looked up per base
name in that log. `--no-auto-version` writes/overwrites the exact `--out`
path and skips the log entirely.

## Profile JSON schema

See `data/profile.example.json` for a fully populated example. Top-level
shape:

```jsonc
{
  "name": "...",
  "title": "...",          // optional
  "email": "...",
  "phone": "...",          // optional
  "location": "...",       // optional
  "website": "...",        // optional
  "github": "...",         // optional
  "linkedin": "...",       // optional
  "summary": "...",
  "experience": [
    { "role": "...", "company": "...", "location": "...", // location optional
      "start": "...", "end": "...", "highlights": ["...", "..."] }
  ],
  "education": [
    { "degree": "...", "institution": "...", "location": "...", // location, details optional
      "start": "...", "end": "...", "details": "..." }
  ],
  "skills": [
    { "category": "...", "items": ["...", "..."] }
  ],
  "projects": [             // optional section entirely
    { "name": "...", "description": "...", "tech": ["..."], "link": "..." } // tech, link optional
  ]
}
```

Each template declares its own `required_fields` in `templates/<name>/meta.yaml`
(dotted paths, `[]` marks a list to check per-item, e.g. `experience[].role`).
`cvforge build` validates your JSON against those before touching LaTeX, so a
missing field fails fast with a clear message instead of a cryptic LaTeX error.

Special LaTeX characters in your text (`& % $ # _ { } ~ ^ \`) are escaped
automatically — put plain text in the JSON, not LaTeX markup.

## Templates

| Template | Engine | Look |
|---|---|---|
| `modern-tech` | xelatex | Two-column, shaded sidebar (contact/skills/education), sans-serif |
| `classic-academic` | pdflatex | Single-column serif, education/publications-forward |
| `minimal-ats` | pdflatex | Plain single-column, no color/tables/graphics — built for ATS parsers |

### Adding a template

1. `mkdir templates/<name>`
2. Add `template.tex` written for Jinja2 with LaTeX-safe delimiters:
   `\VAR{ expr }` instead of `{{ expr }}`, `\BLOCK{ stmt }` instead of
   `{% stmt %}`, `\#{ comment }` instead of `{# comment #}`. The whole
   profile dict is available as `profile` (e.g. `\VAR{profile.name}`);
   optional fields should be guarded with `\BLOCK{ if profile.website is defined }`.
3. Add `meta.yaml`:
   ```yaml
   name: my-template
   description: One line.
   engine: pdflatex   # or xelatex
   template_file: template.tex
   required_fields:
     - name
     - email
     - experience[].role
     # ...
   ```

## Development

```bash
pip install -e ".[dev]"
python -m pytest tests/
```

## License

MIT — see `LICENSE`.

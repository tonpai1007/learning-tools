# learning-tools
# learning-tools
`amadeus is the brain the mind the memory this is the hand the tools to make the files`

This metaphor frames the system's purpose:
- Amadeus = the AI intelligence, brain, mind, and memory
- learning-tools = the hands and tools that actually create the files

madeus is the brain the mind the memory this is the hand the tools to make the files

## Overview

learning-tools is an AI-powered office file generation system that transforms natural language prompts into professionally formatted Word documents, PDFs, markdown, and other text formats. The system is designed to be MCP and LLM-aware, capable of being wired to Amadeus or any AI agent system.

## Philosophy

madeus is the brain the mind the memory this is the hand the tools to make the files

This metaphor frames the system's purpose:
- **Amadeus** = the AI intelligence, brain, mind, and memory
- **learning-tools** = the hands and tools that actually create the files


## Features

### Document Generation

| Intent | Format | Markdown Support | MCP Sync |
|--------|--------|-----------------|----------|
| docx | Word .docx | **\u2713** headings, **bold**, *italic*, bullets, 1. lists | **\u2713** |
| pdf | PDF .pdf | Basic formatting | **\u2713** |
| markdown | .md text | **\u2713** full markdown | **\u2713** |
| 	xt | .txt plain | Basic | **\u2713** |
| quiz | HTML quiz | No | **\u2713** |
| summary | Text summary | No | **\u2713** |
| lashcards | Anki .apkg | No | **\u2713** |

### MCP & LLM Integration

- **FastAPI endpoint**: POST /generate/{intent} - All intents
- **Function calling schemas**: For OpenAI/Anthropic function calling
- **AMADEUS sync**: Posts generation results to AMADEUS MCP server
- **Direct imports**: rom lt.generators.docx import generate_docx
- **CLI commands**: python -m lt [command]


## Available Commands

\\ash
python -m lt ingest          list and load sources
python -m lt md              generate Markdown document
python -m lt pdf             generate PDF document
python -m lt docx            generate Word document
python -m lt quiz            generate practice quiz (HTML)
python -m lt summarize       generate summaries
python -m lt tutor           interactive Socratic tutor
python -m lt review          spaced-repetition review
python -m lt stats           show progress
python -m lt all             run the full pipeline
python -m lt sample          write a sample file
python -m lt export-plans    export Kilo plans to Obsidian via AMADEUS
python -m lt capabilities    list available system capabilities
\

## Architecture

### MCP Server (AI agent integration)

learning-tools ships a built-in MCP server exposing its generators to any MCP-capable agent:

```bash
python -m lt mcp-server        # or: start-mcp.bat / python -m lt.mcp_server
```

Client configuration (Claude Desktop, OpenCode, etc.):

```json
{
  "mcpServers": {
    "learning-tools": {
      "command": "python",
      "args": ["-m", "lt.mcp_server"],
      "cwd": "C:\\codework\\learning-tools"
    }
  }
}
```

Exposed tools:
- `generate_thesis_docx` — Markdown -> KMITL thesis-template .docx (runs the compliance linter automatically)
- `lint_thesis_docx` — validate a thesis .docx against the KMITL template rules
- `generate_md_document` — text/markdown -> .md file
- `generate_docx_from_markdown` — markdown-style text -> plain styled .docx
- `build_thesis_project` — thesis.yaml -> figures + docx + lint + PDF (whole thesis or a chapter batch)
- `check_thesis_markdown` — check thesis Markdown: references, citations, dropped terms, placeholders
- `render_mermaid` — Mermaid source / .mmd -> PNG (headless Chrome, optional Thai font)
- `place_figures_on_own_pages` — put each figure of a .docx on its own page, scaled/rotated
- `preview_docx` — .docx -> PDF + page montage PNG for visual checks
- `list_capabilities` — tool listing

### Thesis pipeline (KMITL template)

```bash
python -m lt check-thesis chapters/ --bib references/Bibliography.md   # check the Markdown first
python -m lt mermaid figures/src -o figures --font TH                 # diagrams -> PNG
python -m lt thesis sources/thesis.md -o output/thesis.docx           # generate
python -m lt lint-thesis output/thesis.docx                           # validate the template
python -m lt preview output/thesis.docx --images                      # look at the result
```

For a whole thesis project, describe it once in a `thesis.yaml` and build everything with one command:

```bash
python -m lt thesis-build thesis/th/thesis.yaml                 # whole thesis -> build/<name>.docx + .pdf
python -m lt thesis-build thesis/th/thesis.yaml --chapters 4-7  # one batch -> build/<name>_ch4-7.docx + .pdf
```

```yaml
name: thesis_th                      # output name
format: kmitl                        # kmitl (template converter) | draft (pour into an existing .docx)
front_matter: 0_front_matter.md      # kmitl: YAML front matter (title, author, lang, ...)
chapters: [1_Introduction_TH.md, 2_Literature_Review_TH.md, 3_Research_Methodology_TH.md]
bibliography: ../references/Bibliography.md   # only entries cited in the build are kept
bibliography_heading: "บรรณานุกรม {-}"
figures: {src: figures/src, out: figures, font: TH}   # *.mmd -> PNG; font TH | file.ttf | none
figure_pages: true                   # every figure on its own page
normalize: draft                     # kmitl: convert draft-style chapters ("# 4 — Title", "**Table 4.1**",
                                     #        mermaid + "**Figure 4.1**", <sub>/<sup>) first
build_dir: build
template: template.docx              # draft only: .docx whose title page / page setup is kept
title: "MY TITLE"                    # draft only
```

`thesis-build` renders figures, assembles the chapters (a batch keeps its real chapter, table and figure numbers), converts, places figures on their own pages, lints (kmitl), and has Word update the TOC / list fields and export the PDF. A section heading directly before a figure moves to the figure's page. Modules: `lt/thesis_build.py`, `lt/converters/draft_docx.py`, `lt/converters/md_normalize.py`. MCP tool: `build_thesis_project`.

| Command | Module | What it does |
|---|---|---|
| `check-thesis <dir\|files> [--bib F] [--forbid TERM] [--json]` | `lt/thesis_check.py` | Read-only. Flags "Table/Figure N.N" references with no caption, duplicate caption numbers, author-year citations missing from the bibliography, uncited bibliography entries, terms you dropped from the study (`--forbid`, repeatable), and leftover placeholders (`[NAME SURNAME]`, `[ร่าง …]`, TODO). Exit code 1 when there are errors, so it can gate a build. |
| `mermaid <file.mmd\|dir> [-o out] [--font TH\|path] [--force]` | `lt/mermaid_render.py` | Renders Mermaid with headless Chrome/Edge (no Node needed). Flowchart, sequence, ER and state diagrams get readable 24px text; sequence diagrams wrap messages and skip the repeated actor row. `--font TH` uses TH Sarabun so Thai labels match the document. Folder mode re-renders only changed diagrams. Set `LT_CHROME` if the browser is not found. |
| `figure-pages <file.docx> [-o out] [--no-rotate]` | `lt/thesis_figures.py` | Puts every figure (picture + caption) on its own page, scaled to fill the text block; wide figures are rotated 90° (top toward the binding edge) unless `--no-rotate`. Works on any .docx. |
| `preview <file.docx> [--find TEXT] [--images] [--pages 1,5] [-o png]` | `lt/docx_preview.py` | Converts to PDF with Word (updates TOC/list fields) or LibreOffice, then saves the chosen pages side by side in one PNG. Needs PyMuPDF. |

`lt thesis` front matter options:

```yaml
figure_layout: own-page      # each figure on its own page (default: inline)
rotate_wide_figures: false   # keep wide figures upright (default: rotate)
```

Tests: `python -m pytest tests/test_thesis_tools.py tests/test_thesis_build.py` (set `LT_SLOW_TESTS=1` to also run the Chrome/Word tests).

User LLM/AI Agent flows through the system:

Entry Layer: CLI (python -m lt), API (POST /generate/{intent}), Function calling (learning-tools/docx_generate)

Intent Detection: lt/intents.py detect_intent(prompt) returns {intent, confidence, details}

Office Controller: lt/controller.py process_input(prompt) runs full pipeline:
1. detect_intent
2. memory.update
3. generator.exec
4. sync_to_amadeus
5. return output

Generators: lt/generators/ - docx.py (markdown .docx), pdf.py (.pdf FPDF), md.py (.md), txt.py (.txt)

File Output: .docx, .pdf, .md, .txt

AMADEUS Sync: lt/controller.py sync_to_amadeus() posts to http://127.0.0.1:8000/api/v1/second-brain/sync/learning-tools

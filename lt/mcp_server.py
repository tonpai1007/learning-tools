"""learning-tools MCP server.

Exposes the learning-tools generators and thesis pipeline as MCP tools so any
MCP-capable agent (Amadeus, Kilo, Claude Desktop, OpenCode, ...) can call them.

Run:
    python -m lt.mcp_server            # stdio transport (default)
    python -m lt.mcp_server sse        # SSE transport

Client config example (Claude Desktop / OpenCode mcp servers):
    {
      "mcpServers": {
        "learning-tools": {
          "command": "python",
          "args": ["-m", "lt.mcp_server"],
          "cwd": "C:\\codework\\learning-tools"
        }
      }
    }
"""

from __future__ import annotations

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "learning-tools",
    instructions=(
        "AI office file generation toolkit. Generates Markdown/DOCX documents "
        "and KMITL thesis-template Word files from Markdown manuscripts, and "
        "validates thesis DOCX files against the KMITL formatting guideline."
    ),
)


@mcp.tool()
def generate_thesis_docx(
    md_path: str,
    output_docx: str = "",
    title: str = "",
    author: str = "",
    year: str = "",
    degree: str = "",
    program: str = "",
    code: str = "",
) -> str:
    """Convert a Markdown thesis manuscript into a KMITL-template .docx file.

    The .md may include YAML front matter (title, author, student_id, year,
    degree, program, advisor, co_advisor, code, plan, abstract,
    acknowledgement). The listed arguments override front matter values.
    Returns the generated file path and a template-compliance summary.
    """
    from .converters.thesis_docx import convert_thesis_md
    from .thesis_lint import lint_thesis_docx

    overrides = {
        key: value
        for key, value in {
            "title": title, "author": author, "year": year,
            "degree": degree, "program": program, "code": code,
        }.items()
        if value
    }
    out = convert_thesis_md(
        md_path,
        output_docx=output_docx or None,
        meta_overrides=overrides,
    )
    report = lint_thesis_docx(out)
    return json.dumps(
        {"generated_path": str(out), "compliance": report["summary"]},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def lint_thesis_docx(docx_path: str) -> str:
    """Check a thesis .docx against the KMITL template formatting rules.

    Checks A4 paper, margins (1/1/1/1.5 inches), TH Sarabun New fonts,
    heading sizes, Roman/Arabic page numbering fields and chapter structure.
    Returns the full JSON report.
    """
    from .thesis_lint import lint_thesis_docx as _lint

    return json.dumps(_lint(docx_path), ensure_ascii=False, indent=2)


@mcp.tool()
def build_thesis_project(config_path: str, chapters: str = "", rerender_figures: bool = False,
                         pdf: bool = True) -> str:
    """Build a thesis from its thesis.yaml config: render Mermaid figures, assemble chapters with
    a cited-only bibliography, convert (kmitl template or draft), place figures on their own
    pages, lint, update fields and export a PDF.

    chapters: optional batch such as "4-7" (keeps real chapter/table/figure numbers).
    Returns the output paths, page count and lint summary.
    """
    from .thesis_build import build_thesis

    log: list[str] = []
    result = build_thesis(config_path, chapters=chapters or None, figures_force=rerender_figures,
                          pdf=pdf, log=log.append)
    result["log"] = log
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def check_thesis_markdown(paths: list[str], bibliography: str = "", forbid: list[str] | None = None) -> str:
    """Check Markdown thesis chapters for consistency problems (read-only).

    paths: chapter .md files or folders of them. bibliography: optional .md with one
    'Surname, X. (YYYY). ...' entry per line. forbid: terms that must not appear (e.g. a
    construct dropped from the study). Reports Table/Figure references without captions,
    duplicate caption numbers, citations missing from the bibliography, uncited entries,
    forbidden terms and leftover placeholders. Returns the JSON report.
    """
    from .thesis_check import check_thesis

    report = check_thesis(paths, bibliography=bibliography or None, forbid=forbid or [])
    return json.dumps(report, ensure_ascii=False, indent=2)


@mcp.tool()
def render_mermaid(source: str, output_png: str, thai_font: bool = False) -> str:
    """Render a Mermaid diagram to PNG with headless Chrome/Edge.

    source: a path to a .mmd file, or the Mermaid source text itself. thai_font: use
    TH Sarabun for labels (for Thai documents). Sequence, ER and state diagrams get
    readable 24px text. Returns the PNG path and pixel size.
    """
    from .mermaid_render import find_font
    from .mermaid_render import render_mermaid as _render

    p = Path(source)
    text = p.read_text(encoding="utf-8") if p.suffix == ".mmd" and p.exists() else source
    size = _render(text, output_png, font_path=find_font() if thai_font else None)
    return json.dumps({"png": output_png, "size": list(size)})


@mcp.tool()
def place_figures_on_own_pages(docx_path: str, output_path: str = "", rotate_wide: bool = True) -> str:
    """Put every figure of a .docx on its own page, scaled to fill the text block.

    Each picture paragraph starts a new page, the image grows to the full text width (or
    usable height), wide images are rotated 90 degrees when rotate_wide is true, and the
    text after the caption starts on the next page. Saves in place unless output_path.
    """
    from .thesis_figures import figures_on_own_pages

    n = figures_on_own_pages(docx_path, output_path or None, rotate_threshold=0.75 if rotate_wide else None)
    return json.dumps({"figures": n, "output": output_path or docx_path})


@mcp.tool()
def preview_docx(docx_path: str, find: list[str] | None = None, images: bool = False,
                 pages: list[int] | None = None, output_png: str = "") -> str:
    """Convert a .docx to PDF (Word or LibreOffice) and save a montage PNG of chosen pages.

    find: include pages containing these texts; images: include pages with pictures;
    pages: 1-based page numbers. Look at the returned PNG to check layout.
    """
    from .docx_preview import docx_to_pdf, find_pages, montage

    pdf, n = docx_to_pdf(docx_path)
    sel = [p - 1 for p in pages or []]
    for text in find or []:
        sel += find_pages(pdf, text=text)
    if images:
        sel += find_pages(pdf, images=True)
    sel = sorted(set(sel)) or [0]
    png = montage(pdf, sel, output_png or str(Path(docx_path).with_suffix(".preview.png")))
    return json.dumps({"pdf": str(pdf), "pages": n, "montage": str(png), "montage_pages": [p + 1 for p in sel]})


@mcp.tool()
def generate_md_document(content: str, output_path: str = "") -> str:
    """Generate a Markdown (.md) document from text/markdown content.

    If the content already starts with a '#' heading it is written as-is,
    otherwise the first line becomes the title. Returns the output path.
    """
    from .generators.md import generate_md

    out = generate_md(content, output_path or None)
    return str(out)


@mcp.tool()
def generate_docx_from_markdown(content: str, output_path: str = "") -> str:
    """Generate a plain styled Word .docx from markdown-style content.

    Supports # headings, **bold**, *italic*, bullets, numbered lists, tables
    and code blocks. For KMITL thesis formatting use generate_thesis_docx.
    Returns the output path.
    """
    from .generators.docx import docx_generator

    result = docx_generator(content, output_path=output_path or None)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def list_capabilities() -> str:
    """List available learning-tools capabilities, commands and tools."""
    from .converters import __all__ as converter_exports

    tools = {
        "generate_thesis_docx": "Markdown -> KMITL thesis-template .docx (+ compliance check)",
        "lint_thesis_docx": "Validate a thesis .docx against the KMITL template rules",
        "build_thesis_project": "thesis.yaml -> figures + docx + lint + PDF (whole thesis or a chapter batch)",
        "check_thesis_markdown": "Check thesis Markdown: references, citations, dropped terms, placeholders",
        "render_mermaid": "Mermaid source/.mmd -> PNG (headless Chrome, optional Thai font)",
        "place_figures_on_own_pages": "Put each figure of a .docx on its own page, scaled/rotated",
        "preview_docx": ".docx -> PDF + page montage PNG for visual checks",
        "generate_md_document": "Text/markdown -> .md file",
        "generate_docx_from_markdown": "Markdown-style text -> plain styled .docx",
        "list_capabilities": "This listing",
    }
    return json.dumps(
        {
            "server": "learning-tools",
            "tools": tools,
            "converters": sorted(converter_exports),
            "notes": (
                "Thesis markdown contract: YAML front matter for metadata; "
                "'# Chapter' headings; pipe tables; ![caption](path) images; "
                "$$equation$$ blocks; 'figure_layout: own-page' in front matter puts "
                "each figure on its own page."
            ),
        },
        ensure_ascii=False,
        indent=2,
    )


def main() -> None:
    import sys

    transport = sys.argv[1] if len(sys.argv) > 1 else "stdio"
    if transport == "sse":
        mcp.run(transport="sse")
    else:
        mcp.run()  # stdio


if __name__ == "__main__":
    main()

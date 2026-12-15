"""Rich CLI entrypoint for ToTailor."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.theme import Theme

from totailor.config import resolve_default_profile_path
from totailor.ingestion.job_loader import load_job_from_file, load_job_from_text, load_job_from_url
from totailor.pipeline import run_pipeline
from totailor.rendering.pdf_compiler import list_templates

TOTAILOR_THEME = Theme(
    {
        "brand": "bold #E31B23",
        "crimson": "bold #7C0808",
        "stone": "#BFBFA8",
        "ok": "bold green",
        "warn": "bold yellow",
        "err": "bold red",
    }
)
console = Console(theme=TOTAILOR_THEME)


def _read_interactive_paste() -> str:
    console.print(
        Panel(
            "Paste the target job description below.\n"
            "When finished, press [bold]Enter[/bold], then [bold]Ctrl+Z + Enter[/bold] (Windows) or [bold]Ctrl+D[/bold] (macOS/Linux).",
            title="[brand]ToTailor[/brand] Interactive Job Input",
            border_style="#E31B23",
        )
    )
    lines = sys.stdin.read()
    return lines.strip()


def _print_gap_report(result) -> None:
    gap = result.gap_report
    job = result.job_analysis

    console.print()
    console.print(
        Panel(
            f"[bold]Target:[/bold] {job.company} — {job.role_title} ({job.seniority_level.upper()})\n"
            f"[bold]Framing Angle:[/bold] {job.preferred_angle}  |  "
            f"[bold]Analysis Mode:[/bold] {job.analysis_mode}  |  "
            f"[bold]Overall Match:[/bold] [brand]{gap.overall_match_score:.1f}%[/brand]\n"
            f"[bold]Required Coverage:[/bold] {gap.required_coverage_pct:.1f}%  |  "
            f"[bold]Preferred Coverage:[/bold] {gap.preferred_coverage_pct:.1f}%\n"
            f"[bold]Seniority Fit:[/bold] {gap.seniority_fit}",
            title="[brand]GAP ANALYSIS REPORT[/brand]",
            border_style="#E31B23",
        )
    )

    if gap.matched_skills:
        table = Table(title="Matched Skills & Verified Evidence", border_style="#7C0808")
        table.add_column("JD Requirement", style="bold")
        table.add_column("Priority")
        table.add_column("Profile Skill")
        table.add_column("Verified Evidence")
        for m in gap.matched_skills:
            table.add_row(
                m.job_term,
                m.priority.upper(),
                m.matched_profile_skill,
                ", ".join(m.evidence_sources[:3]),
            )
        console.print(table)

    if gap.missing_skills:
        miss_table = Table(title="Missing Keywords / Potential Gaps", border_style="#E31B23")
        miss_table.add_column("Missing Term", style="bold #E31B23")
        miss_table.add_column("Priority")
        miss_table.add_column("Actionable Guidance")
        for ms in gap.missing_skills:
            miss_table.add_row(ms.term, ms.priority.upper(), ms.recommendation)
        console.print(miss_table)
    else:
        console.print("[ok]✓ No missing skills detected against extracted JD requirements.[/ok]")

    for note in gap.actionable_notes:
        console.print(f"  [stone]•[/stone] {note}")


def cmd_generate(args: argparse.Namespace) -> int:
    if args.url:
        job_input = load_job_from_url(args.url)
    elif args.file:
        job_input = load_job_from_file(args.file)
    elif args.text:
        job_input = load_job_from_text(args.text, source_type="paste")
    else:
        if not sys.stdin.isatty():
            pasted = sys.stdin.read().strip()
        else:
            pasted = _read_interactive_paste()
        job_input = load_job_from_text(pasted, source_type="paste")

    with console.status("[brand]Analyzing job, scoring profile, enforcing guardrails & compiling PDF...[/brand]"):
        result = run_pipeline(
            job_source=job_input,
            profile_path=args.profile,
            template_name=args.template,
            use_llm=not args.offline,
            save_archive=not args.no_archive,
        )

    _print_gap_report(result)

    gr = result.guardrail_report
    console.print()
    console.print(
        f"[ok]✓ Guardrails Passed:[/ok] {len(gr.verified_achievement_ids)} verified achievement bullets | "
        f"{gr.total_characters} total chars | PDF Pages: [bold]{result.page_count}[/bold]"
    )

    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(result.pdf_bytes)
        console.print(f"[ok]✓ Custom Output PDF:[/ok] {out_path}")

    if result.pdf_path and result.archive_dir:
        console.print(f"[ok]✓ Archived Run Folder:[/ok] {result.archive_dir}")
        console.print(f"[ok]✓ Compiled 1-Page PDF:[/ok] {result.pdf_path}")

    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    console.print(
        Panel(
            f"Starting [brand]ToTailor[/brand] Preview Dashboard at "
            f"[bold underline]http://{args.host}:{args.port}[/bold underline]\n"
            f"Default Profile: {resolve_default_profile_path()}",
            border_style="#E31B23",
        )
    )
    uvicorn.run("totailor.web.app:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def cmd_app(args: argparse.Namespace) -> int:
    from totailor.app_launcher import launch_desktop_app

    return launch_desktop_app(host=args.host, port=args.port)


def cmd_shortcut(args: argparse.Namespace) -> int:
    from totailor.app_launcher import create_windows_desktop_shortcut

    path = create_windows_desktop_shortcut()
    console.print(f"[ok]✓ Created Desktop App Shortcut:[/ok] {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="totailor",
        description="ToTailor — Automated Tailored 1-Page CV Generator",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Tailor a 1-page CV PDF from a job description")
    src_group = gen.add_mutually_exclusive_group()
    src_group.add_argument("-f", "--file", help="Path to local .txt/.md job description file")
    src_group.add_argument("-u", "--url", help="Job posting URL to fetch and parse")
    src_group.add_argument("-t", "--text", help="Inline job description string")
    gen.add_argument("-p", "--profile", help="Path to master_profile.yaml/.json (defaults to private or example)")
    gen.add_argument(
        "--template",
        default="editorial_ribbon",
        choices=list_templates(),
        help="PDF template style",
    )
    gen.add_argument("-o", "--out", help="Optional extra output path for compiled PDF")
    gen.add_argument("--offline", action="store_true", help="Force deterministic offline mode without LLM calls")
    gen.add_argument("--no-archive", action="store_true", help="Skip saving to applications/ archive")
    gen.set_defaults(func=cmd_generate)

    srv = sub.add_parser("serve", help="Launch the ToTailor Web UI & Live Preview Dashboard")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8000)
    srv.add_argument("--reload", action="store_true")
    srv.set_defaults(func=cmd_serve)

    app_cmd = sub.add_parser("app", help="Open ToTailor Studio as a standalone desktop app window")
    app_cmd.add_argument("--host", default="127.0.0.1")
    app_cmd.add_argument("--port", type=int, default=None)
    app_cmd.set_defaults(func=cmd_app)

    sc_cmd = sub.add_parser("shortcut", help="Create a Windows Desktop shortcut for ToTailor Studio")
    sc_cmd.set_defaults(func=cmd_shortcut)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

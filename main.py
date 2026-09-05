from __future__ import annotations

import argparse
import json
from pathlib import Path

from components.bullet_analysis import BulletAnalyzer
from components.composite_scoring import ResumeScoreAnalyzer
from components.io_utils import REPORTS_DIR, write_json, resolve_output_path
from components.job_match import JobMatchAnalyzer
from components.job_suggester import JobSuggester
from components.pipeline import CareerDojoPipeline
from components.resume_parser import ResumeTextExtractor
from components.resume_profile import ResumeProfileExtractor
from components.role_match import RoleMatchAnalyzer
from components.role_profiles import available_roles
from components.sectionwise_analysis import SectionWiseAnalyzer
from components.template_catalog import list_templates, template_path
from components.template_recommender import recommend_templates


def print_json(data) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def load_job_text(path: str) -> str:
    file = Path(path)
    if not file.exists():
        raise FileNotFoundError(f"Job description not found: {file}")
    return file.read_text(encoding="utf-8")


def cmd_profile(args):
    analyzer = ResumeProfileExtractor()

    report = analyzer.analyze_file(
        args.resume
    )

    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "profile",
    )

    write_json(
        report.model_dump(),
        output,
    )

    print_json(
        report.model_dump()
    )

    print(
        f"\nSaved: {output}"
    )


def cmd_score(args):
    pipeline = CareerDojoPipeline()
    bundle = pipeline.load_resume(args.resume)
    report = pipeline.score(bundle)
    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "score",
    )
    write_json(report.model_dump(), output)

    print(f"CAREERDOJO SCORE: {report.overall_ats_score}/100")
    print(f"\n{report.summary}\n")
    print("Top fixes:")
    for index, fix in enumerate(report.top_fixes, 1):
        print(f"{index}. {fix}")
    print(f"\nSaved: {output}")


def cmd_sectionwise(args):
    analyzer = SectionWiseAnalyzer()
    report = analyzer.analyze_file(args.resume)
    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "sectionwise",
    )
    write_json(report.model_dump(), output)

    print(f"Detected sections: {', '.join(report.detected_sections)}")
    for section in report.section_feedback:
        print(f"\n{section.section_name}: {section.quality_score}/100")
        for weakness in section.weaknesses:
            print(f"  - {weakness}")
    print(f"\nSaved: {output}")


def cmd_suggest(args):
    pipeline = CareerDojoPipeline()
    bundle = pipeline.load_resume(args.resume)
    report = pipeline.suggest_jobs(bundle)
    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "job_suggestions",
    )
    write_json(report.model_dump(), output)

    print(f"Strongest role: {report.strongest_role}\n")
    for suggestion in report.suggestions:
        print(
            f"{suggestion.role}: {suggestion.fit_score}/100"
        )
        print(f"  {suggestion.why_it_fits}")
    print(f"\nSaved: {output}")


def cmd_role(args):
    pipeline = CareerDojoPipeline()
    bundle = pipeline.load_resume(args.resume)
    report = pipeline.score_role(bundle, args.role)

    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        f"role_{args.role}",
    )
    write_json(report.model_dump(), output)

    print(f"{report.target_role}: {report.role_fit_score}/100")
    print(f"\n{report.brutal_verdict}")
    print("\nMissing core skills:")
    for item in report.missing_core_skills:
        print(f"- {item}")
    print(f"\nSaved: {output}")


def cmd_jd(args):
    pipeline = CareerDojoPipeline()
    bundle = pipeline.load_resume(args.resume)
    job_description = load_job_text(args.job)
    report = pipeline.score_jd(bundle, job_description)

    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "job_match",
    )
    write_json(report.model_dump(), output)

    print(
        f"{report.target_role}: "
        f"{report.overall_match_score}/100"
    )
    print(f"\n{report.brutal_verdict}")
    print("\nTop changes:")
    for index, change in enumerate(report.top_changes, 1):
        print(f"{index}. {change}")
    print(f"\nSaved: {output}")


def cmd_bullets(args):
    analyzer = BulletAnalyzer()
    report = analyzer.analyze_file(args.resume)
    output = resolve_output_path(
        args.out,
        REPORTS_DIR,
        args.resume,
        "bullets",
    )
    write_json(report.model_dump(), output)

    for bullet in report.bullets:
        print(f"\n[{bullet.score}/100]")
        print(f"Original: {bullet.bullet}")
        print(f"Diagnosis: {bullet.diagnosis}")
        print(f"Rewrite: {bullet.rewrite}")

    print(f"\nSaved: {output}")


def cmd_templates(args):
    if args.action == "list":
        for item in list_templates():
            print(
                f"{item.id:20} | "
                f"{item.name:20} | "
                f"ATS-safe={item.ats_safe} | "
                f"{item.audience}"
            )
        return

    text = ResumeTextExtractor.from_file(args.resume)
    profile = ResumeProfileExtractor().analyze(text)
    recommendations = recommend_templates(
        profile,
        target_role=args.role,
    )

    for item in recommendations:
        print(f"\n{item.template.name}: {item.score}/100")
        for reason in item.reasons:
            print(f"  + {reason}")
        print(f"  file: {template_path(item.template.id)}")


def cmd_roles(_args):
    for role in available_roles():
        print(role)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="careerdojo",
        description="CareerDojo resume intelligence toolkit.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("profile", help="Extract a structured resume profile.")
    p.add_argument("--resume", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("score", help="Generic resume score.")
    p.add_argument("--resume", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_score)

    p = sub.add_parser("sectionwise", help="Section-by-section audit.")
    p.add_argument("--resume", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_sectionwise)

    p = sub.add_parser("suggest-jobs", help="Suggest role directions.")
    p.add_argument("--resume", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_suggest)

    p = sub.add_parser("role-score", help="Score a resume against a role profile.")
    p.add_argument("--resume", required=True)
    p.add_argument("--role", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_role)

    p = sub.add_parser("jd-score", help="Score a resume against a job description.")
    p.add_argument("--resume", required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_jd)

    p = sub.add_parser("bullets", help="Critique resume bullets.")
    p.add_argument("--resume", required=True)
    p.add_argument("--out")
    p.set_defaults(func=cmd_bullets)

    p = sub.add_parser("templates", help="List or recommend LaTeX templates.")
    p.add_argument("action", choices=["list", "recommend"])
    p.add_argument("--resume")
    p.add_argument("--role")
    p.set_defaults(func=cmd_templates)

    p = sub.add_parser("roles", help="List supported role profiles.")
    p.set_defaults(func=cmd_roles)

    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()

    if args.command == "templates" and args.action == "recommend":
        if not args.resume:
            raise SystemExit("templates recommend requires --resume")

    args.func(args)

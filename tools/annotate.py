import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "annotations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "quote": {"type": "string", "description": "Direct quote from the chapter."},
                    "explanation": {"type": "string", "description": "Detailed explanation / context."},
                    "new_terms": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "term": {"type": "string", "description": "Term to store in knowledge base."},
                                "summary": {
                                    "type": "string",
                                    "description": "Short (<=15 words) summary for future prompts.",
                                },
                            },
                            "required": ["term", "summary"],
                        },
                    },
                },
                "required": ["quote", "explanation", "new_terms"],
            },
        }
    },
    "required": ["annotations"],
}


def load_knowledge_store(path: Path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_knowledge_store(path: Path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_prompt(template_path: Path, knowledge_store, chapter_text: str) -> str:
    template = template_path.read_text(encoding="utf-8")
    ks_text = json.dumps(knowledge_store, ensure_ascii=False, indent=2)
    return template.replace("<KNOWLEDGE_STORE>", ks_text).replace("<TEXT>", chapter_text)


def call_gemini(api_key: str, model: str, prompt: str) -> str:
    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=model,
        contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
        config={
            "response_mime_type": "application/json",
            "response_json_schema": RESPONSE_SCHEMA,
        },
    )
    return resp.text


def parse_response(text: str):
    data = json.loads(text)
    annotations = data.get("annotations", [])
    # Aggregate new terms from each annotation
    new_ks = []
    for ann in annotations:
        for entry in ann.get("new_terms", []) or []:
            if isinstance(entry, dict):
                new_ks.append(entry)
    return annotations, new_ks


def format_annotations(annotations) -> str:
    lines = []
    for idx, item in enumerate(annotations, 1):
        quote = item.get("quote", "").strip()
        explanation = item.get("explanation", "").strip()
        new_terms = item.get("new_terms", []) or []
        lines.append(f"Annotation {idx}:")
        if quote:
            lines.append(f"Zitat: {quote}")
        if explanation:
            lines.append(f"Erklaerung: {explanation}")
        for term_entry in new_terms:
            term = term_entry.get("term", "").strip()
            summary = term_entry.get("summary", "").strip()
            if term or summary:
                lines.append(f"Neuer Begriff: {term} — {summary}")
        lines.append("")
    if not lines:
        lines.append("Keine neuen Annotationen.")
    return "\n".join(lines).rstrip() + "\n"


def merge_knowledge_store(store, new_entries):
    existing = {entry.get("term", "").lower(): entry for entry in store if isinstance(entry, dict)}
    changed = False
    for entry in new_entries:
        term = entry.get("term", "")
        if not term:
            continue
        key = term.lower()
        if key in existing:
            continue
        summary = entry.get("summary", "")
        existing[key] = {"term": term, "summary": summary}
        changed = True
    return list(existing.values()), changed


def process_chapter(
    chapter_path: Path,
    prompt_path: Path,
    ks_path: Path,
    annotations_dir: Path,
    api_key: str,
    model: str,
    knowledge_store_size: int,
):
    knowledge_store = load_knowledge_store(ks_path)
    # knowledge_store_size semantics:
    # -1 => send all entries; 0 => send none; >0 => send latest N entries
    if knowledge_store_size == -1:
        knowledge_for_prompt = knowledge_store
    elif knowledge_store_size == 0:
        knowledge_for_prompt = []
    else:
        knowledge_for_prompt = knowledge_store[-knowledge_store_size:]
    chapter_text = chapter_path.read_text(encoding="utf-8")
    prompt = build_prompt(prompt_path, knowledge_for_prompt, chapter_text)
    raw = call_gemini(api_key, model, prompt)
    annotations, new_ks = parse_response(raw)
    out_text = format_annotations(annotations)
    annotations_dir.mkdir(parents=True, exist_ok=True)
    out_file = annotations_dir / chapter_path.name
    out_file.write_text(out_text, encoding="utf-8")
    merged, changed = merge_knowledge_store(knowledge_store, new_ks)
    if changed:
        save_knowledge_store(ks_path, merged)
    return out_file, len(annotations), len(new_ks), changed


def main():
    parser = argparse.ArgumentParser(description="Generate annotations with Gemini.")
    parser.add_argument("--chapters", help="Comma-separated chapter file names (e.g., part-01-chapter-01.txt).", default="")
    parser.add_argument("--from-chapter", help="Start from this chapter (inclusive) and process the rest in sorted order.", default="")
    parser.add_argument("--all", action="store_true", help="Process all chapters.")
    parser.add_argument("--model", default="gemini-3-pro-preview", help="Gemini model name.")
    parser.add_argument(
        "--knowledge-store-size",
        type=int,
        default=20,
        help="How many latest knowledge entries to send to the model (default: 20). Use -1 to send all, 0 to send none.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env")

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("Set GEMINI_API_KEY in the environment or .env.")

    chapters_dir = root / "data" / "chapters"
    annotations_dir = root / "data" / "annotations"
    prompt_path = root / "prompt.txt"
    ks_path = root / "data" / "knowledge_store.json"

    if args.chapters and (args.all or args.from_chapter):
        raise SystemExit("Use either --chapters or --from-chapter/--all, not both.")

    if args.all or args.from_chapter:
        chapter_paths = sorted(chapters_dir.glob("part-*-chapter-*.txt"))
    else:
        if not args.chapters:
            raise SystemExit("Provide --chapters or use --all/--from-chapter.")
        names = [name.strip() for name in args.chapters.split(",") if name.strip()]
        chapter_paths = [chapters_dir / name for name in names]

    if args.from_chapter:
        start_name = args.from_chapter.strip()
        names_sorted = [p.name for p in chapter_paths]
        if start_name not in names_sorted:
            raise SystemExit(f"Start chapter not found in list: {start_name}")
        start_idx = names_sorted.index(start_name)
        chapter_paths = chapter_paths[start_idx:]

    if args.knowledge_store_size < -1:
        raise SystemExit("--knowledge-store-size must be -1 (all) or >= 0.")

    missing = [p for p in chapter_paths if not p.exists()]
    if missing:
        missing_list = ", ".join(p.name for p in missing)
        raise SystemExit(f"Missing chapter files: {missing_list}")

    # Log parameters after parsing and validation (print only CLI args)
    print("INFO: Parameters after parsing and validation:")
    print(f"  chapters={args.chapters!r}")
    print(f"  from_chapter={args.from_chapter!r}")
    print(f"  all={args.all}")
    print(f"  model={args.model}")
    print(f"  knowledge_store_size={args.knowledge_store_size}")

    for chapter_path in chapter_paths:
        out_file, ann_count, new_ks_count, changed = process_chapter(
            chapter_path,
            prompt_path,
            ks_path,
            annotations_dir,
            api_key,
            args.model,
            args.knowledge_store_size,
        )
        print(
            f"{chapter_path.name}: {ann_count} Annotationen, {new_ks_count} neue Wissenseintraege, Ausgabe -> {out_file}"
        )


if __name__ == "__main__":
    main()

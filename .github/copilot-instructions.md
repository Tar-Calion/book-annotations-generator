# Copilot Onboarding Instructions

## Repository overview
- Purpose: Generate German-language chapter annotations for a book using Google Gemini, with a cumulative knowledge store to avoid repeating explanations.
- Stack: Python 3.10+; relies on `google-genai` and `python-dotenv`. No frontend, no compiled assets, no DB.
- Size/layout: Small scripting repo. Key files: `tools/annotate.py`, `prompt.txt`, utilities under `data/` for text prep, outputs in `data/annotations/` (gitignored by default via root .gitignore entry for `data`).

## Project layout (paths relative to repo root)
- `tools/annotate.py` — main CLI: builds prompt (using `prompt.txt` + knowledge store + chapter text), calls Gemini, writes plain-text annotations, merges knowledge store.
- `prompt.txt` — template with `<KNOWLEDGE_STORE>` and `<TEXT>` placeholders; expects Gemini JSON response per its schema.
- `data/book.txt` — full source text.
- `data/chapters/` — per-chapter slices (`part-XX-chapter-YY.txt`).
- `data/annotations/` — annotation outputs (plain text, one per chapter).
- `data/knowledge_store.json` — cumulative explained terms; merged case-insensitively.
- Utilities: `data/split_chapters.py` (split book), `data/strip_leading.py` (trim leading spaces).
- Virtual env (if present): `.venv/` (gitignored). Secrets: `.env` (gitignored).

## Environment setup (do this first)
- Use Python 3.10+.
- Install deps (inside your venv if used):
  - `python -m pip install google-genai python-dotenv`
- Provide Gemini API key via `.env` in repo root or environment:
  - `.env` content: `GEMINI_API_KEY=your_key`
- Note: `.gitignore` currently ignores `.env`, `.venv`, and `data/` (so new files under `data` will be untracked unless forced).

## Running annotation workflow
1) Ensure chapters exist; if missing, run:
   - `python data/split_chapters.py`
   - `python data/strip_leading.py`
2) Generate annotations:
   - Specific chapters: `python tools/annotate.py --chapters part-01-chapter-01.txt`
   - Multiple: `python tools/annotate.py --chapters part-01-chapter-01.txt,part-01-chapter-02.txt`
   - All: `python tools/annotate.py --all`
   - Choose model (default `gemini-3-pro-preview`): add `--model gemini-1.5-flash` or similar.
3) Outputs land in `data/annotations/` using the chapter filename; knowledge store updates in `data/knowledge_store.json` if new terms are found.

## Validation and cautions
- There are no automated tests or CI workflows. Manual validation: run the CLI as above and inspect `data/annotations/` plus `data/knowledge_store.json` for correctness.
- The tool assumes Gemini returns valid JSON with keys `annotations` and `new_knowledge_store` as per `prompt.txt`. If parsing fails, rerun or adjust prompt/model.
- Because `data/` is gitignored, you may need to force-add outputs for PRs, or adjust `.gitignore` if tracking is required.
- Do not commit secrets. Keep `.env` local.
- Trust these instructions first; search only if something appears incorrect or missing.

## Quick reference
- Install deps: `python -m pip install google-genai python-dotenv`
- Set key: `.env` with `GEMINI_API_KEY=...`
- Prepare chapters: `python data/split_chapters.py` then `python data/strip_leading.py`
- Run: `python tools/annotate.py --chapters part-01-chapter-01.txt`
- Outputs: `data/annotations/`; knowledge: `data/knowledge_store.json`

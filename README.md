# Book Annotations Generator

Generate chapter-level annotations (in German) for a book using Gemini with a reusable knowledge store.

## What it does
- Splits the source book into per-chapter files under `data/chapters` (via `data/split_chapters.py`).
- Normalizes chapter text (leading spaces removal via `data/strip_leading.py`).
- Builds a prompt from `prompt.txt`, the current chapter, and a cumulative knowledge store (`data/knowledge_store.json`).
- Calls Gemini to get JSON annotations, formats them to readable text, saves them to `data/annotations`, and updates the knowledge store.

## Project layout
- `tools/annotate.py` — main CLI to generate annotations with Gemini.
- `prompt.txt` — system prompt template with placeholders `<KNOWLEDGE_STORE>` and `<TEXT>`.
- `data/book.txt` — full source text (input).
- `data/chapters/` — chapter slices (`part-XX-chapter-YY.txt`).
- `data/annotations/` — human-readable annotation outputs per chapter.
- `data/knowledge_store.json` — cumulative terms already explained to avoid repetition.
- `data/split_chapters.py` — utility to split the book into chapters.
- `data/strip_leading.py` — utility to trim leading whitespace from chapter files.

## Prerequisites
- Python 3.10+
- Packages: `google-genai`, `python-dotenv`
  - Install: `python -m pip install google-genai python-dotenv`
- Gemini API key stored in `.env` (not tracked by git):
  - `.env` content: `GEMINI_API_KEY=your_key_here`

## Usage
From the project root:

- Run annotations for specific chapters:
  - `python tools/annotate.py --chapters part-01-chapter-01.txt`
  - Multiple: `python tools/annotate.py --chapters part-01-chapter-01.txt,part-01-chapter-02.txt`
- Run all chapters:
  - `python tools/annotate.py --all`
- Choose a model (default `gemini-3-pro-preview`):
  - `python tools/annotate.py --chapters part-01-chapter-01.txt --model gemini-1.5-flash`

Outputs appear in `data/annotations/` with the same filenames as the chapter inputs. The knowledge store updates automatically when new terms are found.

## Notes
- Keep `.env` private; it is gitignored.
- If `data/chapters` is missing, re-run `python data/split_chapters.py` and then `python data/strip_leading.py`.
- The tool expects Gemini to return valid JSON matching the schema described in `prompt.txt`; malformed responses will raise JSON parse errors.

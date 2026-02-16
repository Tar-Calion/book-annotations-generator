# Book Annotations Generator

Generate chapter-level annotations (in German) for a book using Gemini with a reusable knowledge store.

## What it does
- Builds a prompt from `prompt.txt`, the current chapter, and a cumulative knowledge store (`data/knowledge_store.json`).
- Calls Gemini to get JSON annotations, formats them to readable text, saves them to `data/annotations`, and updates the knowledge store.

## Project layout
- `tools/annotate.py` — main CLI to generate annotations with Gemini.
- `prompt.txt` — system prompt template with placeholders `<KNOWLEDGE_STORE>` and `<TEXT>`.
- `data/book.txt` — full source text (input).
- `data/chapters/` — chapter slices (`part-XX-chapter-YY.txt`).
- `data/annotations/` — human-readable annotation outputs per chapter.
- `data/knowledge_store.json` — cumulative terms already explained to avoid repetition.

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
- Run from a specific chapter to the end (sorted order):
  - `python tools/annotate.py --from-chapter part-02-chapter-05.txt`
- Choose a model (default `gemini-3-pro-preview`):
  - `python tools/annotate.py --chapters part-01-chapter-01.txt --model gemini-1.5-flash`
- Limit how many knowledge entries are sent to the model (0 allowed):
  - `python tools/annotate.py --all --knowledge-store-size 200`
  - `python tools/annotate.py --chapters part-01-chapter-01.txt --knowledge-store-size 0`
  - Default is `20` entries; use `-1` to send the entire knowledge store.

Outputs appear in `data/annotations/` with the same filenames as the chapter inputs. The knowledge store updates automatically when new terms are found.

## Notes
- Keep `.env` private; it is gitignored.
- The tool expects Gemini to return valid JSON matching the schema described in `prompt.txt`; malformed responses will raise JSON parse errors.

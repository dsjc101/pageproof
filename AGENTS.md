# Project rules (always apply)

Project: an offline question answering assistant over one public PDF, with an honest evaluation.
Machine: Windows laptop, i5-13500H, 16 GB RAM. Assume CPU only.
Model: qwen3.5:2b through Ollama. Embeddings (step 7 only): nomic-embed-text. No cloud APIs.

## Scope
- Do only what the current prompt asks. One step per prompt, then stop.
- Every prompt lists the FILES you may create or edit. Touch nothing else. If another file must change, stop and ask.
- No refactoring, renaming, reformatting, cleanup or extra features unless the prompt asks.
- No new packages without asking. Allowed: ollama, rank-bm25, pypdf, psutil, pandas, numpy, streamlit.
- Do not change the model, chunk size, prompt text or number of retrieved chunks unless the prompt says so.

## Truth
- Never invent numbers, results, URLs, names, file contents or function parameters. If unknown, write NOT FOUND and say so.
- Files in results/ are written only by running a script. Never type or edit them.
- Never create sample, mock or placeholder data that could be mistaken for real data.
- "Done" means you ran the command. Paste the real terminal output. If it failed, say it failed.
- If unsure about a library call, check the installed package before using it.
- No question text, gold answers or test keywords anywhere in ingest.py, retrieve.py, answer.py or app.py.
- Only evaluate.py may read data/questions.csv. Never edit that file.

## Process
- First reply with a short plan (files, functions, rough line count) and wait for "go".
- After the step, list every file you changed and anything you did not finish.
- I make the git commits. Do not run git commands that change anything, and delete nothing without asking.

## Code style
- Code must run on Python 3.10. Do not use syntax or features added after 3.10.
- Plain Python that a student can explain line by line. Functions, no classes unless needed.
- Keep each file under about 120 lines. Comment the reason for a choice, not the obvious.

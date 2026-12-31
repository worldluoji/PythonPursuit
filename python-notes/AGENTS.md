# Agent Guide

## Purpose

This repository is a personal Python knowledge base for advanced topics, runtime semantics, architecture patterns, and runnable examples. It is intentionally not a basic Python syntax tutorial.

## Structure

- `notes/`: Markdown notes organized by topic:
  - `runtime/`: concurrency, asyncio, GIL, memory, GC
  - `language/`: scopes, object model, typing, copy semantics
  - `metaprogramming/`: metaclasses, descriptors, reflection
  - `patterns/`: design patterns and trade-offs
  - `architecture/`: modular design, DI, DDD, web framework comparisons
  - `database/`: SQLAlchemy, caching, transactions
  - `fastapi/`: FastAPI practices
  - `coding/`, `tools/`: coding conventions and tooling notes
- `examples/`: runnable examples corresponding to notes topics.

## Maintenance Rules

- Prefer concise, accurate notes explaining mechanisms and trade-offs over generated boilerplate.
- Do not add basic syntax tutorials (lists, dicts, loops, lambdas, etc.).
- Use lowercase English kebab-case file names for notes and snake_case for example scripts.
- Keep a metadata line below each note's H1, e.g. `> 适用版本：Python 3.13 / ... | 最后整理：2026-12`.
- When editing a note that has a related example, keep them consistent and update `README.md`, `notes/curriculum.md`, and `examples/README.md` if files move.
- Mark third-party framework notes with the tested dependency versions (e.g. FastAPI 0.115+, Pydantic 2.x, SQLAlchemy 2.x).
- Avoid committing caches, generated files, temporary outputs, or sample data unless required by an example.
- Before committing, check Markdown code fences/quotes, relative links, and `python -m compileall examples`.

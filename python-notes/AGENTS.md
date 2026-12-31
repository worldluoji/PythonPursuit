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
- When editing a note that has a related example, keep them consistent and update the README index if files move.
- Mark third-party framework notes with the tested dependency versions when possible.
- Avoid committing caches, generated files, temporary outputs, or sample data unless required by an example.

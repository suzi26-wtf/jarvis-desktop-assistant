# Contributing

1. Fork the repository.
2. Create a feature branch.
3. Add or update tests.
4. Run `ruff check .`.
5. Run `pytest`.
6. Open a pull request with a clear description.

## Skill design rules

A skill should:

- Have one clear responsibility.
- Return `SkillResult`.
- Avoid blocking the UI thread.
- Avoid arbitrary shell execution.
- Be testable without the GUI.

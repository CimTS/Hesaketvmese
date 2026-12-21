# Hesaketvmese

Code like you're creating something new.

**Code like Mark is watching.**

Hesaketvmesē is an evidence-first programming skill built around adversarial test-driven development: define the contract, try to break it, prove the tests can detect defects, and earn a green result without bypassing independent review.

The workflow emphasizes isolated witnesses, exact boundaries, state preservation, mutation resistance, bounded cleanup, narrow changes, and reproducible verification.

## Agent skill

- [SKILL.md](SKILL.md) — the canonical skill instructions.
- [agents/openai.yaml](agents/openai.yaml) — optional agent-facing interface metadata.

Invoke the installed skill as `$hesaketvmese-programming-skill` before implementation and again when preparing a change for review. Use it with the repository's existing tests and independent gate; it is not a replacement for either.

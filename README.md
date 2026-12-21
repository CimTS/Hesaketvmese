# Hesaketvmese

Code like you're creating something new.

**Code like Mark is watching.**

“Mark” is [Mark III Gate](https://github.com/CimTS/Mark-III-Gate), our open-source independent patch verifier. **Hesaketvmesē trains the builder; Mark judges the result.** Hesaketvmesē guides the agent before and during implementation. Mark independently checks patch scope, behavioral red-first evidence, the full test gate, and optional mutation testing in an isolated scratch clone. A locally green patch is not the same as a Mark approval.

Hesaketvmesē is an evidence-first programming skill built around adversarial test-driven development: define the contract, try to break it, prove the tests can detect defects, and earn a green result without bypassing independent review.

The workflow emphasizes isolated witnesses, exact boundaries, state preservation, mutation resistance, bounded cleanup, narrow changes, and reproducible verification.

## Agent skill

- [SKILL.md](SKILL.md) — the canonical skill instructions.
- [agents/openai.yaml](agents/openai.yaml) — optional agent-facing interface metadata.

Invoke the installed skill as `$hesaketvmese-programming-skill` before implementation and again when preparing a change for review. Use it with the repository's existing tests and independent gate; it is not a replacement for either.

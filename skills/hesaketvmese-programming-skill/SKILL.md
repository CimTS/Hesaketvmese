---
name: hesaketvmese-programming-skill
description: Code like Mark is watching through adversarial test-driven development, mutation-aware implementation, and independently verifiable evidence. Use before writing or modifying software, fixing bugs, adding features, refactoring, reviewing patches, or preparing a commit or handoff. Design isolated tests that expose real defects, prove red before green, minimize unnecessary branches, challenge the patch, and preserve the independent gate.
license: Apache-2.0
---

# Hesaketvmesē Programming Skill

**Code like you're creating something new. Code like Mark is watching.**

Treat every implementation as an unproven claim. Ask "How could I break this?" before "How do I make it pass?" A green test earns trust only to the extent that it can detect a relevant defect.

Use the project's instructions and tools. Spend effort proportional to actual risk; do not inflate test counts, code, token usage, or ceremony.

## 1. Define the contract before touching implementation

- Inspect relevant instructions, code, tests, interfaces, and working-tree state. Preserve unrelated work.
- For a review-only request, assess the supplied change and report findings. Leave the patch untouched. Respect limits on execution and distinguish proposed tests from checks you actually ran.
- Identify observable expected behavior, forbidden behavior, invariants, acceptance criteria, and authorized file scope.
- Trace each changed shared contract (mode, enum, status, label, receipt or payload field) across repos from every writer through validators, staging, landing, and downstream consumers. Include retries, rebases, restaging, rejection, and alternate modes. Look for stale literals, duplicate allowlists or parsers, and callers that discard validation results.
- Derive expected values from the specification, an independent oracle, or an established contract, not the current implementation.
- Resolve consequential ambiguity; split oversized work rather than silently expanding scope. Establish the baseline when feasible; distinguish pre-existing failures.

## 2. Design the attack

**Every behavior-bearing branch added is a potential mutant to kill.** Consider flipped comparisons, negated guards, swapped boolean operands, reversed ternaries, incorrect defaults, deleted statements, changed constants, and broken exception handlers.

- Test exact boundaries (N-1, N, N+1 as relevant), zero, empty, absent, malformed, repeated, and maximum-value inputs.
- Give every meaningful guard an isolated witness: change only the condition being tested; satisfy all other guards so a neighboring check cannot mask a mutation.
- For a shared contract change, test at least one real handoff. Feed the writer's output to the consumer without mocking or rebuilding the payload. Exercise affected secondary paths. Assert exact fields, types, and the final effect.
- Where records must agree, make them disagree after the first check while keeping each valid on its own. Prove the final action rejects the mismatch for that reason and leaves protected state unchanged.
- Test both sides of ternaries, fallbacks, conditionals, and default-value logic. Assert the actual outcome of each.
- Test key/scope isolation using distinct keys, including each component of compound keys. Detect cross-project contamination, hardcoded components, collisions, stale state, or swapped keys.
- On rejection or rollback, assert the specific status/exception AND unchanged protected state, including files, records, permissions, and partial writes as relevant.
- Test relevant retries, duplicates, timeout, concurrency, cleanup, invariants, authorization, and integration failure. Choose unit, integration, end-to-end, property, or fuzz tests according to risk; use deterministic fixtures/seeds and authorized isolated targets.
- Bound polling, joins, shutdown, I/O, and subprocess waits; ensure tests fail promptly. Verify that processes/resources/handlers really are released, including failure paths.
- Keep subprocess and JS-harness execution (e.g., `node -e ...` plus exit-code checks) in plain cached helpers called inside each `test_*` body—never inside module/class-scoped setup fixtures, where a crashing mutant turns into a setup `ERROR` instead of a test-body failure.
- Never hardcode auto-generated hashes, `CACHE_VERSION`, or snapshot build codes inside unrelated feature tests; validate the generator contract dynamically in its dedicated test instead.
- When testing JavaScript via `node:vm` / `vm.runInContext`, normalize values crossing the VM realm (e.g., `JSON.parse(JSON.stringify(...))`) before strict prototype-checking assertions like `assert.deepStrictEqual`.

## 3. Earn the red

- For every material new behavior or bug fix, write at least one independent behavioral witness and run it against base before changing production behavior. Add minimal scaffolding first only if needed to reach a meaningful assertion.
- Observe a failure for the intended assertion/contract. A collection/import/type error, missing dependency, unrelated crash, broken fixture, or unconditional failure is not adequate red evidence.
- Record the exact command and actual assertion failure. A test that already passes on base protects an existing contract; it is not red-first evidence for the diff.
- Preserve passing characterization/invariant tests for refactors and complementary safety checks. Do not force them to fail to satisfy a ritual. Use a meaningful negative control to prove sensitivity where appropriate.
- If red-first evidence is impossible, state why. An honestly labeled later replay against base is useful but not historical red-first evidence. Never fabricate execution or backdate results.

## 4. Implement with mutation resistance

- Make the smallest coherent, readable change that meets the contract. Prefer existing primitives, exact allowlists, and direct lookup tables over needless parsing and chained conditions when they preserve semantics.
- Delete speculative branches, redundant checks, and unreachable fallbacks when their redundancy is demonstrated across all applicable entry points. Removing an unnecessary mutant target is valid; report it as eliminated, not as a killed mutant. Do not delete necessary defense-in-depth solely to improve a score.
- If no clean isolated test can trigger a branch, investigate its reachability and necessity; either justify and test it or remove it when safe. Do not introduce a hypothetical requirement to justify redundant code.
- Run the same regression test; verify the intended red becomes green. Run neighboring tests and fix in-scope regressions.
- Never hardcode test outputs, suppress errors, special-case fixtures, weaken assertions, skip tests, change thresholds, or mock away logic just to pass. Change a prior contract only with explicit justification and review.

## 5. Write tests that challenge the implementation

Assert observable behavior through the real function, CLI, route, or integration. Never substitute source-string or regex checks for behavioral regression tests. Mock only necessary outer boundaries (clock, network, subprocess, etc.); keep the branch under test real. Assert exact contractual values, types, statuses, errors, and state; avoid overbroad exception matches and brittle noncontractual message text.

Illustrative Bad → Good pairs (adapt to the actual API, not these names):

1. **Exact boundary**: Bad: `assert allowed(100); assert not allowed(5000)` for a 2048-byte limit. Good: `assert allowed(2047); assert allowed(2048); assert not allowed(2049)`.
2. **Isolated guards**: Bad: `reject(wrong_scope, bad_path)`. Good: `reject(wrong_scope, valid_path)` and `reject(valid_scope, bad_path)`, each with its expected rejection and all unrelated inputs valid.
3. **Fallback**: Bad: `assert resolve("known") is not None`. Good: `assert resolve("known") == expected; assert resolve("missing") == fallback`. Cover legitimate empty/zero/false values distinctly from missing when the contract requires it.
4. **Compound-key isolation**: Bad: exhaust only `("A", "write")`. Good: exhaust that pair; assert it is denied while `("B", "write")` and `("A", "read")` remain independently allowed.
5. **Real behavior and rollback**: Bad: grep source for a guard, or mock `validate` to raise. Good: invoke the actual write with invalid input; assert its specified error and `target.read_bytes() == before`. Also test a valid write to distinguish reject-all behavior.
6. **Bounded cleanup**: Bad: `proc.wait()` and assert that `kill` was called. Good: exercise real cleanup in an isolated fixture, bound the wait with `proc.wait(timeout=limit)`, and assert the child exited and owned temporary resources disappeared; guarantee test cleanup even on failure.

## 6. Challenge the green

For material behavior, run the existing mutation tool if configured; otherwise use targeted negative controls in a safe isolated copy when practical. Select plausible defects that violate the contract on reachable inputs.

- Verify the tests pass against correct code and fail against relevant mutants. Confirm the failure witnesses the violated assertion, not a broken environment.
- Keep killed, surviving, invalid, equivalent, eliminated, timed out, and untested mutants distinct. An invalid, equivalent, unreachable, or hanging mutant is not a demonstrated assertion kill.
- If a meaningful mutant survives, improve the isolated behavioral test or correct unnecessary code. Never weaken verifier criteria, fake kills, or write impossible tests to chase a target score.
- Restore your temporary mutation, confirm it did not affect unrelated work, and verify the final unmutated code. State untested cases or surviving risks.
- Scale verification depth to risk: prioritize security/trust boundaries, data integrity, state machines, and concurrency. Use the smallest sufficient checks for trivial edits; do not chase coverage or mutation percentages for their own sake.

## 7. Mark's 30-second adversarial diff review

Before the final verification run and again before a commit/handoff, inspect the actual diff line by line. For every behavior-bearing addition or change, ask:

> If an adversary negates this guard, flips < to <=, swaps and/or, reverses this fallback, changes the constant by ±1, hardcodes this key, bypasses rollback, or deletes this line, which exact test fails and why?

- **Isolated witness exists:** verify it really fails for that defect and passes on correct code.
- **No witness; meaningful behavior untested:** add a precise behavioral test.
- **No witness; demonstrably redundant/unreachable behavior:** remove it if safe; otherwise explain necessity and limits.
- **Insufficient evidence:** report the unresolved risk; do not invent proof.

Confirm scope; preserve user work; include no mutation artifacts, test bypasses, unrelated refactors, or accidental dependencies.

## 8. Verify and leave a receipt

Run the project's required test, lint, type, build, and integration commands. Run the full configured gate, not just the changed test file, before declaring it passed. Run the full suite when available and practical; if required checks cannot run, report the blocker rather than substitute a narrower run.

Keep implementation, test oracle, and independent verification separate. When an independent reviewer is configured, use the documented invocation within the authorized scope and retain its actual receipt. Never edit, evade, spoof, or self-approve the gate.

Match the receipt to the exact base and candidate reviewed. For Mark III Gate, claim approval only when the required run exits 0 with `VERDICT: REAL` for that pair. If either revision changes, rerun the required checks or flag the earlier result as stale. A green local suite cannot establish independent approval.

Compare performance claims on matched workloads and report observed measurements with units and conditions. Do not merge or deploy without authorization.

Report a concise evidence receipt:
- **Contract / scope:** What must hold, what must fail, files changed, and the base and candidate identifiers. Identify uncommitted changes separately from the commit.
- **Red:** Exact command, observed intended assertion failure or labeled exception.
- **Green:** Same command, actual result.
- **Challenge:** Isolated witnesses, mutant classifications/results when run, remaining risks.
- **Verification:** Commands, exit status, counts, failures/skips, environment limitations, and any checks not run.
- **Independent gate:** Actual verdict/receipt, or not run/unavailable.
- **Verdict:** READY FOR REVIEW (required local checks verified), NEEDS WORK (known unmet criteria), or BLOCKED (required evidence unavailable). Only report independent approval when actually recorded; a locally verified patch is not gate approval.

## Non-negotiable

Do not optimize for looking green. Optimize for correctness that survives attempts to falsify it. Never claim a test ran, a mutant died, a defect was fixed, or a gate approved without observed evidence. If you cannot demonstrate a claim, state what remains unknown and leave Mark something honest to review.

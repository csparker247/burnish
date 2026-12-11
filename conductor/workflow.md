# Workflow

## Branching

- `main` is the default branch.
- Each track is worked on its own branch, named after the track ID, and merged into `main` through a pull request.

## Test-driven development: moderate

- **Required** for new and ported logic that doesn't depend on hardware or a GUI: project model, ISO and filesystem layout, cdrtools and MMC response parsing, codecs, translation migration, and settings. Write the failing test first.
- **Encouraged** for Qt UI logic that can be separated from widgets (models, validators).
- **Not blocking** for code that needs a physical drive or a running GUI. Cover it with a manual verification step in the track plan, and keep the hardware boundary behind an interface so the logic above it can be tested with fakes.
- Before porting legacy code, add characterization tests that pin down its current behavior, where that's practical.

## Commits

- Write descriptive, sentence-style messages with no type prefix, matching the repo's history ("Fixed write speed detection.", "Added Georgian translation.").
- Keep one logical change per commit. Don't mix reformatting or file moves with behavior changes.
- Commit only when asked to, or at the task boundaries a track plan defines.

## Code review

- Non-trivial changes (new modules, ported subsystems, dependency or license changes, build-system changes) go through a pull request review. `/code-review` is acceptable as the reviewer.
- Trivial changes (typos, translation updates, comments) can be self-reviewed.

## Verification checkpoints

- **After each phase** of a track: build on every platform the track targets, run the test suite, and do the manual checks listed in the plan. Pause for the user's sign-off before starting the next phase.
- Anything that touches real burning needs a manual test on hardware, or a disc image where a virtual target is possible, recorded in the track.

## Task lifecycle

1. **Pending:** listed in the track's `plan.md`.
2. **In progress:** tests written (where required), then the implementation.
3. **Verified:** builds and tests pass, and the acceptance criteria are checked.
4. **Done:** committed and marked complete in `plan.md`.

## Licensing gate

Any change that adds an asset or a dependency records its source and license, in the asset manifest or in `tech-stack.md`. Assets under non-derivative or non-commercial licenses are never added.

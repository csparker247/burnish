# Product Guidelines

## Voice and tone

Concise and direct. UI text and docs use plain language that people who aren't technical can follow: say "disc", not "media"; "burn", not "write session". Avoid cdrtools and SCSI jargon in the UI. Error messages say what happened and what to do next, for example "The disc is full. Remove some files or use a larger disc."

## Design principles

1. **Reliability over features.** A failed burn wastes a disc and the user's time. Check before writing (space, drive capabilities, unreadable source files), and never report success that hasn't been verified.
2. **Feature parity before new features.** Port what InfraRecorder already did before adding anything new.
3. **Native feel on each platform.** Use Qt's platform styles and follow each platform's conventions for menus, dialogs and file paths. Don't build a custom-themed UI.
4. **Portable core, thin UI.** Burning, project, codec and filesystem logic live in libraries with no GUI dependency, so they can be tested and driven from a CLI.
5. **License-clean by default.** Every asset and dependency has a known, compatible license, recorded in the repo.

## Standards

- All user-facing strings are translatable, from the first version of each screen.
- Destructive actions (erase, overwrite, format) always confirm first and name the drive and disc.
- Long operations show progress, can be cancelled where the hardware allows it, and keep a log the user can view.

# Name candidates (Tasks 2.1 and 2.2)

## Criteria

- Easy to say and spell after hearing it once.
- Points at burning or at optical discs.
- Not confusable with InfraRecorder, ImgBurn, Brasero, K3b, Xfburn or Nero, nor with other burning or disc tools (Burn, Toast, Etcher, SpinRite, CDBurnerXP, AnyBurn, BurnAware, SimplyBurns).
- Not the name of a large, well-known project (ruled out early: Ember, Cinder, Groove, Kindle, Forge).

## Shortlist

| Name | Says | Why it fits |
| --- | --- | --- |
| Discwright | "disc-rite" | A maker of discs, like a wheelwright. Sounds like "disc write". |
| Glassmaster | "glass-master" | The glass master is the original that pressed CDs are made from. |
| Lacquer | "lacker" | Records and early discs were cut from lacquer masters. |
| Spindle | "spin-dle" | Blank discs come on a spindle. |
| Kiln | "kiln" | Something you fire, or burn, things in. |
| Burnish | "bur-nish" | "Burn", plus the idea of finishing a surface. |
| Platter | "platter" | A disc that spins. |
| Pitland | "pit-land" | Pits and lands are how a disc stores its data. |

## Conflict check (2026-12-11)

How each source was checked:

- **GitHub:** repository search by stars, plus `gh api users/<name>` for the handle.
- **Flathub:** `flathub.org/api/v2/appstream` (3,434 app IDs).
- **Homebrew:** the formula and cask indexes from `formulae.brew.sh`.
- **winget:** the community source index (`source.msix`), searched by ID, name and moniker. GitHub code search was tried first but doesn't index `winget-pkgs` reliably.
- **Debian:** `sources.debian.org/api/search`.
- **Fedora:** `src.fedoraproject.org` rpms.
- **Domains:** NS records for `.org`, `.com` and `.app`.
- **Trademark:** a basic web search of USPTO aggregators (Justia, Markinton, Trademark Elite). This is not legal clearance.

Each registry query was sanity-checked against a name that should match (`brasero`, `k3b`, `ImgBurn`).

| Name | GitHub | Flathub | Homebrew | winget | Debian / Fedora | Domains (.org / .com / .app) | Trademark | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Discwright | `lazardjokovic/discwright` (68★, 2026), a GOG-to-burnable-disc tool; handle free | — | — | **DiscWright.DiscWright** | — | free / taken / free | None found | **Out: same-domain conflict** |
| Glassmaster | Only 0–1★ repos; handle taken (user) | — | — | — | — | taken / taken / taken | GLASSMASTER registered for building materials (Class 19, Atlas Roofing); no software mark found | Clear for software; no domains |
| Lacquer | `russ/lacquer` (210★, Rails cache), `lacquerai/lacquer` (39★); handle taken | — | `font-lacquer` | — | — | taken / taken / taken | No live software mark; heavy cosmetics use | Usable but crowded |
| Spindle | Many (886★ iSpindel, Adobe Research); handle taken (org) | — | — | — | — | taken / taken / taken | **Live software marks** (iPortfolio Class 9; Dober Class 42, 2025) | **Out: live software marks** |
| Kiln | `Kiln-AI/Kiln` (5.3k★) and others; handle taken (org) | — | — | `PDFKiln` | Fedora `kiln` | taken / taken / taken | Fog Creek's KILN (dead); Kiln Apps LLC software mark pending (2024) | **Out: crowded, pending software mark** |
| Burnish | Only small repos (≤7★); handle taken (user) | — | — | — | — | taken / taken / taken | Only a dead Class 34 filing | **Clear** |
| Platter | `mitsuhiko/platter` (333★); handle taken (org) | — | — | — | Debian `silver-platter` | free / taken / taken | **Live Class 42 software mark** (Framework Labs, registered 2026-01-13) | **Out: live software mark** |
| Pitland | Only 0★ repos; handle taken (user) | — | — | — | — | taken / taken / free | None found | **Clear**; `pitland.app` free |

Sources for the trademark search: [Glassmaster (Justia)](https://trademark.justia.com/742/55/glassmaster-74255276.html), [Lacquer (Justia)](https://trademarks.justia.com/765/37/lacquer-76537293.html), [Spindle (Justia)](https://trademark.justia.com/855/26/spindle-85526103.html), [Spindle (Markinton)](https://markinton.com/trademark/spindle-98560049), [Kiln (Markinton)](https://markinton.com/trademark/kiln-77842192), [Kiln Apps LLC (Justia)](https://trademarks.justia.com/owners/kiln-apps-llc-5791983), [Burnish (Markinton)](https://markinton.com/trademark/burnish-90074302), [Platter (Trademark Elite)](https://www.trademarkelite.com/trademark/trademark-detail/98090125/PLATTER).

The plain GitHub handle is taken for every candidate except Discwright, so the organization would need a suffix (for example `<name>-burner` or `<name>-app`). Before the name is made public, run a search in the official USPTO and EUIPO databases for Classes 9 and 42.

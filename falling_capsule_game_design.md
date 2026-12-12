# Falling Capsule: Silica Game Design

**Status:** feasibility and implementation plan  
**Audience:** one developer building a small single-player prototype  
**Target:** macOS on Apple Silicon, using Silica's hosted compiler target  
**Game identity:** original working title and original presentation; a falling-capsule match-four puzzle inspired by a familiar genre

## 1. Summary and first playable

Build a single-player puzzle game in which the player steers two-piece colored capsules into a bottle-shaped rectangular grid. Runs of at least four matching colors clear. Unsupported pieces fall, and later matches can create chains. The first playable should use a fixed-size board, three colors, bottom-anchored bug fields that grow denser and taller by level, keyboard controls, a score, level-scaled gravity, and win/loss states. It should have no menus, save system, networking, or audio requirement.

The first deliverable is a deterministic rules program that can run scripted turns and produce inspectable board states. The first graphical playable is conditional on a short platform experiment: establish a supported way to open a window, poll keys, and draw a grid from a Silica app on macOS. The repository establishes hosted compilation for Apple Silicon, but the reviewed materials do not establish a Silica-native graphics or input library. Keep that unknown visible; do not make the game rules depend on a particular graphics library.

This plan distinguishes **Verified** repository facts from **Design** decisions and **Unknowns** requiring experiments. The repository changes over time; recheck its current specification and examples before implementing any unverified syntax or API.

## 2. Verified Silica facts and limits

- Silica describes itself as a memory-safe, functional systems language with explicit effects, message-passing actors, and region-based memory without a garbage collector. It supports hosted applications as well as bare-metal development. See the [repository README](https://github.com/Silica-Language-and-Compiler/silica) and [language specification](https://github.com/Silica-Language-and-Compiler/silica/blob/main/compiler/design_documents/silica-specification.md).
- The README documents current hosted toolchain targets for macOS Apple Silicon, Linux AArch64, and Linux x86-64, and cross-compilation for the OS-free ESP32-S3. This design selects the macOS Apple Silicon hosted target. This is a target the toolchain supports, not confirmation that this game or a graphics binding already builds there.
- The README points to tutorials covering actors, regions, lists, and blocks, and to project Makefiles for app builds. Use those as the implementation references: [tutorials and how-tos](https://github.com/Silica-Language-and-Compiler/silica/tree/main/compiler/tutorials_and_howtos), [project Makefiles](https://github.com/Silica-Language-and-Compiler/silica/tree/main/project_makefiles), and [examples](https://github.com/Silica-Language-and-Compiler/silica/tree/main/examples).
- The README says a checkout's `binaries/` directory or a released compiler can be used to write Silica programs; building the compiler itself is generally unnecessary. The compiler binary is identified through its filename/link rather than a `--version` flag. See [README compiler guidance](https://github.com/Silica-Language-and-Compiler/silica#building-the-compiler).
- Silica's FFI guide says foreign libraries require a C-compatible wrapper and Silica declarations, with `dangerous_*` naming propagated through dependencies. Foreign calls execute in dedicated dangerous worker actors using the documented `spawn_dangerous`, cast-only behavior, and `external_danger` pattern. See [Designing Silica Apps That Use Foreign Functions](https://github.com/Silica-Language-and-Compiler/silica/blob/main/compiler/tutorials_and_howtos/designing_apps_with_foreign_functions.md).
- The repository describes project Makefiles and compiler trials, but the reviewed sources do **not** establish a game framework, SDL binding, graphics/window system, keyboard API, audio API, wall-clock/timer API, or a specific fixed-size array type suitable for a board. This document therefore does not prescribe invented Silica declarations or function signatures.

## 3. Scope and gameplay

### Board and pieces

Use an 8-column by 16-row logical bottle as an initial design choice. Coordinates are zero-based in the rules model; row 0 is the top. The top two rows are the spawn area. These dimensions are tuning choices, not compatibility requirements.

Each capsule has two colored halves, each with a color from a small palette (initially three colors). A falling capsule has a pivot cell, a second-half offset, and an orientation. The player can move it left or right, rotate it, and soft-drop it. A later control may hard-drop, but omit it if it complicates the first input prototype.

### Keyboard controls

Support both arrow keys and WASD as equivalent movement controls:

| Action | Primary key | Alternate key |
|---|---|---|
| Move left | Left Arrow | A |
| Move right | Right Arrow | D |
| Soft drop | Down Arrow | S |
| Rotate clockwise | Up Arrow | W |

The input adapter maps either key set to the same `Action` values; the rules module does not know which physical key was pressed. If both equivalent keys are held, treat them as one action rather than applying it twice. Define horizontal key-repeat timing in the platform adapter after the input spike; the initial rules model receives discrete movement actions and does not implement keyboard repeat itself.

### Turn and gravity rules

1. Start each level with a deterministic seed and initialize its bugs at the bottom of the bottle. Bugs may occupy gaps within the selected bottom rows, but no starting bug may be above that bottom-anchored region. Give them an original visual design; do not copy game-specific character art or assets.
2. Spawn the next two-half capsule in the top center. If both cells cannot be occupied, end the round as a loss.
3. Accept one input action at a time: left, right, rotate clockwise, soft drop, or no-op/tick. Reject a movement or rotation that would place either half outside the board or into an occupied cell.
4. Gravity attempts to move the active halves down. When downward movement is blocked, lock each half into the settled board as a normal colored piece, then resolve matches.
5. Find every maximal horizontal or vertical run of four or more connected cells of one color. A run containing only targets may count as a match, as may runs of capsule pieces; confirm and document this rule in the prototype. Mark all qualifying cells before removing any, so simultaneous runs resolve together.
6. Remove matched cells. For a two-half capsule, removing one half leaves the other as a single piece. A surviving half is no longer linked to its removed partner.
7. Apply gravity to unsupported capsule pieces. Targets are fixed in place. Repeat match detection and clearing until a resolution pass finds no new matches. Count this as a chain; award a larger score for later chain steps.
8. When all bugs on the board are cleared, advance to the next level and generate a new bottom-anchored bug field. Increase both the number of eligible rows and the bug density as the level rises. Keep score across levels. The loss condition is a blocked spawn. Gravity may also speed up by level, capped at a declared maximum speed. For a finite prototype, declare a final level and show the win state after clearing it; otherwise treat the game as endless and omit a campaign win state.

### Level bug-field progression requirement

Bug placement is a level-start operation, not a one-time random scatter. Use the seeded randomizer so the same level and seed produce the same field. Define density as the fraction of cells occupied by bugs within the eligible rows; compute a target bug count from the row count and density, then place that many bugs while respecting board bounds and the no-starting-match rule.

Proposed initial tuning values for the prototype (adjust after playtesting):

- Level 1 starts with 2 eligible rows, including the bottom row, and a target density of 25%.
- Each level adds 1 eligible row, extending the field upward from the bottom, and adds 5 percentage points of target density.
- Cap the field at 8 rows and density at 60% so the top remains open for capsule spawning.
- Ensure the generated bug count increases at each level until a cap is reached, even when integer rounding would otherwise produce the same count. Keep all added bugs within the expanded bottom-anchored region.
- Prevent an initial four-cell horizontal or vertical match; otherwise the board would clear bugs before the player acts. If the requested density cannot be placed without an initial match, use a documented fallback placement strategy rather than silently reducing density.
- For the finite first campaign, use 8 levels and show the win state after clearing level 8. An endless mode can follow later.

The exact numeric progression is a tuning choice. The required behavior is monotonic: as levels rise, the eligible bug region never shrinks, the target density never decreases, and the number of bugs grows until a declared cap. A later level must not be easier to generate than the previous one because of random placement variance.

### Open rule choices

Decide whether only capsule halves or targets can be cleared by matching, whether targets fall (the initial design says no), how split halves fall through gaps, and whether rotation uses a wall-kick. Keep the first rule set simple: targets are stationary, halves fall independently once split, and rotation has no kick. Represent each decision in rules tests so later changes are deliberate.

## 4. State model and module boundaries

### Conceptual data model

The rules need these concepts; their exact Silica syntax and storage representation must be checked against the current language specification and tutorials before coding:

- **Cell content:** empty, target(color), or capsule_piece(color, connection marker).
- **Board:** a bounded 8 x 16 collection of cell contents.
- **Active capsule:** two colors, pivot coordinate, one of four clockwise orientations (second half right, down, left, or up from the pivot), and whether each half remains paired.
- **Game phase:** ready, falling, resolving, won, or lost.
- **Game state:** board, active capsule, next capsule, score, level, chain counter, random state, and phase.
- **Action:** left, right, rotate, soft-drop, or tick.
- **Step result:** updated game state plus optional events such as moved, locked, cleared(count), chain, level-up, win, or loss.

These are domain names, not proposed Silica type declarations. Prefer a fixed-capacity board representation if the language supports one cleanly. If it does not, prototype a flat sequence of 128 cells using a documented list/block/region approach. Keep indexing and bounds checks in a tiny board module. Avoid dynamic allocation in the per-frame path unless the documented representation requires it.

### Modules

| Module | Responsibility | Boundary |
|---|---|---|
| `game_model` | Domain concepts and constants | No platform effects |
| `board` | Bounds, occupancy, read/write, gravity helpers | Pure transformations where practical |
| `rules` | Apply an action, lock, find/clear matches, resolve gravity/chains, update score | Deterministic input state to output state/events |
| `randomizer` | Produce reproducible capsule pairs and level bug fields from a stored seed/state | Deterministic; no ambient random source; bug placement receives the level's row and density settings |
| `game_session` | Own current state, accept actions, advance ticks | May be a simple actor if the app runtime needs an event owner |
| `platform_input` | Convert physical key events to game actions | Platform-specific edge |
| `platform_render` | Convert immutable game state/events to pixels or text | Platform-specific edge |
| `platform_clock` | Supply elapsed/fixed ticks | Platform-specific edge; only add if a documented timer source exists |
| `platform_audio` | Optional sound event playback | Deferred; no audio assumption |

Keep the rules as ordinary deterministic functions if Silica's current effect/type rules allow it. Actors are probably unnecessary for a single local game loop: message passing could add state synchronization without helping the core puzzle simulation. An actor becomes useful if the selected window/input library is asynchronous, or to isolate a blocking platform call. If FFI is needed, Silica's FFI guide specifically calls for a dedicated dangerous worker boundary; keep rendering/input FFI out of `rules` and pass simple requests/results across that boundary.

## 5. Determinism and update timing

The rules must not read a clock, keyboard, or graphics surface. The host loop translates inputs into `Action` values and advances the model with explicit ticks. Given the same initial seed and action/tick sequence, the model must produce the same sequence of states and events.

Use a logical tick counter or explicit `tick` action. Do not bake frame rate into movement. When a platform clock is available, its adapter accumulates elapsed time and sends zero or more fixed logical ticks; the rules use a named gravity interval in ticks. Clamp excessive elapsed time to avoid a long catch-up loop after the app is paused. If a clock API cannot be verified, the scripted prototype can advance ticks manually and still validate gameplay.

Store the randomizer state in `GameState`; generate the next pair from that state. This allows reproducible bug reports and exact replay tests. Do not use wall-clock time as the implicit seed in rules tests.

## 6. Rendering and input plan

### First prototype: headless scripted rules

Start with Silica's documented app-build path and the repository's existing trial conventions. Script a seed plus a sequence of actions/ticks, then compare resulting board snapshots and event traces against expected results. The repository uses a trial tree and `.scout` goldens for compiler tests; whether that harness can conveniently host this game's app tests must be checked. Do not claim that the compiler trial harness is a general game test framework.

If practical, add a text board snapshot as a debug representation. Repository materials reviewed here do not prove a Silica terminal-input/output API, so do not make interactive terminal play a prerequisite. A tiny platform-specific console/terminal adapter could be explored, but treat it as an experiment.

### Second prototype: graphical shell

For the first playable, test the smallest macOS Apple Silicon window/input/rendering path compatible with Silica. Candidate approach: a tiny C wrapper around a readily available cross-platform library such as SDL, with a fixed grid renderer and keyboard polling. This is only a candidate, not a verified Silica dependency or repository-supported integration.

Before committing to it, make a spike that proves all of the following in isolation: open and close a window, poll four keys, draw a rectangle, present a frame, build and link through the Silica project Makefile flow, and run on the selected macOS host. If any step fails, compare alternatives: a minimal native macOS wrapper, or a separate frontend that exchanges deterministic action/state records with a Silica rules executable. Pick the least complex working route and record it in an implementation decision note.

If using FFI:

1. Keep all C declarations, wrapper source, metadata, and link configuration in a narrowly scoped platform adapter.
2. Follow current Silica FFI docs exactly. Where the rules require it, mark dependent modules `dangerous_*`, spawn a dedicated dangerous worker, keep its behavior cast-only, execute wrapper calls inside `external_danger`, and supervise it.
3. Pass small fixed-width values and explicit records; do not expose library-owned handles, callbacks, or pointers to gameplay code.
4. Keep `rules` and `board` independent of that boundary, so the headless build can compile and test without the graphics library.

Defer audio. Add it only after the window/input/render loop is stable and only after an audio API and its FFI boundary are verified.

## 7. Implementation sequence and acceptance criteria

### Milestone 0 — toolchain and language feasibility

Read the current specification sections on records/variants, integer types, functions, lists/blocks, regions, effects, actors, and module imports. Inspect a small example and the closest project Makefile. Identify the host compiler binary for macOS Apple Silicon and confirm how a project is compiled and run.

**Complete when:** a minimal Silica app builds through the repository's documented project workflow, and a written note lists the exact supported representation for cells, coordinates, board storage, and deterministic state.

### Milestone 1 — board and scripted turns

Implement bounded coordinate helpers, board initialization, capsule spawn, legal horizontal move, rotation, gravity attempt, and lock behavior. Use a hand-authored sequence rather than random play.

**Complete when:** tests cover boundaries and collisions, and scripted snapshots match the expected boards after each action.

### Milestone 2 — match and chain resolution

Implement maximal run detection in four directions, simultaneous clear marking, split-capsule handling, independent gravity, repeated resolution, win/loss, scoring, and level progression.

**Complete when:** every case in Section 8 has a repeatable test with an expected state/event trace.

### Milestone 3 — playable platform spike

Prototype window, key input, drawing, and fixed ticks separately from the model. Choose the platform integration only after the spike succeeds.

**Complete when:** a visible board renders, keyboard actions affect the game, the app can close cleanly, and one full round can be played. The selected integration path and any FFI modules are documented.

### Milestone 4 — usability pass

Add a title/start screen if needed, next-pair preview, score/level/targets remaining, pause/restart, simple original colors/shapes, and optional sound.

**Complete when:** a player can start, understand controls, finish or lose, and restart without restarting the process. Audio remains optional.

## 8. Test plan and sample boards

Keep rule tests independent of graphics, input, audio, and real time. Each test supplies a complete board/state and action, then checks both resulting state and emitted events. Use fixtures and snapshots only if the documented Silica test/build conventions support them; otherwise run small deterministic scenario programs and compare their output with checked-in expected traces.

Notation: `.` empty; `R`, `G`, `B` capsule pieces; `r`, `g`, `b` fixed targets. Examples show only the relevant sub-board; all unspecified cells are empty. A row is written left-to-right.

1. **Blocked move:** row `R . .` where `R` is at column 0; move left. Expected: state unchanged, no move event.
2. **Blocked rotation:** place an obstacle at the cell required by clockwise rotation. Expected under the initial no-kick rule: orientation and both capsule coordinates unchanged.
3. **Land and lock:** active horizontal `R-G` with support below one half. Expected: gravity is rejected for the pair; both halves lock in their current valid cells, then resolution begins.
4. **Horizontal match:** settled row `. R R R R .`. Expected: all four cells marked before removal and then empty after the resolution step; one clear event with count four.
5. **Vertical match:** column values `B, B, B, B` contiguous. Expected: same as horizontal.
6. **Simultaneous crossing:** a plus-shaped run of four-or-more same-color cells horizontally and vertically through a shared cell. Expected: union of both runs clears once; shared cell is not double-counted.
7. **Split pair:** paired `R-G` has the `R` half cleared. Expected: the surviving `G` becomes an independent piece and falls if unsupported.
8. **Gravity after clear:** a stack of capsule pieces sits above a cleared gap. Expected: unsupported pieces fall to the lowest supported cells without changing order; then match detection runs again.
9. **Chain:** arrange a first clear that causes pieces to fall into a second run. Expected: second run clears in a later resolution pass and chain count increments.
10. **Spawn blocked:** occupy either spawn cell. Expected: game enters lost phase and emits loss once; no partial capsule appears.
11. **Target completion:** clear the final target. Expected: won phase; no new capsule spawns.
12. **Replay determinism:** same seed and action/tick sequence twice. Expected: identical snapshots and event traces at every step.
13. **Full capsule rotation:** start with red at the pivot and blue as the second half. Expected after two successful clockwise turns: blue is on the pivot's left and red remains at the pivot, so their spatial order is blue/red. Four turns return to the original positions.
14. **Bottom-anchored bug field:** generate a level's starting field for several seeds. Expected: every bug lies in one of the configured bottom rows, with no initial four-cell run.
15. **Level field growth:** generate fields for levels 1 through 8 using the same seed. Expected: the eligible row count and density rise by level until their caps; bug counts rise until the level-8 cap; no field places bugs above its eligible rows.

For gravity tests, define “unsupported” precisely: a capsule piece falls one cell if the cell below is empty; repeat until stable. If pieces can fall in a column, update from bottom to top to avoid a piece moving twice in one pass, or specify an equivalent stable compaction algorithm and test it.

## 9. Debugging and observability

- Include a stable board dump with row/column coordinates, active capsule, phase, score, level, randomizer state, and pending resolution stage.
- Include the action index and seed in failure output so a scenario can be replayed exactly.
- Emit one compact event per meaningful rules transition: lock, clear, gravity settle, chain increment, level-up, win, or loss.
- Keep rendering derived from state; do not store color/animation artifacts in the rules board.
- If animation is later added, model it as presentation timing driven by events. Do not delay or mutate deterministic clearing rules to make an animation work.

## 10. Risks and investigation tasks

| Unknown or risk | Small investigation before committing |
|---|---|
| Exact current Silica syntax and support for tagged variants/records | Read current specification and compile a tiny model of `Cell`, `Coord`, and `Action`; update names and representation from compiler feedback. |
| Fixed-size arrays or efficient bounded board representation | Inspect current lists/blocks tutorials and examples; prototype 128-cell storage and indexing. Record any bounds/effect constraints. |
| User app compilation and linking workflow | Follow the current project Makefile tutorial with the smallest app; verify target naming and whether a hosted `main` convention exists. |
| Graphics/window/key APIs | Search current examples and docs; run the five-operation macOS spike described in Section 6. Do not infer library availability from generic hosted support. |
| Silica FFI/runtime support for the selected graphics library | Check current FFI wrapper spec, dangerous FFI model, platform build files, and link support; prototype one harmless call before designing the full adapter. |
| Timer and keyboard event effects | Search the current specification/tutorials and platform libraries; otherwise keep tick advancement and actions explicit at the boundary. |
| Test harness applicability | Inspect current trial conventions and app Makefiles; establish whether deterministic executable output can be compared without modifying the compiler trial harness. |
| Allocation/region ergonomics for repeatedly updated state | Prototype one immutable game-state transition and one board update with documented region rules; avoid guessing lifetime behavior. |
| Simultaneous match and gravity semantics | Resolve with fixtures and written rules before tuning scoring or animations. |

## 11. Repository references

- [Silica repository README](https://github.com/Silica-Language-and-Compiler/silica)
- [Language specification](https://github.com/Silica-Language-and-Compiler/silica/blob/main/compiler/design_documents/silica-specification.md)
- [Tutorials and how-tos index](https://github.com/Silica-Language-and-Compiler/silica/tree/main/compiler/tutorials_and_howtos)
- [Examples](https://github.com/Silica-Language-and-Compiler/silica/tree/main/examples)
- [Project Makefiles](https://github.com/Silica-Language-and-Compiler/silica/tree/main/project_makefiles)
- [Designing apps with foreign functions](https://github.com/Silica-Language-and-Compiler/silica/blob/main/compiler/tutorials_and_howtos/designing_apps_with_foreign_functions.md)
- [Trials](https://github.com/Silica-Language-and-Compiler/silica/tree/main/trials)

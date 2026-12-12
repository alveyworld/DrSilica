# Falling Capsule

A match-four puzzle for the terminal, written in [Silica](https://github.com/Silica-Language-and-Compiler/silica).
The rules follow the plan in `falling_capsule_game_design.md`: an 8 by 16 bottle, three colours, two-half capsules, chain
scoring, and won and lost states. Names and art are original: bugs are `@@`, capsule halves are `[]`, in red, green and blue.

## Play

```sh
make SILICA_COMPILER=/path/to/silica-compiler
./play.sh
```

`play.sh` turns off line buffering while the game runs, so each key counts as soon as you press it.
Run `./falling_capsule` directly if you prefer; then each key needs Enter.

| Key | Action |
| --- | ------ |
| `Enter` | start the round (a new round waits for Enter) |
| `a` or Left Arrow | move left |
| `d` or Right Arrow | move right |
| `w` or Up Arrow | rotate clockwise (no wall-kick: a blocked rotation does nothing) |
| `s` or Down Arrow | move down one row |
| `x` | drop at once |
| `p` | pause or resume |
| `r` | restart with a new round |
| `q` | quit |

## Rules

- **Board:** 8 columns by 16 rows, row 0 at the top. Level 1 starts with 4 bugs in the bottom 2 rows. Every later level adds a row upward and increases the target density by 5 percentage points. The field caps at 8 rows and 60% density; bug placement stays in those bottom rows and avoids starting matches.
- **Capsule:** two halves. The first half is the pivot; `w` rotates clockwise through four orientations. After two turns, the halves exchange sides around the pivot, so red/blue can become blue/red. It spawns at the top centre.
- **Landing:** a capsule that cannot move down locks in place, both halves together, and stays joined.
- **Matching:** four or more cells of one colour in a row or a column clear. Bugs and capsule halves count together.
  Crossing runs share their cells and clear once.
- **Joined and loose halves:** when a clear removes one half of a joined capsule, the other half becomes loose and falls.
  Loose halves fall down their column until something is under them. Bugs never fall.
- **Ready:** a new round shows the capsule and waits for Enter; gravity does not run until then.
- **Chains:** after a clear, things fall and may make new runs. Chain step *k* scores cleared cells × 10 × *k*.
- **Levels:** clearing every bug clears the current field and starts the next level on a fresh board. The score and seed stream carry over; the next field has more rows and bugs. The campaign ends after level 8.
- **Won:** after clearing level 8, the campaign is complete and no capsule spawns.
- **Lost:** when the next capsule's cells are already taken, the round is lost.
- **Gravity:** starts at a row every 600 ms and is 50 ms faster per level, never faster than 200 ms a row. The level shows in the header.

## Files

| File | What it is |
| ---- | ---------- |
| `game_model.silica` | Per-level bug rows and density, campaign length, and gravity interval. |
| `grid.silica` | The board: cell codes, gravity, joining and matching helpers. No effects. |
| `randomizer.silica` | Seeded random numbers, capsule colors, and exact-count bug placement in the bottom rows. No effects. |
| `rules.silica` | The rules and the state: moves, landing, matching, chains, phases, the event log, keys. No effects. |
| `render.silica` | The screen and the debug dump, derived from the state only. No effects. |
| `dangerous_falling_capsule.silica` | The app: an owner actor that reads keys, runs the gravity timer and draws the screen. |
| `dangerous_console.silica`, `dangerous_console_stdin_carrier.silica` | Standard-input support, copied from Silica's standard library (Apache 2.0; see `LICENSE-Silica`). |
| `dangerous_exposure_source/` | The console C wrapper and its metadata, the same files the stdin trials use. |
| `Makefile` and the `silica_*`, `topo_*`, `subdir_stub.mk` files | The project build from Silica's `project_makefiles/`. Two changes to the Makefile: the entry module is `dangerous_falling_capsule` instead of `main`, and the console wrapper library is built before the program is compiled. |
| `play.sh` | Runs the game with line buffering off. |
| `tests/run_logic_tests.sh` | Compiles the rules and the tests, runs them, and exits non-zero if any check fails. |
| `tests/gen_tests.py` | Writes `tests/logic_tests.silica_src`, the test program: the design doc scenarios plus checks for events, phases, the next capsule, the chain counter and the dump. |
| `falling_capsule_game_design.md` | The design plan and level bug-field progression. |

## Tests

```sh
SILICA_COMPILER=/path/to/silica-compiler tests/run_logic_tests.sh
```

The scenarios in section 8 of the design doc print PASS or FAIL: blocked move, blocked rotation, land and lock,
horizontal match, vertical match, simultaneous crossing, split pair, gravity and chain, blocked spawn, field completion,
replay determinism, and full capsule rotation. Other checks cover the next capsule, the chain counter,
the event trace (`move;`, `rotate;`, `fall;`, `lock;`, `clear:N;`, `chain:N;`, `spawn;`, `lost;`, `won;`, `pause;`, `resume;`,
`restart;`), no spawn after a win, the loss logged once, pause and restart, the action count, the debug dump, seeded
new rounds, and advancing to the next bug field. The bottom-anchored bug field (scenario 14) and the level growth
(scenario 15) are checked for five seeds and all eight levels. The suite prints 29 PASS lines when everything passes.

The test source is `tests/logic_tests.silica_src`, with a `.silica_src` extension so the game build does not pick it up.
Regenerate it with `python3 tests/gen_tests.py` after editing the scenarios.

## Notes and deviations from the design doc

- **Board encoding (Milestone 0):** each cell is one byte in a 128-byte string. The encoding table is at the top of
  `rules.silica` and `grid.silica`. Joined and loose halves are separate characters, so the rules never need a second array.
- **Rules are deterministic:** the seed is passed in. The app takes it from the monotonic clock at start; the rules never read a clock.
  The gravity timer lives in the app, not the rules.
- **Matches can include bugs.** This version counts bugs and capsule halves together.
- **Hard drop is included** (`x`). The doc listed it as optional.
- **Event trace:** each action leaves its events in the state's `events` field, in order: start, restart, move, rotate, fall, pause, resume, lock, clear:N, settle, chain:N, level:N, spawn, won, lost (see the header of `rules.silica`).
- **Next capsule:** the preview is shown in the header line; the next pair is drawn from the seed when the capsule before it locks.
- **Action index:** counts key presses in the current round; restarting resets it.
- **Arrow keys** are read from the terminal's escape sequences. An arrow split across two reads is not recognised.
- **Title screen:** the ready state shows the controls and the Enter prompt on the board; there is no separate screen.
- **Resolving phase:** not a visible state. A landing resolves all its clears and chains in one step, so there is nothing to wait on.
- **Not implemented:** sound (the doc marks it optional and deferred).
- **Tested on macOS (Apple Silicon) only,** with the `silica-compiler` from the Silica repository's `binaries/` directory.

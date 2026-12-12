# Generates tests/logic_tests.silica_src: the design-doc scenarios (section 8) and the checks for the event
# trace, the next capsule, the chain counter, pause and restart (sections 3, 4 and 9).
# Boards are written as 16 rows of 8 characters, so the scenarios can be read against the doc.
G = '{ board: string, r: int64, c: int64, orientation: int64, a: string, b: string, na: string, nb: string, score: int64, rng: int64, chain: int64, phase: atom, events: string, action: int64, level: int64, cleared: int64 }'

def board_expr(cells):
    rows = [['.'] * 8 for _ in range(16)]
    for (r, c), ch in cells.items():
        rows[r][c] = ch
    strs = [''.join(x) for x in rows]
    e = '"%s"' % strs[0]
    for s in strs[1:]:
        e = 'concat(%s, "%s")' % (e, s)
    return e

def start(cells, r, c, horiz, a, b, na='G', nb='B'):
    return ('{ board: %s, r: %d, c: %d, orientation: %s, a: "%s", b: "%s", na: "%s", nb: "%s", score: 0, rng: 7, chain: 0, phase: :falling, events: "", action: 0, level: 1, cleared: 0 }'
            % (board_expr(cells), r, c, '0' if horiz else '3', a, b, na, nb))

def start_level(cells, r, c, horiz, a, b, level):
    return start(cells, r, c, horiz, a, b).replace('level: 1', 'level: %d' % level)

def start_o(cells, r, c, o, a, b, na='G', nb='B'):
    return ('{ board: %s, r: %d, c: %d, orientation: %d, a: "%s", b: "%s", na: "%s", nb: "%s", score: 0, rng: 7, chain: 0, phase: :falling, events: "", action: 0, level: 1, cleared: 0 }'
            % (board_expr(cells), r, c, o, a, b, na, nb))

EMPTY = {}
C2 = {(6, 3): 'r'}   # clockwise from the spawn orientation swings the second half below the pivot
TG = (13, 7)   # a target out of the way, so a round never ends by accident
tests = []

def add(title, body):
    tests.append((title, body))

HELPERS = '''
// Design doc section 8, scenarios 14 and 15: the bug field for one level and seed.
fn bottom_ok(board: string, i: int64, rows: int64) -> boolean {
    case i == 128 of {
        true -> true;
        false -> case grid@is_target(grid@at(board, i)) and (i / 8 < 16 - rows) of {
            true -> false;
            false -> bottom_ok(board, i + 1, rows)
        }
    }
}

fn field_ok(seed: int64, level: int64) -> boolean {
    p: (string, int64) <- randomizer@place_targets(grid@dots(128, ""), game_model@bug_count(level), game_model@bug_rows(level), seed);
    case p of {
        (board: string, s: int64) -> bottom_ok(board, 0, game_model@bug_rows(level)) and (grid@count_targets(board, 0) == game_model@bug_count(level)) and not rules@has_match(board)
    }
}

fn fields_ok(seed: int64, level: int64) -> boolean {
    case level > 8 of {
        true -> true;
        false -> field_ok(seed, level) and fields_ok(seed, level + 1)
    }
}

fn growth_ok(level: int64) -> boolean {
    case level > 8 of {
        true -> true;
        false -> (game_model@bug_count(level) >= game_model@bug_count(level - 1)) and (game_model@bug_rows(level) >= game_model@bug_rows(level - 1)) and (game_model@bug_density_percent(level) >= game_model@bug_density_percent(level - 1)) and growth_ok(level + 1)
    }
}
'''

# 1. Blocked move: a capsule against the left wall; move left changes nothing and logs nothing.
add('1 blocked move: left wall', f'''
fn t() -> boolean {{
    g0: {G} <- {start(EMPTY, 5, 0, True, 'R', 'G')};
    g1: {G} <- rules@command(g0, "a");
    check("1 blocked move: left wall leaves the capsule where it was", (g1.r == 5) and (g1.c == 0) and (g1.orientation == 0) and (g1.events == ""))
}}''')

# 2. Blocked rotation: an obstacle where the rotated second half would go.
add('2 blocked rotation', f'''
fn t() -> boolean {{
    g0: {G} <- {start(C2, 5, 3, True, 'R', 'G')};
    g1: {G} <- rules@command(g0, "w");
    check("2 blocked rotation: orientation and both cells unchanged (no kick)", (g1.orientation == 0) and (g1.r == 5) and (g1.c == 3))
}}''')

# 3. Land and lock: support under one half; the capsule locks where it is, the next capsule comes down.
cells3 = {(15, 3): 'r', TG: 'g'}
exp3 = {(14, 3): 'R', (14, 4): 'F', (15, 3): 'r', TG: 'g'}   # joined halves: R points right, F points left
add('3 land and lock', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells3, 14, 3, True, 'R', 'G')};
    g1: {G} <- rules@tick(g0);
    check("3 land and lock: both halves lock on the board, round goes on", (g1.board == {board_expr(exp3)}) and (g1.phase == :falling))
}}''')

# 3b. Next capsule: the falling pair becomes the previous preview, and the preview is redrawn.
add('3b next capsule', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells3, 14, 3, True, 'R', 'G', 'B', 'R')};
    g1: {G} <- rules@tick(g0);
    check("3b next capsule: the preview becomes the falling capsule, back at the top centre", (g1.a == "B") and (g1.b == "R") and (g1.r == 0) and (g1.c == 3))
}}''')

# 4. Horizontal match of four.
cells4 = {(15, 1): 'X', (15, 2): 'X', TG: 'g'}
exp4 = {TG: 'g'}
add('4 horizontal match', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells4, 14, 3, True, 'R', 'R')};
    g1: {G} <- rules@tick(rules@tick(g0));
    check("4 horizontal match: four cells clear, score 40, events lock clear spawn", (g1.board == {board_expr(exp4)}) and (g1.score == 40) and (g1.events == "lock;clear:4;spawn;") and (g1.chain == 1))
}}''')

# 5. Vertical match of four in column 5.
cells5 = {(14, 5): 'V', (15, 5): 'V', TG: 'g'}
exp5 = {TG: 'g'}
add('5 vertical match', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells5, 8, 5, False, 'B', 'B')};
    g1: {G} <- rules@tick(rules@tick(rules@tick(rules@tick(rules@tick(rules@tick(g0))))));
    check("5 vertical match: four cells in column 5 clear, score 40", (g1.board == {board_expr(exp5)}) and (g1.score == 40))
}}''')

# 6. Simultaneous crossing: a row of four and a column of four share (13,2); seven cells go once.
cells6 = {(13, 0): 'W', (13, 1): 'W', (10, 2): 'W', (11, 2): 'W', (12, 2): 'W', (14, 2): 'r', (14, 3): 'r', TG: 'g'}
exp6 = {(14, 2): 'r', (14, 3): 'r', TG: 'g'}
add('6 simultaneous crossing', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells6, 13, 2, True, 'G', 'G')};
    g1: {G} <- rules@tick(g0);
    check("6 crossing: union of seven cells clears once, score 70", (g1.board == {board_expr(exp6)}) and (g1.score == 70))
}}''')

# 7. Split pair: the R half is cleared, the G half above it falls.
cells7 = {(15, 0): 'X', (15, 1): 'X', (15, 2): 'X', TG: 'g'}
exp7 = {(15, 3): 'W', TG: 'g'}   # the joined G above the cleared R is loose and falls
add('7 split pair', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells7, 13, 3, False, 'R', 'G')};
    g1: {G} <- rules@tick(rules@tick(rules@tick(g0)));
    check("7 split pair: G half falls to row 15 after R is cleared", (g1.board == {board_expr(exp7)}) and (g1.score == 40))
}}''')

# 8/9. Gravity after clear, then a chain: the G pieces fall into a second run.
cells8 = {(15, 0): 'X', (15, 1): 'X', (15, 2): 'X', (14, 2): 'W', (13, 0): 'W', (13, 1): 'W', TG: 'g'}
exp8 = {TG: 'g'}   # both chain steps clear; only the target is left
add('8/9 gravity and chain', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells8, 13, 3, False, 'R', 'G')};
    g1: {G} <- rules@tick(rules@tick(rules@tick(g0)));
    check("8/9 chain: first clear drops pieces into a second run; scores 40 then 80", (g1.board == {board_expr(exp8)}) and (g1.score == 120))
}}''')

# 8b. The chain counter and its events.
add('8b chain counter and events', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells8, 13, 3, False, 'R', 'G')};
    g1: {G} <- rules@tick(rules@tick(g0));
    g2: {G} <- rules@tick(g1);
    check("8b chain: chain is 2 and the last landing logs both clears", (g2.chain == 2) and (g2.events == "lock;clear:4;settle;chain:2;clear:4;spawn;"))
}}''')

def ticks(n):
    return '(' * n + 'g0' + ''.join(')' for _ in range(n))

# 10. Spawn blocked: the next capsule cannot appear. Loss is emitted once; later ticks add no events.
cells10 = {(0, 3): 'r'}
add('10 spawn blocked', f'''
fn ticks(g: {G}, n: int64) -> {G} {{
    case n == 0 of {{
        true -> g;
        false -> ticks(rules@tick(g), n - 1)
    }}
}}

fn t() -> boolean {{
    g0: {G} <- {start(cells10, 0, 0, True, 'R', 'G')};
    g1: {G} <- ticks(g0, 16);
    g2: {G} <- rules@tick(g1);
    check("10 spawn blocked: phase is lost, loss logged once, later ticks log nothing", (g1.phase == :lost) and (g1.events == "lock;lost;") and (g2.phase == :lost) and (g2.events == ""))
}}''')

# 11. Clearing a bug field starts the next level with a fresh field.
cells11 = {(15, 0): 'r', (15, 1): 'r', (15, 2): 'r'}
add('11 field completion', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells11, 14, 3, True, 'R', 'R')};
    g1: {G} <- rules@tick(rules@tick(g0));
    check("11 field completion: level 2 starts with 8 bugs, score carries over", (g1.level == 2) and (grid@count_targets(g1.board, 0) == game_model@bug_count(2)) and (g1.score == 50) and (g1.events == "lock;clear:5;level:2;spawn;"))
}}''')

# 11b. After the final level is won, no capsule spawns: keys and gravity change nothing.
add('11b no spawn after campaign win', f'''
fn t() -> boolean {{
    g0: {G} <- {start_level(cells11, 14, 3, True, 'R', 'R', 8)};
    g1: {G} <- rules@tick(rules@tick(g0));
    g2: {G} <- rules@command(g1, "x");
    g3: {G} <- rules@tick(g2);
    check("11b after campaign win: drop and gravity change nothing and log nothing", (g2.r == g1.r) and (g2.c == g1.c) and (g2.board == g1.board) and (g2.phase == :won) and (g3.events == "") and (g3.phase == :won))
}}''')

# 12. Replay determinism: the same seed and key sequence give the same board, score and phase.
keys = '\\n' + 'adwsxadwsxadwsx'
add('12 replay determinism', f'''
fn play(keys: string, i: int64, g: {G}) -> {G} {{
    case i == length_bytes(keys) of {{
        true -> g;
        false -> play(keys, i + 1, rules@command(rules@tick(g), substring(keys, i, i + 1)))
    }}
}}

fn t() -> boolean {{
    a: {G} <- play("{keys}", 0, rules@new_game(99));
    b: {G} <- play("{keys}", 0, rules@new_game(99));
    check("12 replay determinism: two runs match exactly", (a.board == b.board) and (a.score == b.score) and (a.phase == b.phase) and (a.r == b.r) and (a.c == b.c) and (a.rng == b.rng))
}}''')

# 13. Event trace: moves and rotations log themselves.
add('13 event trace: move and rotate', f'''
fn t() -> boolean {{
    g0: {G} <- {start(EMPTY, 5, 3, True, 'R', 'G')};
    g1: {G} <- rules@command(g0, "d");
    g2: {G} <- rules@command(g1, "w");
    check("13 events: a move logs move; a rotation logs rotate; each key counts as an action", (g1.events == "move;") and (g2.events == "rotate;") and (g2.action == 2))
}}''')

# 14. Pause: p stops gravity; p resumes it; restart starts a new round.
add('14 pause, resume, restart', f'''
fn t() -> boolean {{
    g0: {G} <- {start(EMPTY, 5, 3, True, 'R', 'G')};
    g1: {G} <- rules@command(g0, "p");
    g2: {G} <- rules@tick(g1);
    g3: {G} <- rules@command(g2, "p");
    g4: {G} <- rules@command(g3, "r");
    check("14 pause: paused stops gravity, resume and restart log their events, restart is a fresh round", (g1.phase == :paused) and (g1.events == "pause;") and (g2.r == 5) and (g2.events == "") and (g3.phase == :falling) and (g3.events == "resume;") and (g4.phase == :ready) and (g4.score == 0) and (g4.events == "restart;"))
}}''')

# 15. Debug dump: the status line gives the phase, score, seed state and action index (design doc section 9).
add('15 debug dump header', f'''
fn t() -> boolean {{
    g0: {G} <- {start(EMPTY, 5, 3, True, 'R', 'G')};
    g1: {G} <- rules@command(g0, "d");
    d: string <- render@dump(g1);
    _: boolean <- check("15 dump: status line starts with phase, score, seed and action", substring(d, 0, 13) == "phase falling" and (length_bytes(d) > 40));
    check("15 dump: status line shows action 1 after one key", substring(d, 0, 81) == "phase falling  score 0  seed 7  action 1  level 1  chain 0  bugs 0  events move;\n")
}}''')

# 16. Ready: a new round waits for Enter; gravity does nothing until then; Enter starts it.
add('16 ready and start', f'''
fn t() -> boolean {{
    g0: {G} <- rules@new_game(5);
    g1: {G} <- rules@tick(g0);
    g2: {G} <- rules@command(g0, "\\n");
    check("16 ready: no gravity while ready; Enter starts the round", (g0.phase == :ready) and (g1.r == g0.r) and (g1.events == "") and (g2.phase == :falling) and (g2.events == "start;") and (g2.action == 1))
}}''')

# 17. Clearing the whole bug field starts the next level with a larger bottom-anchored field.
cells17 = {(15, 0): 'r', (15, 1): 'r', (15, 2): 'r', (15, 3): 'r'}
add('17 level up and gravity', f'''
fn t() -> boolean {{
    g0: {G} <- {start(cells17, 14, 4, True, 'R', 'R')};
    g1: {G} <- rules@tick(rules@tick(g0));
    check("17 level: clearing all bugs starts level 2 with 8 new bottom bugs", (g1.level == 2) and (g1.cleared == 4) and (grid@count_targets(g1.board, 0) == game_model@bug_count(2)) and (g1.events == "lock;clear:6;level:2;spawn;") and (game_model@gravity_ms(2) == 550) and (game_model@gravity_ms(100) == 250) and (game_model@gravity_ms(1) == 600))
}}''')

# 18. Full turn: four clockwise rotations on an open board return to the start orientation.
add('18 full clockwise turn', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(EMPTY, 10, 3, 0, 'R', 'G')};
    g1: {G} <- rules@command(g0, "w");
    g2: {G} <- rules@command(g1, "w");
    g3: {G} <- rules@command(g2, "w");
    g4: {G} <- rules@command(g3, "w");
    check("18 turn: right, down, left, up, right; pivot never moves", (g1.orientation == 1) and (g2.orientation == 2) and (g3.orientation == 3) and (g4.orientation == 0) and (g4.r == 10) and (g4.c == 3) and (g1.events == "rotate;"))
}}''')

# 19. Spawn row: a capsule at the top can turn down and left, but not up (its second half would leave the board).
add('19 rotation at the spawn row', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(EMPTY, 0, 3, 0, 'R', 'G')};
    g1: {G} <- rules@command(g0, "w");
    g2: {G} <- rules@command(g1, "w");
    g3: {G} <- rules@command(g2, "w");
    check("19 spawn row: down and left work at row 0; up is blocked by the top edge", (g1.orientation == 1) and (g2.orientation == 2) and (g3.orientation == 2) and (g3.events == ""))
}}''')

# 20. Left wall: a capsule with its second half at column 0 cannot turn to point left.
add('20 left wall rotation', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(EMPTY, 5, 0, 1, 'R', 'G')};
    g1: {G} <- rules@command(g0, "w");
    check("20 left wall: turning left from column 0 is blocked", (g1.orientation == 1) and (g1.c == 0) and (g1.events == ""))
}}''')

# 21. Right wall: a capsule at column 7 with its second half pointing down can turn left (the second half moves inside the board).
add('21 right wall rotation', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(EMPTY, 5, 7, 1, 'R', 'G')};
    g1: {G} <- rules@command(g0, "w");
    check("21 right wall: from down, turning left at column 7 is allowed", (g1.orientation == 2) and (g1.c == 7))
}}''')

# 22. Landing after a turn: the pivot and second half keep their joined directions.
cells22 = {(15, 3): 'r', TG: 'g'}
exp22 = {(13, 3): 'O', (14, 3): 'E', (15, 3): 'r', TG: 'g'}   # red pivot joined down (O); green second joined up (E)
add('22 landing after rotation', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(cells22, 13, 3, 1, 'R', 'G')};
    g1: {G} <- rules@tick(g0);
    check("22 landing after a turn: pivot R joined down, second G joined up, both stay put", (g1.board == {board_expr(exp22)}) and (g1.phase == :falling))
}}''')

# 13. Full capsule rotation (doc scenario 13): two clockwise turns put the second half on the left; four return.
add('13 two turns, four turns', f'''
fn t() -> boolean {{
    g0: {G} <- {start_o(EMPTY, 10, 3, 0, 'R', 'B')};
    g2: {G} <- rules@command(rules@command(g0, "w"), "w");
    g4: {G} <- rules@command(rules@command(g2, "w"), "w");
    check("13 rotation: after two turns blue is left of red at the pivot; after four, back to the start", (g2.a == "R") and (g2.b == "B") and (rules@second_c(g2.c, g2.orientation) == 2) and (g2.r == 10) and (g2.c == 3) and (g4.orientation == 0) and (g4.r == 10) and (g4.c == 3))
}}''')

# 14. Bottom-anchored bug field (doc scenario 14): several seeds, every level, no starting four-run.
add('14 bottom-anchored bug field', f'''
fn t() -> boolean {{
    check("14 bug field: every bug is in the bottom rows, the count matches, and no run is pre-made, for five seeds", fields_ok(1, 1) and fields_ok(7, 1) and fields_ok(42, 1) and fields_ok(99, 1) and fields_ok(12345, 1))
}}''')

# 15. Level field growth (doc scenario 15): rows, density and bug counts never shrink; the cap holds at level 8.
add('15 level field growth', f'''
fn t() -> boolean {{
    check("15 growth: rows, density and bug counts rise by level up to their caps; level 8 is the cap", growth_ok(2) and (game_model@bug_count(8) == game_model@bug_count(9)) and (game_model@bug_density_percent(8) == 60) and (game_model@bug_rows(8) == 8))
}}''')

# Extra: the same seed gives the same starting round; a different seed gives a different one.
add('extra new round is seeded', f'''
fn t() -> boolean {{
    a: {G} <- rules@new_game(7);
    b: {G} <- rules@new_game(7);
    c: {G} <- rules@new_game(8);
    check("extra: same seed, same round; other seed, other round", (a.board == b.board) and (a.board != c.board))
}}''')

head = '''module main;

use grid;
use randomizer;
use rules;
use render;
use game_model;

// A check prints PASS or FAIL and gives the result back, so main can fail the run.
fn check(name: string, ok: boolean) -> boolean {
    sequence proc[device_io]
        _: atom <- println(concat(case ok of { true -> "PASS  "; false -> "FAIL  " }, name))
    produces
        pure ok
    end
}

'''
head = head + HELPERS + '\n'
out = []
for i, (title, code) in enumerate(tests):
    out.append(code.replace('fn t()', 'fn t%d()' % i, 1))
src = head + '\n'.join(out) + '\n'
rs = ['r%d' % i for i in range(len(tests))]
calls = ''.join('        %s: boolean <- t%d();\n' % (rs[i], i) for i in range(len(tests)))
src += '''
fn main() -> int64 {
    sequence
%s        status: int64 <- case %s of {
            true -> 0;
            false -> 1
        }
    produces
        pure status
    end
}
''' % (calls, ' and '.join(rs))
open('tests/logic_tests.silica_src', 'w').write(src)
print('tests:', len(tests))

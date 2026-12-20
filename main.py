# v2: Zero-stdlib-py-import packed-integer 36-bit bitboard Rush Hour solver.
import gc

gc.disable()
try:
    from posix import (
        environ as _env,
        listdir as _listdir,
        open as _open,
        read as _read,
        write as _write,
        close as _close,
        _exit,
        O_RDONLY as _ORD,
        O_WRONLY as _OWR,
        O_CREAT as _OCR,
        O_TRUNC as _OTR,
    )
    _OB = 0
except ImportError:
    from nt import (
        environ as _env,
        listdir as _listdir,
        open as _open,
        read as _read,
        write as _write,
        close as _close,
        _exit,
        O_RDONLY as _ORD,
        O_WRONLY as _OWR,
        O_CREAT as _OCR,
        O_TRUNC as _OTR,
        O_BINARY as _OB,
    )




def solve_one_board(rows, hold=None):
    a_col = -1
    other_veh = []
    row_horiz = [[] for _ in range(6)]
    col_verts = [[] for _ in range(6)]
    seen_mask = 0

    for r in range(6):
        row = rows[r]
        for c in range(6):
            ch = row[c]
            if ch != 46:
                bit = 1 << (ch - 65)
                if not (seen_mask & bit):
                    seen_mask |= bit
                    if ch == 65:
                        if c == 4:
                            return 0
                        a_col = c
                    elif c + 1 < 6 and row[c + 1] == ch:
                        ln = 3 if (c + 2 < 6 and row[c + 2] == ch) else 2
                        other_veh.append((True, r, ln, c))
                        row_horiz[r].append(ln)
                    else:
                        ln = 3 if (r + 2 < 6 and rows[r + 2][c] == ch) else 2
                        other_veh.append((False, c, ln, r))
                        col_verts[c].append(ln)

    vehicles = [(True, 2, 2, a_col)]
    for v in other_veh:
        if v[0] and v[1] == 2 and v[3] > a_col:
            return -1
        vehicles.append(v)

    # Permanent horizontal cell-jam bitmask per column (rows != 2)
    col_jam = [0] * 6
    for r in (0, 1, 3, 4, 5):
        rh = row_horiz[r]
        if rh:
            tot = sum(rh)
            r_bit = 1 << r
            for c in range(a_col + 2, 6):
                pref = 0
                can_open = tot <= 5 - c
                if not can_open:
                    for ln in rh:
                        pref += ln
                        if pref <= c and (tot - pref) <= 5 - c:
                            can_open = True
                            break
                if not can_open:
                    col_jam[c] |= r_bit

    # O(1) column-split + cross-axis horizontal-jam deadlock check for cols > a_col + 1
    for c in range(a_col + 2, 6):
        cv = col_verts[c]
        if cv:
            cj = col_jam[c]
            tot = sum(cv)
            pref = 0
            ok = False
            for k_idx in range(len(cv) + 1):
                rem = tot - pref
                if pref <= 2 and rem <= 3:
                    top_ok = (pref == 0) or not (cj & 3)
                    if top_ok:
                        if rem == 0:
                            ok = True
                            break
                        if rem == 3 and not (cj & 56):
                            ok = True
                            break
                        if rem == 2 and (not (cj & 24) or not (cj & 48)):
                            ok = True
                            break
                if k_idx < len(cv):
                    pref += cv[k_idx]
            if not ok:
                return -1

    # Exact wall-flush dead-vehicle elimination: any non-A vehicle flush against a wall whose occupied
    # cells S_0 miss row 2 and touch zero movable orthogonal lines can never yield room to any vehicle!
    active = [True] * len(vehicles)
    changed = True
    while changed:
        changed = False
        has_h = [False] * 6
        has_v = [False] * 6
        has_h[2] = True
        for i in range(1, len(vehicles)):
            if active[i]:
                if vehicles[i][0]:
                    has_h[vehicles[i][1]] = True
                else:
                    has_v[vehicles[i][1]] = True
        for i in range(1, len(vehicles)):
            if not active[i]:
                continue
            is_h, line_idx, ln, p0 = vehicles[i]
            if is_h:
                if line_idx != 2 and (p0 == 0 or p0 == 6 - ln):
                    if not any(has_v[c] for c in range(p0, p0 + ln)):
                        active[i] = False
                        changed = True
            else:
                if (p0 == 0 and ln == 2) or (p0 == 6 - ln and p0 >= 3):
                    if not any(has_h[r] for r in range(p0, p0 + ln)):
                        active[i] = False
                        changed = True

    init_occ = 0
    kept = [vehicles[0]]
    for i in range(1, len(vehicles)):
        is_h, line_idx, ln, p0 = vehicles[i]
        if active[i]:
            kept.append(vehicles[i])
        else:
            for k in range(ln):
                cell = (line_idx * 6 + p0 + k) if is_h else ((p0 + k) * 6 + line_idx)
                init_occ |= 1 << cell
    vehicles = kept

    n_veh = len(vehicles)
    b_bit = [0] * (n_veh << 3)
    b_xor = [0] * (n_veh << 3)
    f_bit = [0] * (n_veh << 3)
    f_xor = [0] * (n_veh << 3)
    b_df = [1] * (n_veh << 3)
    f_df = [1] * (n_veh << 3)
    horiz_meta = []
    vert_meta = []

    init_state = 0
    init_h = 4 - a_col

    for i, (is_h, line_idx, ln, p0) in enumerate(vehicles):
        init_state |= p0 << (3 * i)
        base8 = i << 3
        max_p = 6 - ln
        if i > 0:
            if is_h:
                horiz_meta.append((base8, 3 * i, 1 << (3 * i)))
            else:
                vert_meta.append((base8, 3 * i, 1 << (3 * i), line_idx))
                if line_idx > a_col + 1:
                    if ln == 3:
                        if p0 < 3:
                            init_h += 3 - p0
                    elif p0 == 1 or p0 == 2:
                        init_h += 1

        for p in range(max_p + 1):
            idx = base8 | p
            if is_h:
                base = line_idx * 6
                first_b = 1 << (base + p)
                last_b = 1 << (base + p + ln - 1)
                mask = first_b | last_b
                if ln == 3:
                    mask |= 1 << (base + p + 1)
                if p > 0:
                    bb = 1 << (base + p - 1)
                    b_bit[idx] = bb
                    b_xor[idx] = bb | last_b
                if p < max_p:
                    fb = 1 << (base + p + ln)
                    f_bit[idx] = fb
                    f_xor[idx] = fb | first_b
            else:
                first_b = 1 << (p * 6 + line_idx)
                last_b = 1 << ((p + ln - 1) * 6 + line_idx)
                mask = first_b | last_b
                if ln == 3:
                    mask |= 1 << ((p + 1) * 6 + line_idx)
                if p > 0:
                    bb = 1 << ((p - 1) * 6 + line_idx)
                    b_bit[idx] = bb
                    b_xor[idx] = bb | last_b
                    if ln == 3:
                        b_df[idx] = 2
                    elif p == 1:
                        b_df[idx] = 0
                    elif p == 3:
                        b_df[idx] = 2
                if p < max_p:
                    fb = 1 << ((p + ln) * 6 + line_idx)
                    f_bit[idx] = fb
                    f_xor[idx] = fb | first_b
                    if ln == 3:
                        f_df[idx] = 0
                    elif p == 0:
                        f_df[idx] = 2
                    elif p == 2:
                        f_df[idx] = 0
            if p == p0:
                init_occ |= mask

    # Fast 48-bit small-int state key 3-Bucket Ring Dial's A* (2-tuple, -1 expanded sentinel)
    b0 = [(init_state, init_occ)]
    b1 = []
    b2 = []
    b0_app = b0.append
    b1_app = b1.append
    b2_app = b2.append
    best_g = {init_state: 0}
    bg_get = best_g.get

    while True:
        while not b0:
            if not b1 and not b2:
                if hold is not None:
                    hold.append(best_g)
                return -1
            b0, b1, b2 = b1, b2, []
            b0_app = b0.append
            b1_app = b1.append
            b2_app = b2.append

        st, occ = b0.pop()
        g = best_g[st]
        if g < 0:
            continue
        best_g[st] = -1
        ng = g + 1
        p_a = st & 7

        fb_a = f_bit[p_a]
        if fb_a and not (occ & fb_a):
            if p_a == 3:
                return ng
            nst = st + 1
            old_g = bg_get(nst)
            if old_g is None or old_g > ng:
                best_g[nst] = ng
                b0_app((nst, occ ^ f_xor[p_a]))

        bb_a = b_bit[p_a]
        if bb_a and not (occ & bb_a):
            nst = st - 1
            old_g = bg_get(nst)
            if old_g is None or old_g > ng:
                best_g[nst] = ng
                b2_app((nst, occ ^ b_xor[p_a]))

        for base8, sh, step in horiz_meta:
            idx = base8 | ((st >> sh) & 7)
            fb = f_bit[idx]
            if fb and not (occ & fb):
                nst = st + step
                old_g = bg_get(nst)
                if old_g is None or old_g > ng:
                    best_g[nst] = ng
                    b1_app((nst, occ ^ f_xor[idx]))
            bb = b_bit[idx]
            if bb and not (occ & bb):
                nst = st - step
                old_g = bg_get(nst)
                if old_g is None or old_g > ng:
                    best_g[nst] = ng
                    b1_app((nst, occ ^ b_xor[idx]))

        a_right = p_a + 1
        for base8, sh, step, col_c in vert_meta:
            idx = base8 | ((st >> sh) & 7)
            fb = f_bit[idx]
            if fb and not (occ & fb):
                nst = st + step
                old_g = bg_get(nst)
                if old_g is None or old_g > ng:
                    best_g[nst] = ng
                    nocc = occ ^ f_xor[idx]
                    if col_c <= a_right:
                        b1_app((nst, nocc))
                    else:
                        df = f_df[idx]
                        if df == 1:
                            b1_app((nst, nocc))
                        elif df == 0:
                            b0_app((nst, nocc))
                        else:
                            b2_app((nst, nocc))
            bb = b_bit[idx]
            if bb and not (occ & bb):
                nst = st - step
                old_g = bg_get(nst)
                if old_g is None or old_g > ng:
                    best_g[nst] = ng
                    nocc = occ ^ b_xor[idx]
                    if col_c <= a_right:
                        b1_app((nst, nocc))
                    else:
                        df = b_df[idx]
                        if df == 1:
                            b1_app((nst, nocc))
                        elif df == 0:
                            b0_app((nst, nocc))
                        else:
                            b2_app((nst, nocc))


def solve_rush_hour(raw, hold=None):
    lines = raw.splitlines()
    t_cnt = int(lines[0])
    out = []
    idx = 1
    for _ in range(t_cnt):
        ans = solve_one_board(lines[idx : idx + 6], hold)
        out.append(str(ans))
        idx += 6
    return ("\n".join(out) + "\n").encode("ascii")


def main():
    eg = _env.get
    in_dir = eg("MAKEFUN_INPUT_DIR") or eg(b"MAKEFUN_INPUT_DIR") or "/input"
    out_dir = eg("MAKEFUN_OUTPUT_DIR") or eg(b"MAKEFUN_OUTPUT_DIR") or "/output"
    if isinstance(in_dir, bytes):
        in_dir = in_dir.decode()
    if isinstance(out_dir, bytes):
        out_dir = out_dir.decode()

    fname = _listdir(in_dir)[0]
    fd = _open(in_dir + "/" + fname, _ORD | _OB)
    raw = _read(fd, 4096)
    _close(fd)

    out_bytes = solve_rush_hour(raw)
    stem = fname[:-3] if fname.endswith(".in") else fname
    ofd = _open(
        out_dir + "/" + stem + ".out",
        _OWR | _OCR | _OTR | _OB,
        0o644,
    )
    _write(ofd, out_bytes)
    _close(ofd)
    _exit(0)


if __name__ == "__main__":
    main()

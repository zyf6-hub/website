"""极简二维码生成器（纯标准库，零依赖）。

字节模式、纠错级别 M、版本 1–10、自动选最优掩码，输出 SVG。
用于「手机扫码访问」的局域网地址展示。参考 ISO/IEC 18004 规范实现。
"""

_EC_M = {
    1: (10, [16]),
    2: (16, [28]),
    3: (26, [44]),
    4: (18, [32, 32]),
    5: (24, [43, 43]),
    6: (16, [27, 27, 27, 27]),
    7: (18, [31, 31, 31, 31]),
    8: (22, [38, 38, 39, 39]),
    9: (22, [36, 36, 36, 37, 37]),
    10: (26, [43, 43, 43, 43, 44]),
}
_ALIGN = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
    7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50],
}

# GF(256) 指数 / 对数表，本原多项式 0x11D
_EXP = [0] * 512
_LOG = [0] * 256


def _init_tables():
    x = 1
    for i in range(255):
        _EXP[i] = x
        _LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        _EXP[i] = _EXP[i - 255]


_init_tables()


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_generator(n):
    poly = [1]
    for i in range(n):
        nxt = [0] * (len(poly) + 1)
        for j, c in enumerate(poly):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, _EXP[i])
        poly = nxt
    return poly


def _rs_encode(msg, nsym):
    gen = _rs_generator(nsym)
    out = list(msg) + [0] * nsym
    for i in range(len(msg)):
        coef = out[i]
        if coef:
            for j in range(1, len(gen)):
                out[i + j] ^= _gf_mul(gen[j], coef)
    return out[len(msg):]


def _pick_version(nbytes):
    for v in range(1, 11):
        total_data = sum(_EC_M[v][1])
        count_bits = 8 if v <= 9 else 16
        if 4 + count_bits + nbytes * 8 <= total_data * 8:
            return v
    raise ValueError("内容过长，无法生成二维码")


def _encode_codewords(data, version):
    ec, block_sizes = _EC_M[version]
    total_data = sum(block_sizes)
    count_bits = 8 if version <= 9 else 16
    bits = []

    def add(val, n):
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)

    add(0b0100, 4)  # 字节模式
    add(len(data), count_bits)
    for b in data:
        add(b, 8)
    cap = total_data * 8
    for _ in range(min(4, cap - len(bits))):
        bits.append(0)
    while len(bits) % 8:
        bits.append(0)
    codewords = []
    for i in range(0, len(bits), 8):
        v = 0
        for j in range(8):
            v = (v << 1) | bits[i + j]
        codewords.append(v)
    pad = (0xEC, 0x11)
    pi = 0
    while len(codewords) < total_data:
        codewords.append(pad[pi % 2])
        pi += 1

    blocks_data, blocks_ec = [], []
    pos = 0
    for size in block_sizes:
        d = codewords[pos:pos + size]
        pos += size
        blocks_data.append(d)
        blocks_ec.append(_rs_encode(d, ec))

    result = []
    for i in range(max(block_sizes)):
        for d in blocks_data:
            if i < len(d):
                result.append(d[i])
    for i in range(ec):
        for e in blocks_ec:
            if i < len(e):
                result.append(e[i])
    return result


def _base_matrix(version):
    size = 17 + 4 * version
    m = [[None] * size for _ in range(size)]

    def finder(top, left):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if 0 <= r < size and 0 <= c < size:
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        dark = dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                        m[r][c] = 1 if dark else 0
                    else:
                        m[r][c] = 0

    finder(0, 0)
    finder(0, size - 7)
    finder(size - 7, 0)

    # 定位（timing）图案
    for i in range(size):
        v = 1 if i % 2 == 0 else 0
        if m[6][i] is None:
            m[6][i] = v
        if m[i][6] is None:
            m[i][6] = v

    # 校正（alignment）图案
    centers = _ALIGN[version]
    for r in centers:
        for c in centers:
            if (r <= 8 and c <= 8) or (r <= 8 and c >= size - 9) or (r >= size - 9 and c <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    m[r + dr][c + dc] = 1 if max(abs(dr), abs(dc)) != 1 else 0

    # 预留格式信息区域（后续写入真实比特）
    for i in range(9):
        if m[8][i] is None:
            m[8][i] = 0
        if m[i][8] is None:
            m[i][8] = 0
    for i in range(8):
        if m[8][size - 1 - i] is None:
            m[8][size - 1 - i] = 0
        if m[size - 1 - i][8] is None:
            m[size - 1 - i][8] = 0
    # 固定暗模块
    m[size - 8][8] = 1

    # 版本信息区域（版本 ≥ 7）
    if version >= 7:
        for i in range(18):
            r = i // 3
            c = size - 11 + i % 3
            m[r][c] = 0
            m[c][r] = 0
    return m


def _place_data(m, codewords):
    size = len(m)
    bits = []
    for cw in codewords:
        for i in range(7, -1, -1):
            bits.append((cw >> i) & 1)
    bi = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                cc = col + dc
                if 0 <= cc < size and m[row][cc] is None:
                    m[row][cc] = bits[bi] if bi < len(bits) else 0
                    bi += 1
        col -= 2
        upward = not upward


def _mask_bit(mask, r, c):
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return (r // 2 + c // 3) % 2 == 0
    if mask == 5:
        return (r * c) % 2 + (r * c) % 3 == 0
    if mask == 6:
        return ((r * c) % 2 + (r * c) % 3) % 2 == 0
    return ((r + c) % 2 + (r * c) % 3) % 2 == 0


def _format_bits(ec_bits, mask):
    data = (ec_bits << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def _write_format(m, ec_bits, mask):
    size = len(m)
    bits = _format_bits(ec_bits, mask)
    for i in range(15):
        bit = (bits >> i) & 1
        if i < 6:
            m[i][8] = bit
        elif i < 8:
            m[i + 1][8] = bit
        else:
            m[size - 15 + i][8] = bit
        if i < 8:
            m[8][size - i - 1] = bit
        elif i < 9:
            m[8][15 - i - 1 + 1] = bit
        else:
            m[8][15 - i - 1] = bit
    m[size - 8][8] = 1


def _version_bits(version):
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return (version << 12) | rem


def _write_version(m, version):
    size = len(m)
    bits = _version_bits(version)
    for i in range(18):
        bit = (bits >> i) & 1
        a = size - 11 + i % 3
        b = i // 3
        m[b][a] = bit
        m[a][b] = bit


def _penalty(m):
    n = len(m)
    score = 0
    lines = list(m) + [list(col) for col in zip(*m)]
    for line in lines:
        run = 1
        for i in range(1, n):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for r in range(n - 1):
        for c in range(n - 1):
            v = m[r][c]
            if v == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    pat = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]
    pat_rev = pat[::-1]
    for line in lines:
        for i in range(n - 10):
            seg = line[i:i + 11]
            if seg == pat or seg == pat_rev:
                score += 40
    dark = sum(sum(row) for row in m)
    pct = dark * 100.0 / (n * n)
    score += int(abs(pct - 50) // 5) * 10
    return score


def make_matrix(text, force_mask=None):
    """返回 (size, matrix, mask, version)。matrix 取值 1（深）/0（浅）。"""
    data = text.encode("utf-8")
    version = _pick_version(len(data))
    size = 17 + 4 * version
    codewords = _encode_codewords(data, version)
    base = _base_matrix(version)
    masks = range(8) if force_mask is None else [force_mask]
    best = None
    for mask in masks:
        m = [row[:] for row in base]
        _place_data(m, codewords)
        for r in range(size):
            for c in range(size):
                if base[r][c] is None and _mask_bit(mask, r, c):
                    m[r][c] ^= 1
        _write_format(m, 0b00, mask)  # 纠错级别 M：格式位 00
        if version >= 7:
            _write_version(m, version)
        p = _penalty(m)
        if best is None or p < best[0]:
            best = (p, m, mask)
    return size, best[1], best[2], version


def to_svg(matrix, border=4, dark="#0b1729", light="#ffffff"):
    n = len(matrix)
    dim = n + border * 2
    parts = []
    for r in range(n):
        c = 0
        while c < n:
            if matrix[r][c]:
                start = c
                while c < n and matrix[r][c]:
                    c += 1
                parts.append("M%d %dh%dv1h-%dz" % (start + border, r + border, c - start, c - start))
            else:
                c += 1
    path = "".join(parts)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" shape-rendering="crispEdges" role="img" aria-label="二维码">'
            '<rect width="%d" height="%d" fill="%s"/><path d="%s" fill="%s"/></svg>') % (dim, dim, dim, dim, light, path, dark)


def svg(text, border=4, dark="#0b1729", light="#ffffff"):
    _, matrix, _, _ = make_matrix(text)
    return to_svg(matrix, border=border, dark=dark, light=light)

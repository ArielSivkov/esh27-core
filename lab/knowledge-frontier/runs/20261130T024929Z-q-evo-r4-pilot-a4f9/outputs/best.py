def construct(n):
    # greedy: add x if it closes no 4-term AP with three chosen elements
    s, chosen = [], set()
    for x in range(1, n + 1):
        ok = True
        for d in range(1, (x - 1) // 3 + 1):
            if x - d in chosen and x - 2 * d in chosen and x - 3 * d in chosen:
                ok = False
                break
        if ok:
            s.append(x); chosen.add(x)
    return s

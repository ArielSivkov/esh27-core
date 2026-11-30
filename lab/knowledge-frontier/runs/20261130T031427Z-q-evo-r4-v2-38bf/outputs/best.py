def construct(n):
    if n <= 3:
        return list(range(1, n + 1))

    import random

    best_set = set()
    best_size = -1

    seeds = []
    
    # 1. Base-k digit restriction seeds (Salem-Spencer / Behrend style)
    for base in [3, 4, 5, 6, 7, 8, 9]:
        for limit in [1, 2]:
            b_set = []
            for x in range(1, n + 1):
                temp, count = x, 0
                while temp > 0:
                    if temp % base >= base - 2:
                        count += 1
                    temp //= base
                if count <= limit:
                    b_set.append(x)
            seeds.append(b_set)

    # 2. Modular residue and affine seeds
    for m in [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]:
        for r in range(m):
            seeds.append([x for x in range(1, n + 1) if x % m != r])

    # 3. Arithmetic interval / block spacing seeds
    for step in [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15]:
        seeds.append([x for x in range(1, n + 1) if (x // step) % 2 == 0])
        seeds.append([x for x in range(1, n + 1) if (x // step) % 2 == 1])

    # 4. Quadratic and polynomial growth seeds
    seeds.append([x for x in range(1, n + 1) if int(x**0.5) % 2 == 0])
    seeds.append([x for x in range(1, n + 1) if int(x**0.5) % 2 == 1])
    seeds.append([x for x in range(1, n + 1) if int(x**(1/3)) % 2 == 0])

    # 5. Standard, reverse, and structured parity seeds
    seeds.append(list(range(1, n + 1)))
    seeds.append(list(range(n, 0, -1)))
    seeds.append([x for x in range(1, n + 1) if x % 2 == 1] + [x for x in range(1, n + 1) if x % 2 == 0])

    rng = random.Random(42)
    for _ in range(40):
        shuffled = list(range(1, n + 1))
        rng.shuffle(shuffled)
        seeds.append(shuffled)

    max_d = (n - 1) // 3

    for seed in seeds:
        chosen = set()
        for x in seed:
            if x in chosen:
                continue
            ok = True
            for d in range(1, max_d + 1):
                if (
                    (x - 3*d >= 1 and (x - d) in chosen and (x - 2*d) in chosen and (x - 3*d) in chosen) or
                    (x - 2*d >= 1 and x + d <= n and (x - d) in chosen and (x - 2*d) in chosen and (x + d) in chosen) or
                    (x - d >= 1 and x + 2*d <= n and (x - d) in chosen and (x + d) in chosen and (x + 2*d) in chosen) or
                    (x + 3*d <= n and (x + d) in chosen and (x + 2*d) in chosen and (x + 3*d) in chosen)
                ):
                    ok = False
                    break
            if ok:
                chosen.add(x)

        # Multi-pass local completion/swap
        for _ in range(5):
            missing = [x for x in range(1, n + 1) if x not in chosen]
            rng.shuffle(missing)
            added_any = False
            for x in missing:
                ok = True
                for d in range(1, max_d + 1):
                    if (
                        (x - 3*d >= 1 and (x - d) in chosen and (x - 2*d) in chosen and (x - 3*d) in chosen) or
                        (x - 2*d >= 1 and x + d <= n and (x - d) in chosen and (x - 2*d) in chosen and (x + d) in chosen) or
                        (x - d >= 1 and x + 2*d <= n and (x - d) in chosen and (x + d) in chosen and (x + 2*d) in chosen) or
                        (x + 3*d <= n and (x + d) in chosen and (x + 2*d) in chosen and (x + 3*d) in chosen)
                    ):
                        ok = False
                        break
                if ok:
                    chosen.add(x)
                    added_any = True
            if not added_any:
                break

        if len(chosen) > best_size:
            best_size = len(chosen)
            best_set = chosen

    return sorted(list(best_set))
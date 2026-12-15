# Computes sigma(n), the sum of divisors, for 64-bit integers.
# Primality uses deterministic Miller-Rabin with bases valid for n < 2^64.
# Composite factors are split with Brent's variant of Pollard's rho, then
# collected into prime factor counts. The answer is the product over each
# prime power of (p^(e+1) - 1) / (p - 1). Repeated numbers in a batch are
# computed once and reused from a cache.
import os
from math import gcd
from random import Random

# Deterministic Miller-Rabin for 64-bit integers.
def is_probable_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

_rng = Random(987654321)

def pollard(n):
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    while True:
        y = _rng.randrange(0, n)
        c = _rng.randrange(1, n)
        m = 128
        g = 1
        r = 1
        x = y
        ys = y
        while g == 1:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            q = 1
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)):
                    y = (y * y + c) % n
                    q = q * abs(x - y) % n
                g = gcd(q, n)
                k += m
            r *= 2
        if g == n:
            g = 1
            while g == 1:
                ys = (ys * ys + c) % n
                g = gcd(abs(x - ys), n)
            if g == n:
                continue
        return g

def factor_counts(n, counts):
    if n == 1:
        return
    if is_probable_prime(n):
        counts[n] = counts.get(n, 0) + 1
        return
    d = pollard(n)
    factor_counts(d, counts)
    factor_counts(n // d, counts)

def sigma(x):
    if x == 1:
        return 1
    counts = {}
    factor_counts(x, counts)
    total = 1
    for p, e in counts.items():
        total *= (p ** (e + 1) - 1) // (p - 1)
    return total

def solve_text(text):
    nums = [int(t) for t in text.split()]
    if not nums:
        return ""
    n = nums[0]
    xs = nums[1:1 + n]
    cache = {}
    out = []
    for x in xs:
        if x not in cache:
            cache[x] = str(sigma(x))
        out.append(cache[x])
    return "\n".join(out) + "\n"

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name)) as f:
            text = f.read()
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
            f.write(solve_text(text))

if __name__ == "__main__":
    main()

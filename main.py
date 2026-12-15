"""Sum-of-divisors solver for batches of large integers.

For every ``*.in`` file found in the input directory, the first token is a
count and the next tokens are the integers to process (up to 128 values,
each below 2^62).  Each number is split into its prime factorisation via
deterministic Miller-Rabin primality testing and Brent's variant of
Pollard's rho; sigma(n) is then the product, over each prime power p^e,
of the geometric sum (p**(e+1) - 1) // (p - 1).  Results are written one
per line to a same-named ``*.out`` file in the output directory.
"""

import os
from math import gcd
from random import Random

# Witnesses that make Miller-Rabin deterministic for every n < 2^64.
_MR_WITNESSES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)

# Trial-division prefix: cheap to check and short-circuits most inputs.
_TRIAL_PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)


def is_prime(n):
    """Deterministic primality test valid for all n < 2^64."""
    if n < 2:
        return False
    for p in _TRIAL_PRIMES:
        if n % p == 0:
            return n == p
    odd_part = n - 1
    twos = 0
    while odd_part % 2 == 0:
        odd_part //= 2
        twos += 1
    for a in _MR_WITNESSES:
        if a % n == 0:
            continue
        x = pow(a, odd_part, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(twos - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


_rng = Random(123456789)


def find_factor(n):
    """Return a non-trivial factor of composite n using Brent's rho."""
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


def collect_factors(n, bag):
    """Split n into primes, accumulating counts in ``bag``."""
    if n == 1:
        return
    if is_prime(n):
        bag[n] = bag.get(n, 0) + 1
        return
    d = find_factor(n)
    collect_factors(d, bag)
    collect_factors(n // d, bag)


def sigma(n):
    """Sum of all positive divisors of n."""
    if n == 1:
        return 1
    bag = {}
    collect_factors(n, bag)
    answer = 1
    for p, e in bag.items():
        answer *= (p ** (e + 1) - 1) // (p - 1)
    return answer


def solve_text(text):
    nums = [int(t) for t in text.split()]
    if not nums:
        return ""
    values = nums[1:1 + nums[0]]
    memo = {}
    lines = []
    for v in values:
        if v not in memo:
            memo[v] = str(sigma(v))
        lines.append(memo[v])
    return "\n".join(lines) + "\n"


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

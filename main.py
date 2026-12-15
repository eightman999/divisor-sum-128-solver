"""Batch solver for the sum-of-divisors function on large inputs.

Every ``*.in`` file in the input directory holds one job: a count ``k``
followed by ``k`` whitespace-separated integers (at most 128, each below
``2**62``).  For each integer ``n`` we emit ``sigma(n)`` -- the sum of
all positive divisors of ``n`` -- one result per line in a same-named
``*.out`` file under the output directory.

The pipeline is: strip small primes by trial division, prove primality
with the seven-base deterministic Miller-Rabin test (exact below
``2**64``), split composites with Brent's variant of Pollard's rho, and
fold the factorisation ``n = prod p**e`` into
``sigma(n) = prod (p**(e+1) - 1) // (p - 1)``.
Repeated numbers within a batch are computed once and reused from a
cache.
"""

import os
from math import gcd
from random import Random

# Miller-Rabin bases that together decide primality for all n < 2**64.
_BASES = (2, 325, 9375, 28178, 450775, 9780504, 1795265022)

# Trial-division front line; also skips most even/small inputs early.
_SIEVE = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)

# Batch width for Brent's gcd accumulation inside the rho loop.
_CHUNK = 128

_seeded = Random(2718281828)


def _prime(n):
    """Exact primality test for 0 <= n < 2**64."""
    if n < 2:
        return False
    for p in _SIEVE:
        if n % p == 0:
            return n == p
    # Decompose n - 1 as odd * 2**shift.
    odd = n - 1
    shift = (odd & -odd).bit_length() - 1
    odd >>= shift
    for base in _BASES:
        if base % n == 0:
            continue
        cur = pow(base, odd, n)
        if cur in (1, n - 1):
            continue
        for _ in range(shift - 1):
            cur = cur * cur % n
            if cur == n - 1:
                break
        else:
            return False
    return True


def _split(n):
    """Return a proper divisor of odd composite ``n`` via Brent's rho."""
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    while True:
        y = _seeded.randrange(n)
        c = _seeded.randrange(1, n)
        reach = 1
        divisor = 1
        while divisor == 1:
            anchor = y
            for _ in range(reach):
                y = (y * y + c) % n
            done = 0
            prod = 1
            while done < reach and divisor == 1:
                saved = y
                for _ in range(min(_CHUNK, reach - done)):
                    y = (y * y + c) % n
                    prod = prod * abs(anchor - y) % n
                divisor = gcd(prod, n)
                done += _CHUNK
            reach <<= 1
        if divisor == n:
            # The batch hid the hit; replay individual steps to expose it.
            divisor = 1
            while divisor == 1:
                saved = (saved * saved + c) % n
                divisor = gcd(abs(anchor - saved), n)
            if divisor == n:
                continue
        return divisor


def _factorise(n, tally):
    """Decompose ``n`` into prime factors, counting each in ``tally``."""
    if n == 1:
        return
    if _prime(n):
        tally[n] = tally.get(n, 0) + 1
        return
    piece = _split(n)
    _factorise(piece, tally)
    _factorise(n // piece, tally)


def divisor_sum(n):
    """Sum of all positive divisors of ``n``."""
    if n == 1:
        return 1
    tally = {}
    _factorise(n, tally)
    total = 1
    for p, exp in tally.items():
        total *= (p ** (exp + 1) - 1) // (p - 1)
    return total


def render(text):
    """Translate an ``*.in`` payload into its ``*.out`` payload."""
    nums = [int(tok) for tok in text.split()]
    if not nums:
        return ""
    targets = nums[1:1 + nums[0]]
    cache = {}
    rows = []
    for value in targets:
        if value not in cache:
            cache[value] = str(divisor_sum(value))
        rows.append(cache[value])
    return "\n".join(rows) + "\n"


def main():
    source = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    sink = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(sink, exist_ok=True)
    for entry in sorted(os.listdir(source)):
        if not entry.endswith(".in"):
            continue
        with open(os.path.join(source, entry)) as handle:
            payload = handle.read()
        with open(os.path.join(sink, entry[:-3] + ".out"), "w") as handle:
            handle.write(render(payload))


if __name__ == "__main__":
    main()

# Fixed-width modular inverse

Big-endian modular inverse for 24, 32, and 40 byte integers (Uint192, Uint256, Uint320).

`mod_inverse_be` follows the pinned Rusty Kaspa v2.3.0 `math::uint` wrapper around malachite-nz 0.9.2 `Natural::mod_inverse`. The value and the modulus are the same width. A result `y` satisfies `0 < y < modulus` and `value * y ≡ 1 (mod modulus)`. The modulus may be composite.

The call returns `None` when the width is not 24, 32, or 40, the widths differ, the modulus is zero, the value is zero, the value is greater than or equal to the modulus, or `gcd(value, modulus)` is not 1. The comparison uses the full-width integer, so a larger encoding of the same residue is a different input and is refused. The subtraction loop also returns `None` after 2048 steps. Inputs that fit in these widths finish earlier.

`current_adoption_allowed` and `live_sync_enabled` stay false. This package does not multiply, divide, or shift fixed-width words, does not convert them with `as_f64`, and does not touch peer, mempool, UTXO, SMT, or pruning state.

The independent check is Python `math.gcd` and `pow(value, -1, modulus)` on the same refusal rules, plus the Blood VM and native release tests.

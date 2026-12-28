# Fixed-width as_f64

Big-endian `as_f64` for 24-byte and 40-byte integers (Uint192 and Uint320).

The conversion follows the pinned Rusty Kaspa v2.3.0 `math::uint` `as_f64`: leading zeros, a wrapping left shift that places the top bit at the high end, the top 53 bits as the mantissa, and IEEE round-ties-to-even on the dropped bits. Zero is `+0.0`. Every value in these widths is finite.

A 32-byte input returns `None`. Uint256 `as_f64` remains in the archival difficulty-ratio package. Other widths return `None` as well.

`current_adoption_allowed` and `live_sync_enabled` stay false. This package does not add, subtract, multiply, divide, shift as a public operator, invert, or convert compact difficulty targets. It does not touch peer, mempool, UTXO, SMT, or pruning state.

The independent check is Python `float` on the same integers, plus the Blood VM and native release tests. The bit pattern of each fixed vector is the IEEE-754 encoding of that float.

# Fixed-width variable big-endian bytes

`to_be_bytes_var` and `from_be_bytes_var` for the pinned Rusty Kaspa v2.3.0 `math::uint` macro, for Uint192, Uint256, and Uint320. The fixed widths are 24, 32, and 40 bytes.

`to_be_bytes_var` keeps the fixed big-endian byte string and drops leading zero bytes. Zero becomes an empty slice, not a single `0x00`. A top byte of `0x80` is kept, so the high bit does not count as a leading zero.

`from_be_bytes_var` checks the slice length before any zero stripping. A slice longer than the width is rejected even when the integer would fit. A slice that fits is left-padded with zeros to the fixed width. Leading zeros inside that length do not change the integer.

The vectors are Python integers. They are not current blue work, not chain state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.

# Offline verification receipt

Kaspa v2.3.0 upstream 2607c4629fe3eddad4e957247c6955358fc96e04; BLOOD-KASPA dd615a2ad02a18df5f1171c8efcde23c9b98b7b1.
Blood 0.0.22 22a8a91f, libprotoc 3.13.0, x86_64 Linux, staged Clang 19.

Standalone (VM then native):
~~~
protoc oracle: 40 generated tests
ok: check
ok: 0 lint findings
ok listed=0 picked=43 executed=43 passed=43 failed=0 skipped=0 refused=0
ok listed=0 picked=43 executed=43 passed=43 failed=0 skipped=0 refused=0
~~~

Existing peer-message-stream composition (VM then native):
~~~
ok: check
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
~~~

Total 44/44 VM and 44/44 native, not 88 independent cases. No live transport, sockets, keys, wallet actions or submissions.

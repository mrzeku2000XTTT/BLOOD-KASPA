# Exact official Blood gRPC dependency offline probe

Compiler pinned/verified release Blood 0.0.22. An isolated disposable package with:
```blood
Package {
 name: "kaspa_loopback_grpc_probe"
 src: "."
 caps: []
 deps: [Dep { name: "grpc", source: .Blood }]
}
```
Test expression `test "pinned grpc library availability" { assert grpc.Status.ok().code == .Ok }`.

With BLOOD_OFFLINE=1 and `blood pkg lock --offline`, result:
```text
pkg: Git mirror unavailable offline for https://github.com/anomalyco/blood.git
```
Then isolated `blood check .`:
```text
error: package.lock: external dependency needs blood pkg lock
```
The release's packaged skill signature index includes grpc APIs, but source packages/lock are not locally present. That probe was never executed or fetched. The complete raw-TCP loopback diagnostic is intentionally separate.

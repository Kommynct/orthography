# 0004: Local-first environment and private evidence operations

Historical decision record. Superseded where execution routing or owner setup differs from current `docs/COMPUTE.md` and `AGENTS.md`. No owner billing setup or dedicated worker is required; temporary ChatGPT compute is the preferred fallback, with explicit hosted dispatch only.

Status: implementation committed; Nix evaluation, new runtime contract tests and wheel hash-lock generation remain outstanding.

Use the same immutable Nixpkgs tarball hash through shell.nix and a thin flake with no external flake inputs. No dependency version change. Optional NixOS worker module disabled by default; dedicated account and checkout required. Keep local direct Git as the quota-independent primary fallback. Existing apt packages are checked before refreshing package indexes. Record exact observed hosted wheel names; lock generator retrieves official metadata only, no downloads. Hosted installation uses hash enforcement when the reviewed lock exists, explicitly warns when absent. Do not claim full hash lock until generated and reviewed.

Install optional local pre-push hooks for fast-forward main and create-only evidence refs; these are not server protections. Restrict task environment, isolate HOME, preserve no secret values in scanner output. Dedicated host remains necessary; environment filtering is not OS-level network/filesystem sandboxing.

Encrypted full-ref Git bundle backup requires an owner-held age recipient and independent storage; no credentials or key generation in repo. Derived worst-pair SVGs use authoritative stored cubic contours, equal cell dimensions and separately listed diagnostics. They do not modify candidate geometry or constitute reading evidence.

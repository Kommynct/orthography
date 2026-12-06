# 0002: Zero paid GitHub usage and bootstrap evidence recovery

Historical decision record. Superseded where execution routing or owner setup differs from current `docs/COMPUTE.md` and `AGENTS.md`. No owner billing setup or dedicated worker is required; temporary ChatGPT compute is the preferred fallback, with explicit hosted dispatch only.

Status: policy and transport fix committed; new test execution outstanding.

Owner constraint: no GitHub spending, ever. Do not rely on paid plans or account overage. Default local; hosted requires both explicit backend selection and free-only confirmation. PR hosted validation separately opt-in. Preserve direct Git as primary evidence transport when Actions quota is exhausted. The repo stays private.

Observed bootstrap 47673828530: all four core tasks passed (3.722, 2.269, 0.032, 0.415 seconds). Single-artifact download flattened the core folder; publisher marked missing and created failed result 394b724cd5835bc19e998b50aa856a4ec569a1d9. Original artifact 15998530302 digest 50a7b21ce80896c814e1ac264321154eda19b180c5cd61d1f618f894e4199482 matched downloaded ZIP. Five payload hashes and manifest identity verified. Exact ZIP preserved on recoveries/47673828530-1 at c1bbc239d7d50e7865e31d709d022e24a110d4b7; original failed ref unchanged. No rerun. New transport handles flat and multi layouts; test includes tampering and duplicate shard collision.

Hosted dependency versions and Python match reference; two of three reference font hashes differ. Do not call it exact replay. No change to scientific acceptance or Phase 109 corpus.

Owner-only actions: confirm zero overage enforcement; optionally enable free hosted usage while allowance lasts; optionally configure dedicated local/self-hosted machine. Private rulesets unavailable on current account (403); use local policy and independent backups.

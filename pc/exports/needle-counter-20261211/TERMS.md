# NEEDLE: may Gemini (Neon, in Antigravity) judge our model? Terms read 11 Dec 2026

This is the plan's TERMS note (Fri 11 Dec, "beside LOCAL-MIND 3.3"). Two readers read Google's public pages separately, and a third opened every cited page to check them. Nothing was signed in to or sent. This is a reading of the terms, not legal advice.

An earlier, shorter note (`C:/Users/hendr/hegel-eval/needle/TERMS-20261210.md`, 10 Dec 23:15) read three of these pages. It judged our `agentapi` use to be the official runtime used headless. This reading adds four things: the ToS ML-development clause, the open-ended list in section 6, the forum replies, and the documented sidecar route.

**Verdict: allowed, with caveats. Neon can stay the judge as a pure pass/fail gate.**

**Which terms apply.** Antigravity on a personal Google account falls under the Google Terms of Service (effective 30 Jul 2026) plus the Antigravity Additional Terms (https://antigravity.google/terms, undated). The Gemini API terms do not govern this route.

**The one clause that could reach us.** The Google ToS bans using AI-generated content from Google's services to develop machine-learning models (https://policies.google.com/terms; in force since 22 May 2024). Google does not define "develop".
- No Google page restricts judging, evaluating or benchmarking.
- The narrow reading targets training on outputs (distillation).
- A literal reading could also cover a gate whose "fail" sends the adapter back to training. That risk is low but not zero.
- A breach of the ToS can reach the whole Google account, not only Antigravity.

**Rules to keep (recommended):**
1. Neon's verdicts and reasons never enter training data, data selection, rewards, briefs, or any choice of checkpoint or settings. Neon never drafts, edits, picks or ranks anything that becomes a training row. The plan already says "its ballots are never labels". Keep that strict.
2. Never train on any Gemini-written text.
3. If 6b's drafts (from another model) come back, Neon must not choose them, and that model's own terms need checking.

**The automation route is a gray area, and it is Welt's call.**
- Our reads drive Antigravity's `agentapi` from outside, with the CSRF token read from the daemon file.
- Antigravity's terms ban using its credentials outside the official runtime and using the harness as a raw model proxy for an outside loop. That list is open-ended ("includes, but is not limited to").
- Two non-staff forum replies (Sep and Oct 2026) said a bridge like ours is not permitted.
- The documented routes are:
  - headless `agy -p --output-format json` (https://antigravity.google/docs/cli/headless), which also ends the wait for the output file to stop growing;
  - an enabled sidecar, where Antigravity supplies `agentapi` itself (https://antigravity.google/docs/sidecars).
- The worst case on this point is suspension of Antigravity access, with an appeal.
- Moving Neon's driver to `agy -p` before the next read would put us on a documented path.

**Data.** Google may keep and review what Antigravity sees (terms section 5), so send nothing confidential. The essays come from public-domain material.

Sources (all opened 11 Dec 2026):
- policies.google.com/terms (effective 30 Jul 2026) and its 22 May 2024 archive
- antigravity.google/terms
- antigravity.google/docs/{plans,faq,cli/headless,sidecars}
- aistudio.google.com/docs/terms (effective 23 Mar 2026)
- policies.google.com/terms/generative-ai/use-policy
- one.google.com/terms-of-service
- discuss.ai.google.dev threads of 24 Sep and 12 Oct 2026 (not authoritative)

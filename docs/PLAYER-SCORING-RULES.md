# Player scoring and session rules

Static findings on how the original VCE Player scores an exam and starts a
session. Target: the demo `player.exe`
(SHA-256 `1e39a3e8a90242ee978c0e2779ac7ff0aa70c3399fbbc70e595de6a147826f6a`, the
same binary as `HANDOVER.md`). Recovered with Craft Anything 0.3.0 (built-in
disassembler and Ghidra 12.1.4 pseudo-C). Nothing was executed and the binary
was not modified. Evidence records are local-only (under the gitignored
`temp/player/investigation.cany/evidence/`), cited here by ID. The four core
scoring functions (`0xa652c4`, `0xa654ec`, `0x9945fc`, `0x40705c`) were
re-read from their disassembly when this was written up.

## Established rules

| Rule | Value | Location | Evidence |
|---|---|---|---|
| Score scale | out of 1000, rendered `%d/1000` | format string `0x99b874`, used by `0x99b4f4` | — |
| Score formula | `Round(Σ earned ÷ Σ points × 1000.0)`; `0` when Σ points is 0 | `0xa652c4`; constant 1000.0 at `0xa65330` | `ev_462cb336…` |
| Item fields | `+0x1c` = item points, `+0x20` = earned points, `+0x18` = section; points always sum, earned is skipped when the byte flag `+0x28` is set | `0xa652c4`, `0x994544` | `ev_462cb336…` |
| Rounding | x87 `fistp` with the default control word → round half to even (62.5 → 62, 187.5 → 188) | `0x40705c` | `ev_ae087d9b…` |
| Item counts as correct | `earned == points` | `0x9945fc` (`cmp [eax+0x20],[eax+0x1c]; sete`) | `ev_b16187ed…` |
| Section percent | `Round(Σ earned ÷ Σ points × 100.0)` over the section's items; `-1` (row not shown) when the section has no points | `0xa654ec`; constant 100.0 at `0xa65568` | `ev_e05c7872…` |
| Grade | Fail when score < required score, else Pass; result stores `passed = (required ≤ score)` | `0x99b4f4` (form fields `+0x314` vs `+0x310`), `0xa656c8` (result `+0x58`) | `ev_b114abc8…` |
| Required score source | copied from the exam file header (exam `+0x2c → +0x14`) into the result; the Player has no default of its own | `0xa656c8` | `ev_b114abc8…` |
| Randomize questions | when option `+0x1d` is set, the item order is shuffled once at start by repeatedly drawing `Random(remaining)` from a copy — a uniform permutation | `0x9944b0` → `0x8bc95c` | `ev_54dd3ac9…`, `ev_d6f69fbc…` |
| Saved order | the shuffled order is persisted with the session when randomizing is on | `0xa66d40` | — |
| Empty selection | start-form mode switch (modes 0,1,2,3,5); if no items remain, show `SELECTED_PARAM_NOT_INCLUDE_QUESTIONS` ("No questions match the specified criteria.") and do not start | `0xa5ec08` | `ev_54e7489f…` |
| Time limit range | 1 … 999 minutes, step 1 | `TStartExamForm.TimeLimitEdit` (TVCEUpDown2) `Min=1, Max=0x3e7` | — |
| Incomplete items | marked incorrect (earn 0) | `END_EXAM_INCOMPLETE_MESSAGE` string | — |

String-level UI rules (English language block): max selections on a
multi-answer item equals the number of answers (`MULTIPLE_CHOICE_MAXIMUM_CHECKED`);
letter keys select choices (`MULTIPLE_CHOICE_INSTRUCTION_HTML`); fill-in
alternatives are separated by `-or-` (`FILL_IN_THE_BLANK_ANSWER_SEP`).

Full evidence IDs:
`ev_462cb3369ba62b950c50eead7227aa13c9a72c866527ac17d83c7233599febd4`,
`ev_ae087d9b6bceeaeb5740ec29e9dc0ccdb199182081785fafd22445ed75b263d9`,
`ev_b16187edf655848d89836a8f22df44e3b41c6f703ce752951694e7b0be34256c`,
`ev_e05c78725e7170c7745b3cc53b2a2a3090560dacfb7dc39c846fdfc57d26c277`,
`ev_b114abc80046baacaead71ca3d09c94a89bf7feeef1a1e765eb02b63d5b31c85`,
`ev_54dd3ac934a3ce007c8900e396bb09122ea0d7ea4d20caf671d9cd885e80f89a`,
`ev_d6f69fbc806d6692a04b230ca98c607b0fba5189905d6c6c0cc92c99966b840f`,
`ev_54e7489f10d8b46fba896b022e98dfa5fe15788b825a1f7eb4a1491637ab90bf`.

## Not established

- **Per-type earned points / partial credit.** `+0x20` is only seen being
  restored from saved sessions (`0x994608`, `0x9946a0`); the per-question-type
  code that grades a response and writes it was not found.
- **Per-item point values in native (format-62/63) records.** The Player reads
  them from the file (`0x994544`), but the field is not mapped in
  `docs/ANDROID-QUESTION-SCHEMAS.md`.
- **Defaults** when a file sets no passing score or time limit, and
  training-mode behaviour. A separate rebuild guessed 800 / 90 minutes; those
  are estimates and are not used here.

## How Study Player uses this

- `exam_engine.player_score`, `player_section_percent`, `player_item_correct`,
  `player_passed` and `player_time_limit` implement the rules above and are
  tested on synthetic inputs (`tests/test_player_rules.py`). They are **not**
  wired into `score()`: until item points and per-type earned points are
  established, native practice keeps unweighted, all-or-nothing grading
  (equivalent to the Player's formula only when every item is worth 1 point).
- Native practice (`native_study.practice_exam`) now uses the header's
  `time_limit_minutes` when it lies inside the Player's 1–999 range, and falls
  back to 30 minutes otherwise.
- OEF keeps its own documented `correct * 1000 // total` rule
  (`docs/OEF-SUPPORT.md`); JSON exams keep their percentage rules.

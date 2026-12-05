# CR-01 — repeat admission at the door

| Field | Decision |
| --- | --- |
| Source | Engineering scenario derived from the pretix first-scan timestamp and the Humanitix repeat-ticket workflow in the requirements appendix. This is a project-authored change request. |
| Baseline | step-3. An initial admission succeeds. A second attempt exits 2 with ALREADY_ADMITTED and hides the original time from the operator. |
| Trigger | A guest presents the same ticket after the first response was lost, or a second person presents it. The guest’s identity and reason for retrying are unknown to the software. |
| Requested behavior | On a repeat in the same event, return exit 0, outcome REPEAT, allow_entry false and the original UTC admission time. Only the first successful use returns allow_entry true. |
| Decision | Accept for this release. The operator can see whether a first entry exists without permitting another person through. |
| Rejected alternatives | A second ADMIT would give misleading door permission. A generic error requires a separate roster lookup to recover the original time. |
| Compatibility | CLI consumers that treat exit 0 alone as permission must read allow_entry. The proposed response changes the repeat path only. The admission timestamp and primary key already exist in the baseline. |

## Impact analysis

| Artifact | Change | Release check |
| --- | --- | --- |
| Requirements and use case | Retain the first-entry rule in FR-05. Add FR-07 and amend UC-04’s admitted alternative. | First returns true, repeat returns false, wrong event and cancellation still reject. |
| State and sequence models | Add the ADMITTED self-transition in ST1 and replace the repeat branch in S4. | Each affected transition points to a requirement. All five use cases still have a sequence. |
| Design and storage | Reuse Desk.admit, the event-scoped view and the admission primary key. | No schema migration. Open an on-disk snapshot produced with the baseline. |
| Code and CLI | Change the admitted branch in Desk.admit. The CLI already serializes service results. | Compare output, exit code and timestamp through the normal entry point. |
| Tests and links | Revise T12, add the concurrent replay T24 and baseline-file compatibility T30. Map all three to FR-07. | One admission, one positive permission and stable time under retry. |
| Desk instructions | Document the meaning of allow_entry and the behavior of older clients. | Follow the repeated-admission example in README. |

**Rollback.** If the gate must revert, restore the step-3 service and its admission instructions together. Both versions read the same tables. Communicate the exit-code difference to users of scripted consumers before switching.

## Verification and disposition

Implemented and accepted against FR-07. Against the step-3 behavior, T12 raised ALREADY_ADMITTED, T24 observed that error in one competing call, and T30 received exit 2 on the stored baseline ticket. After the service change all three passed, with one admission per ticket. The 30-case uninstrumented release record and the coverage tables are linked from [the report](../test-report.md). The baseline-to-release schema diff is empty.

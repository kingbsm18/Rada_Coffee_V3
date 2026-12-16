# RADA Coffee V3.6-R1 — Controlled Correction Report

**Date:** 2026-12-16
**Corrected document:** `references/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.6(1).md`
**Requested target path:** `references/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.6(1)(2).md` (not present in the workspace)
**Original archive:** `references/archive/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.6(1).md` (preserved)

## Exact change list

1. Made the existing `(1).md` revision the corrected working document because the requested `(1)(2).md` did not exist; preserved the archive unchanged.
2. Revised R4 status vocabulary to distinguish reconciliation state, anomaly type, manager review, operational health and close outcome. Defined `DATA_INCOMPLETE` once as an accepted event lacking an absent/invalid required attribute for classification or matching; separated it from pending source coverage, ambiguity and ingestion rejection.
3. Prohibited confirmed anomaly → `UNRESOLVED` absent an explicitly approved transition; limited close-time `UNRESOLVED` to non-confirmed incomplete/pending cases. Removed implication that elapsed time confirms an anomaly.
4. Marked R2.2 mapping scope/re-evaluation, R10 P18 outage thresholds, R16–R18 P-dependent configuration/import/model details, and R6.4–R6.5 Hub implementation choices as proposed wherever dependent on P14–P27. Retained approved Cloud/Edge responsibility and outage safety principles.
5. Marked TD19–TD30 as proposal-only implementation details pending P20–P27 approval; numerical values are not normative by inclusion.
6. Renumbered ADR-EDGE-002 as 5.6 and compatibility/status as 5.7; nested ADR headings under Section 5 to remove duplicate/foreign heading levels.
7. Added the P14–P27 status consistency matrix in Section 13.2. All remain PROPOSED; no approval source was found in the supplied materials.
8. Tightened R2 and R4 acceptance assertions and clarified the acceptance table’s scope: references to proposals do not enter approved acceptance scope.
9. Updated implementation readiness and this register to retain unresolved decisions instead of claiming complete consistency.

## Remaining contradiction and ambiguity register

| ID | Remaining issue | Status / impact |
| --- | --- | --- |
| C01 | CV mapping/model ownership: tenant versus establishment scope and inheritance. | Unresolved; F01. |
| C02 | ONNX runtime versus `.engine` support and `.pt` conversion chain. | Unresolved; F02. |
| C03 | Matching window direction, event-time watermark, clock skew and finalization. | Unresolved; F03. |
| C04 | Full matching allocation, tie-breaking, partial quantity and atomicity. | Unresolved; F04. |
| C05 | Replay/correction, closed-event treatment and configuration reproducibility. | Unresolved; F05. |
| C06 | Tolerance consumption and financial treatment. | Unresolved; F06. |
| C07 | POS freshness and camera coverage, including partial outages. | Unresolved; F07. |
| C08 | Partial/repeated refunds, void precedence and post-close corrections to confirmed anomalies. | Unresolved; F08/F15. |
| C09 | R15 20% alert denominator, window, sample size, repeat and recovery. | Unresolved; F09. |
| C10 | P26’s proposed 90% mapping threshold relative to required operational mappings. | Unresolved; F10. |
| C11 | Retention, raw POS data, tenant closure, export, deletion, backups, legal holds and CNDP review. | Unresolved; F11. |
| C12 | POS limited mode and service expectations during feed outage. | Unresolved; F13. |
| C13 | Hosting, Edge capacity, two-camera target, scheduling fairness and numeric performance claims lack benchmark evidence. | Unvalidated; F12/F14. |
| C14 | Individual decisions P14–P27 have no explicit approval source. | All remain PROPOSED; F16. |
| C15 | The approved R13 source does not decide final reporting/correction behavior for a confirmed anomaly at close. | Unresolved; confirmed anomalies cannot be changed to `UNRESOLVED`; F15. |

## P14–P27 status consistency

See the complete item-by-item matrix in Section 13.2 of the corrected document. Status is PROPOSED for every P14–P27 identifier. TD19–TD30 implementation detail is proposal-only; no linked technical text has been used as evidence of founder approval.

## Implementation readiness

**Ready at specification level only:** stated tenant isolation and role boundaries; core menu/category requirements within approved scope; Cloud/Edge responsibility split; Cloud matching boundary; local RTSP responsibility; base Edge authentication/durable-event direction; decimal financial representation; status vocabulary; audit direction; and suppression of absence-based anomalies when required source evidence is unavailable.

**Not implementation-ready:** deterministic matching/finalization; late and out-of-order corrections; partial refunds; tolerance accounting; camera coverage gates; `DATA_INCOMPLETE` correction/replay; confirmed anomaly behavior at service close; R15 alert computation; POS limited mode; CV inheritance; `.engine` support; privacy/retention/deletion/export; P26 mapping threshold; infrastructure/Edge performance thresholds; and P14–P27-dependent implementation details.

This assessment does not mean implemented, tested, piloted or production-validated. No founder decisions were made, and the document does not claim complete consistency while C01–C15 remain.

## Validation record

- Confirmed requested `(1)(2).md` target absent; corrected the existing `(1).md` file and retained the archive path.
- Confirmed R1–R39, TD1–TD32 and P1–P27 identifiers remain represented.
- Confirmed P14–P27 are each marked PROPOSED in the matrix and decision journal.
- Confirmed ADR numbering is nested in Section 5 and there is no second `### 5.2` heading.
- Confirmed application code was not modified. No application test suite was run; checks were document-structure and status checks only.

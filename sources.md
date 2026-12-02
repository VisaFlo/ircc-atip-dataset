# Sources & Verification

Every thread in this dataset comes from records released by Immigration, Refugees and
Citizenship Canada under the **Access to Information Act**, via informal re-requests of
completed ATIP packages. Anyone can obtain the same source PDFs, free:

1. Go to the Government of Canada's completed-ATI search: https://open.canada.ca/en/search/ati
2. Search a request number below → "Request a copy of records" → submit the informal request form ($0)
3. IRCC emails the released package (typically within days)

## ATIP packages in this dataset

| ATIP request | Mailbox period covered | Pages |
|---|---|---|
| A-2021-10864 | 2016-01 – 2017-12 | 4,029 |
| A-2021-10866 | 2018-01 – 2019-12 | 4,619 |
| 1A-2022-39382 | 2017-01 – 2022-06 (Q&A) | 3,763 |
| 2A-2021-90643 | 2020-01 – 2021-10 | 4,600 |
| 1A-2023-40296 | 2022-01 – 2023-06 (Q&A) | 569 *(pending delivery)* |
| A-2024-69262 / A-2024-69944 / A-2025-13305 | 2023-05 – 2023-12 | 1,331 *(pending delivery)* |
| A-2025-13306 / 13307 / 13308 / 13309 | 2024 Q1–Q4 | 4,606 |
| A-2025-13310 | 2025-01 – 2025-04 | 2,129 *(pending delivery)* |
| A-2025-72666 | 2025-05 – 2025-09 | 2,617 |
| A-2025-81965 | 2025-10 – 2025-11-20 | 970 |
| A-2025-85182 | 2025-11-21 – 2025-12-31 | 615 |
| A-2026-39320 | 2025-10 – 2025-12 (Q&A; overlaps A-2025-81965 / A-2025-85182) | 1,709 |
| A-2026-37384 | 2026-01 | 584 |
| A-2026-37381 | 2026-02 | 486 |
| A-2026-09327 | 2026-03 | 457 |
| A-2026-37350 | 2026-04 | 430 |
| A-2026-37456 | 2026-05 | 459 |
| A-2026-37431 | 2026-06 | 490 |

Months are the request periods (emails received by the mailbox). A thread's `date` is
IRCC's reply date, so a March question answered in May is filed under May.

Two smaller releases about the mailbox itself are in [`manuals/`](manuals/README.md):
A-2025-92038 (the mailbox's 30-day service-standard counts, 2024–2025) and 1A-2025-09826
(IRCC's internal emails on the February 2026 APR portal IMM 5710/5708 upload error).

*(ingesting)* = package received, OCR/parsing in progress — lands in the next data update.
*(pending delivery)* = informal request submitted, IRCC delivery pending.


## Raw source PDFs

All received release packages are attached, exactly as IRCC delivered them, under
[**Releases → source-pdfs-v1**](https://github.com/VisaFlo/ircc-atip-dataset/releases/tag/source-pdfs-v1)
(kept out of the git tree so clones stay light). Redactions are IRCC's own (s.19(1)).
The nine packages delivered in December 2026 (A-2026-39320 … 1A-2025-09826, 69 MB) are
under [**Releases → source-pdfs-v2**](https://github.com/VisaFlo/ircc-atip-dataset/releases/tag/source-pdfs-v2).

Where a parsed record still showed a requester's name, email address or licence number
that IRCC left unredacted, the parsed text says `[name withheld]`, `[email withheld]` or
`[licence no. withheld]` instead.

## Licence
- Source records: released under the Access to Information Act; contains information
  licensed under the Open Government Licence – Canada.
- Pipeline code and dataset structure: MIT (see LICENSE).

Personal information in the source records was redacted by IRCC under s.19(1) before release.

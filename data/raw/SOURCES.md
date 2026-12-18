# Data sources

All documents are published by the Monetary Authority of Singapore (MAS) and are publicly available.
The PDFs are **not** committed to this repo. Download them from the links below and save them to
`data/raw/pdfs/` using the filename in the table.

- Scope: documents relevant to **banks in Singapore** on technology risk, cyber hygiene,
  outsourcing and AI risk management.
- URLs and dates last checked: 2026-12-16
- Status: 8 documents selected. Fill in `Downloaded`, `Pages` and `SHA-256` after downloading.

## Documents

| ID | Title | Type | Date | Official page | Filename |
|---|---|---|---|---|---|
| `mas-trm-guidelines` | Guidelines on Risk Management Practices – Technology Risk (TRM Guidelines) | Guidelines (not legally binding) | Published 18 Jan 2021 | https://www.mas.gov.sg/regulation/guidelines/technology-risk-management-guidelines | `mas-trm-guidelines.pdf` |
| `mas-fsm-n05` | Notice FSM-N05: Technology Risk Management (banks) | Notice (legally binding) | Effective 10 May 2024 (replaced Notice 644) | Find via https://www.mas.gov.sg/regulation/cyber-security | `mas-fsm-n05.pdf` |
| `mas-fsm-n06` | Notice FSM-N06: Cyber Hygiene (banks) | Notice (legally binding) | Issued 9 May 2024, effective 10 May 2024 (replaced Notice 655) | https://www.mas.gov.sg/regulation/cyber-security | `mas-fsm-n06.pdf` |
| `mas-faq-cyber-hygiene` | FAQ: Notice on Cyber Hygiene | FAQ | Check document | https://www.mas.gov.sg/regulation/cyber-security | `mas-faq-cyber-hygiene.pdf` |
| `mas-outsourcing-banks` | Guidelines on Outsourcing (Banks) | Guidelines | Dated 11 Dec 2023, effective 11 Dec 2024 | https://www.mas.gov.sg/regulation/guidelines/guidelines-on-outsourcing-banks | `mas-outsourcing-banks.pdf` |
| `mas-notice-658` | Notice 658: Management of Outsourced Relevant Services (banks) | Notice (legally binding) | Dated 11 Dec 2023, effective 11 Dec 2024 | https://www.mas.gov.sg/regulation/notices/notice-658 | `mas-notice-658.pdf` |
| `mas-faq-notice-658-1121` | FAQ for Notice 658 and 1121 | FAQ | 11 Dec 2024 | https://www.mas.gov.sg/regulation/faqs/faq-on-outsourcing-guidelines | `mas-faq-notice-658-1121.pdf` |
| `mas-ai-rm-guidelines` | Guidelines on Artificial Intelligence Risk Management for Financial Institutions | Guidelines | Issued 7 Oct 2026; phased adherence from 7 Oct 2027 and 7 Oct 2028 | https://www.mas.gov.sg/regulation/guidelines/guidelines-on-artificial-intelligence-risk-management-for-financial-institutions | `mas-ai-rm-guidelines.pdf` |

### Direct PDF links I found

Use these where available. For any row not listed here, open the official page and use its
download link.

| ID | Direct PDF URL | Confidence |
|---|---|---|
| `mas-fsm-n06` | https://www.mas.gov.sg/-/media/mas-media-library/regulation/notices/trpd/notice-fsm-n06/mas-notice-fsm-n06.pdf?sc_lang=en | Seen in MAS search results |
| `mas-faq-cyber-hygiene` | https://www.mas.gov.sg/-/media/mas-media-library/regulation/faqs/trpd/faqs---notice-on-cyber-hygiene/faq---notice-on-cyber-hygiene.pdf | Seen in MAS search results |
| `mas-faq-notice-658-1121` | https://www.mas.gov.sg/-/media/mas-media-library/regulation/faqs/bd/faq-on-outsourcing-guidelines/faq-for-notice-658-and-1121_11dec2024.pdf | Seen in MAS search results |
| `mas-outsourcing-banks` | https://www.mas.gov.sg/-/media/mas-media-library/regulation/guidelines/bd/guidelines-on-outsourcing/guidelines-on-outsourcing-banks.pdf | Referenced inside a MAS FAQ; verify it opens |
| `mas-ai-rm-guidelines` | https://www.mas.gov.sg/-/media/mas-media-library/regulation/guidelines/bd/guidelines-on-artificial-intelligence-risk-management-for-financial-institutions/guidelines-on-artificial-intelligence-risk-management.pdf | Quoted by a third-party article; verify it opens |

## Things that changed (read before building the golden set)

These matter because the corpus must match what is current, and they make good test questions.

| Topic | What changed |
|---|---|
| Cyber Hygiene Notice for banks | **Notice 655 was cancelled** with effect from 10 May 2024. The current notice for banks is **FSM-N06**. |
| Technology Risk Management Notice for banks | **Notice 644 was replaced by FSM-N05** on 10 May 2024. |
| Outsourcing guidelines | The single 2016 *Guidelines on Outsourcing* is cancelled. There are now separate guidelines for **banks** and for **financial institutions other than banks** (effective 11 Dec 2024). |
| Third-party risk | MAS consulted on proposed *Guidelines on Third-Party Risk Management* (P004-2026, 6 Mar to 20 Apr 2026). Check whether a final version has been issued. |
| TRM Notices | MAS consulted on proposed amendments to the TRM Notices (published 10 Jun 2026, closed 31 Jul 2026). Check whether the amended Notices are final before you download FSM-N05. |
| AI risk management | The final Guidelines were issued on 7 Oct 2026, after a Nov 2025 consultation. Adherence is phased (oversight and policies by 7 Oct 2027; life cycle controls and capability by 7 Oct 2028). |

Check each page's "Last Revised Date" before downloading, and record it in the table above.

## Optional documents to add later

| Candidate | Why |
|---|---|
| MAS Information Paper on AI Model Risk Management (Dec 2024) | Practical industry practices; useful for multi-document synthesis questions |
| Guidelines on Business Continuity Management | Pairs with TRM for recovery and availability questions |
| PDPC advisory guidelines | Second domain, only if you want a harder test |

Keep the corpus at 8 to 12 documents. More documents make evaluation slower without making the
project more impressive.

## Licensing and terms of use

- Documents are used for non-commercial portfolio and educational purposes only.
- Check MAS's website terms of use before publishing, and record the date you checked: `____`
- Answers cite the document title and page. Full documents are not redistributed in this repo.
- RegLens is not affiliated with MAS and does not provide legal or compliance advice.

## Download log

| ID | Downloaded | Pages | SHA-256 |
|---|---|---|---|
| `mas-trm-guidelines` | 2026-12-18 | 57 | 2b8959e883bd66cb17286bdfc3e04fc181a6cd0ad786c99d4998c2d6c3e0efcb |
| `mas-fsm-n05` | 2026-12-18 | 3 | 4db66f0feabb9e24e017b3d96fdf0306c3b7c02bc7945b0b49ffb8727d2d26b6 |
| `mas-fsm-n06` | 2026-12-18 | 4 | 95f1a911aa6972b1b068bce2ce96465adeb128c6297bff0d810fa8073b388736 |
| `mas-faq-cyber-hygiene` | 2026-12-18 | 3 | a8bddc9344f7a1fbbd3a7d1b79cf62e2d7964c8baaa932c3e32d115f678a2051 |
| `mas-outsourcing-banks` | 2026-12-18 | 25 | df3d4604244b3ab9a1e24766e1447af784d9d2334c6159fcb818c8f2fb157c38 |
| `mas-notice-658` | 2026-12-18 | 25 | 52ed4347e5815db370c1a14315b2ce00db49f92aed721c917949ef0e963609db |
| `mas-faq-notice-658-1121` | 2026-12-18 | 15 | 38c9316876f3f7be383c1c1c7848b6e38781b6c81efec41de55672a2c9589ac5 |
| `mas-ai-rm-guidelines` | 2026-12-18 | 30 | d9a4095569da34078e2cd597cc992910e63cf88471c59cb654c0413dbaed5c6d |

## Known parsing issues

Fill this in during Step 3 as you inspect the parsed text.

| ID | Issue | Handling |
|---|---|---|
|`mas-trm-guidelines` | Title, Date, Topic repeat every page | Workout a table to remove these|
|`mas-trm-guidelines` | Subtopic is another page, cause the meaning different | Different way to read PDF|
|`mas-trm-guidelines` | Appear page number| Need a logic to clean accordingly| 
|`mas-trm-guidelines` | Sub item and next big topic too close. Which no belongs to it. | Different way to chunk and read PDF|

## Changelog

- 2026-12-16: Initial list of 8 documents (banks scope).

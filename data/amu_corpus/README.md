# AMU Corpus

Document corpus about Aligarh Muslim University (AMU), collected for the RAG demo. It covers what students, teachers and non-teaching staff look up: admissions, examinations, fees, hostels, discipline, scholarships, leave, pay, pension, promotions, and the University's Act, Statutes and Ordinances.

## At a Glance

| Item | Value |
|---|---|
| Documents | 146 |
| Total pages | 2893 |
| Formats | 1 DOCX, 145 PDF |
| Official files (downloaded unmodified) | 125 |
| Converted from web pages by Claude | 21 |
| Scanned (no text layer, needs OCR) | 36 |
| Collected | 2026-11-08 |

`manifest.csv` lists every file with its title, source URL, origin, text layer and page count. The documents themselves are in `files/`.

## Origin of the Files

### Official files

125 files were downloaded as published, byte for byte. The only change is the filename: AMU's servers use names like `1611765464.pdf`, so each file was renamed to a descriptive ASCII, hyphenated name. Nothing inside these files was edited.

### Files converted from web pages by Claude

21 files were **not** published by AMU as PDFs. Their content exists only as HTML pages on AMU websites. The ingestion pipeline accepts only PDF, DOCX and images, so Claude built these PDFs:

1. Fetched the page HTML from the AMU site (or its content API).
2. Kept only the main content block, and stripped styling, scripts, images and hyperlinks.
3. Rendered the remaining text and tables to an A4 PDF with PyMuPDF.

What Claude added to each converted PDF:

- a title line, for example `Aligarh Muslim University: Sarojini Naidu Hall`
- a section heading per source page, for example `Hostel Rules`, `Allotment Policies`
- a `Source: <url>` line under each heading

No content was written, summarised or paraphrased. The body text is AMU's own wording. Hall PDFs combine up to four pages of the same hall (hostel rules, allotment policies, hall dues, facilities), keeping only pages that had real content.

| File | Built from | Pages |
|---|---|---|
| `amu-aftab-hall.pdf` | https://www.amu.ac.in/halls/aftab-hall | 3 |
| `amu-b-r-ambedkar-hall.pdf` | https://www.amu.ac.in/halls/b-r-ambedkar-hall | 5 |
| `amu-begum-azzezun-nisa-hall.pdf` | https://www.amu.ac.in/halls/begum-azzezun-nisa-hall | 6 |
| `amu-bibi-fatima-hall.pdf` | https://www.amu.ac.in/halls/bibi-fatima-hall | 6 |
| `amu-dean-students-welfare.pdf` | https://www.amu.ac.in/miscellaneous/dean-students-welfare | 8 |
| `amu-disability-unit.pdf` | https://www.amu.ac.in/miscellaneous/disability-unit | 6 |
| `amu-fee-refund-policy.pdf` | https://amucontrollerexams.com/page/view/refund-of-fee-1729837353 | 1 |
| `amu-hadi-hasan-hall.pdf` | https://www.amu.ac.in/halls/hadi-hasan-hall | 6 |
| `amu-indira-gandhi-hall.pdf` | https://www.amu.ac.in/halls/indira-gandhi-hall | 4 |
| `amu-mohammad-habib-hall.pdf` | https://www.amu.ac.in/halls/mohammad-habib-hall | 5 |
| `amu-mohsinul-mulk-hall.pdf` | https://www.amu.ac.in/halls/mohsinul-mulk-hall | 4 |
| `amu-nadeem-tarin-hall.pdf` | https://www.amu.ac.in/halls/nadeem-tarin-hall | 6 |
| `amu-redressal-of-grievances-of-students.pdf` | https://www.amu.ac.in/miscellaneous/redressal-of-grievances-of-students | 6 |
| `amu-ross-masood-hall.pdf` | https://www.amu.ac.in/halls/ross-masood-hall | 3 |
| `amu-sarojini-naidu-hall.pdf` | https://www.amu.ac.in/halls/sarojini-naidu-hall | 10 |
| `amu-sir-syed-hall-south.pdf` | https://www.amu.ac.in/halls/sir-syed-hall-south | 5 |
| `amu-sir-ziauddin-hall.pdf` | https://www.amu.ac.in/halls/sir-ziauddin-hall | 2 |
| `amu-students-counselling-centre.pdf` | https://www.amu.ac.in/miscellaneous/students-counselling-centre | 4 |
| `amu-sulaiman-hall.pdf` | https://www.amu.ac.in/halls/sulaiman-hall | 3 |
| `amu-university-health-services.pdf` | https://www.amu.ac.in/miscellaneous/universiy-health-services | 11 |
| `amu-viqarul-mulk-hall.pdf` | https://www.amu.ac.in/halls/viqarul-mulk-hall | 4 |

> When the chatbot cites one of these files, it is citing a PDF AMU never published, even though the words are AMU's. Mention this if it comes up in the demo, or replace these files with browser "Save as PDF" printouts of the same pages.

## Sources

| Site | What came from it |
|---|---|
| [amu.ac.in](https://www.amu.ac.in) and its content API `api.amu.ac.in` | Office, faculty, college, centre, school, library and hall pages, and the PDFs they link (most of the corpus) |
| [amucontrollerexams.com](https://amucontrollerexams.com) | Admission guides and supplements, examination regulations, certificate and transcript forms, Ph.D. ordinances, fee refund policy |
| [antiragging.in](http://www.antiragging.in) | UGC anti-ragging regulations |

How the documents were found: every office, faculty, college, centre, institute, school, library and hall listed by the amu.ac.in content API (253 units, about 2,900 subpages, about 5,500 document links) was crawled, together with both Controller of Examinations sites and web searches. Links were then filtered by hand to rules, policies, ordinances, handbooks, calendars, guidelines and forms. Tenders, results, meeting minutes, attendance sheets, seniority and candidate lists, RTI quarterly returns and job adverts were left out.

## Documents by Category

Origin: **O** = official file, **C** = converted from a web page by Claude. Text: **T** = has a text layer, **S** = scanned, needs OCR.

### Governance: Act, Statutes, Ordinances (18)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-academic-ordinances.pdf` | Academic Ordinances | 478 | O | T |
| `amu-act-1920-updated.pdf` | Updated AMU Act XL of 1920 | 30 | O | T |
| `amu-composition-academic-council.pdf` | Composition of the Academic Council | 1 | O | T |
| `amu-composition-executive-council.pdf` | Composition of the Executive Council | 2 | O | T |
| `amu-composition-university-court.pdf` | Composition of the University Court | 3 | O | T |
| `amu-fyup-ordinances-academic.pdf` | FYUP Ordinances (Academic) | 14 | O | T |
| `amu-ordinance-bridge-course.pdf` | Ordinance Bridge Course | 4 | O | S |
| `amu-ordinance-secondary-school-certificate.pdf` | Ordinance (Academic) Chapter IV C relating to Secondary School Certificate Examination | 8 | O | S |
| `amu-ordinance-senior-secondary-certificate.pdf` | Ordinance (Academic) relating to Senior Secondary School certificate | 13 | O | S |
| `amu-ordinances-executive.pdf` | Ordinances (Executive) | 263 | O | T |
| `amu-ordinances-non-teaching-staff.pdf` | Ordinances for Non-Teaching Staff | 32 | O | T |
| `amu-phd-ordinances-2018.pdf` | Ph.D. Ordinances (from 2018-19) | 13 | O | S |
| `amu-phd-ordinances-current.pdf` | Ordinances For Ph.D | 10 | O | T |
| `amu-phd-regulations-current.pdf` | Regulations For Ph.D | 9 | O | T |
| `amu-regulations-university-court.pdf` | Regulations of the University Court | 8 | O | T |
| `amu-statutes-updated.pdf` | Updated Statutes of the University | 125 | O | T |
| `amu-students-union-election-regulations-2019.pdf` | AMU Students' Union (conduct election) amended Regulations, 2019 | 23 | O | T |
| `amu-unani-pg-regulation-2016.pdf` | Unani PG Regulation 2016 | 17 | O | T |

### Admissions (17)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-children-of-alumni-admission-proforma.pdf` | Proforma for Admission under Children of Alumni (CA) Category | 1 | O | T |
| `amu-children-of-employee-admission-proforma.pdf` | Proforma for Admission under Children of Employee (CE) Category | 1 | O | T |
| `amu-fyup-exit-proforma.pdf` | Proforma for Exit From FYUP | 2 | O | T |
| `amu-fyup-vac-voc-courses-2022-23.pdf` | List of VAC & VOC Courses for FYUP 2022-23 | 6 | O | T |
| `amu-guide-to-admissions-2025-26.pdf` | Guide to Admissions 2025-26 | 183 | O | T |
| `amu-guide-to-admissions-2026-27.pdf` | Guide to Admissions 2026-27 | 187 | O | T |
| `amu-guide-to-admissions-schools-2025-26.pdf` | Guide to Admissions (Schools) 2025-26 | 26 | O | T |
| `amu-guide-to-admissions-schools-2026-27.pdf` | Guide to Admission Schools 2026-27 | 26 | O | T |
| `amu-guide-to-admissions-schools-supplement-fn-2026-27.pdf` | Guide to Admissions (Schools) Supplement-FN 2026-27 | 6 | O | T |
| `amu-guide-to-admissions-supplement-fn-2025-26.pdf` | Guide to Admissions Supplement-FN (Foreign Nationals/NRI) 2025-26 | 30 | O | T |
| `amu-guide-to-admissions-supplement-fn-2026-27.pdf` | Guide Supplement-FN (current) | 27 | O | T |
| `amu-guide-to-admissions-supplement-m-2025-26.pdf` | Guide to Admissions Supplement-M (Medical) 2025-26 | 6 | O | T |
| `amu-guide-to-admissions-supplement-m-2026-27.pdf` | Guide to Admissions (Supplement-M) (current) | 6 | O | T |
| `amu-guide-to-admissions-supplement-u-2026-27.pdf` | Guide to Admissions (Supplement-U) (current) | 4 | O | T |
| `amu-online-counselling-admission-user-guide.pdf` | User Guide for Candidates Online Counselling & Admission | 12 | O | T |
| `amu-procedure-departmental-test-courses.pdf` | Procedure for Departmental Test Courses | 12 | O | T |
| `amu-procedure-non-test-courses.pdf` | Procedure for Non Test Courses | 11 | O | T |

### Examinations and Certificates (13)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-coe-information-security-policy.pdf` | Information Security Policy | 11 | O | T |
| `amu-coe-terms-privacy-policy.pdf` | Online Payments Terms and Privacy Policy | 2 | O | T |
| `amu-degree-certificate-form.pdf` | Degree/Diploma/Certificate Form | 2 | O | T |
| `amu-duplicate-marksheet-form.pdf` | Duplicate Marksheet Form | 3 | O | T |
| `amu-exam-unfair-means-disorderly-conduct-regulations.pdf` | Examination (Control of Unfair Means and Disorderly Conduct) Regulations 2019 | 8 | O | T |
| `amu-migration-certificate-form.pdf` | Migration Certificate Form | 2 | O | T |
| `amu-phd-thesis-submission-proforma.pdf` | Proforma for submission of Ph.D thesis | 4 | O | T |
| `amu-provisional-certificate-form.pdf` | Provisional Certificate Form | 2 | O | T |
| `amu-rank-medal-certificate-proforma.pdf` | Proforma for Rank/Medal Certificate | 1 | O | S |
| `amu-re-evaluation-form.pdf` | Re-Evaluation Form | 2 | O | S |
| `amu-second-copy-degree-form.pdf` | Application for Second Copy of Degree/Diploma/Certificate | 2 | O | T |
| `amu-transcript-academic-record-form.pdf` | Transcript (Academic Record) Form | 1 | O | T |
| `amu-transcript-marks-grades-form.pdf` | Transcript (Marks/Grades) Form | 1 | O | S |

### Fees and Refunds (3)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-fee-refund-policy.pdf` | Fee Refund Policy | 1 | C | T |
| `amu-refund-credit-balance-cancellation-form.pdf` | Refund of Credit Balance of the Student on account of Cancellation of Admission | 1 | O | T |
| `amu-refund-form-2025-26.pdf` | Refund Form 25-26 | 1 | O | T |

### Discipline, Conduct and Anti-Ragging (15)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-anti-ragging-committee-2024-25.pdf` | Anti-Ragging Committee 2024-25 | 2 | O | S |
| `amu-anti-ragging-committee-2025-26.pdf` | Anti-Ragging Committee 2025-26 | 2 | O | S |
| `amu-anti-ragging-committee-2026-27.pdf` | ANTI-RAGGING COMMITTEE (ARC) 2026-27 | 1 | O | T |
| `amu-anti-ragging-monitoring-cell.pdf` | Anti-Ragging Monitoring Cell | 1 | O | S |
| `amu-anti-ragging-pamphlet-2024-25.pdf` | Anti-Ragging Pamphlet 2024-25 | 1 | O | T |
| `amu-anti-ragging-squad-2026-27.pdf` | Anti-Ragging Squad 2026-27 | 1 | O | S |
| `amu-guidelines-to-write-fir.pdf` | Guidelines to Write an F.I.R. | 3 | O | T |
| `amu-nursing-discipline-rules.pdf` | Discipline General Rules & Regulations | 7 | O | S |
| `amu-ragging-circular-ii.pdf` | Ragging Circular-II | 2 | O | S |
| `amu-ragging-circular.pdf` | Ragging Circular | 3 | O | S |
| `amu-ragging-pamphlet-2021.pdf` | Updated Ragging Pamphlet 2021 | 1 | O | T |
| `amu-school-promotion-rules.pdf` | 5. Promotion Rule (Class I to IX) | 2 | O | S |
| `amu-school-students-rules-conduct.pdf` | 2. Students Rules and Conduct | 9 | O | T |
| `amu-students-conduct-discipline-rules-1985.pdf` | Students' Conduct and Discipline Rules 1985 | 9 | O | T |
| `ugc-anti-ragging-regulations.pdf` | UGC Regulations on Curbing the Menace of Ragging | 49 | O | S |

### Hostels and Halls (16)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-aftab-hall.pdf` | Aftab Hall | 3 | C | T |
| `amu-b-r-ambedkar-hall.pdf` | B R Ambedkar Hall | 5 | C | T |
| `amu-begum-azzezun-nisa-hall.pdf` | Begum Azzezun Nisa Hall | 6 | C | T |
| `amu-bibi-fatima-hall.pdf` | Bibi Fatima Hall | 6 | C | T |
| `amu-central-allotment-committee-guidelines.pdf` | Guidelines of Central Allotment Committee | 12 | O | S |
| `amu-hadi-hasan-hall.pdf` | Hadi Hasan Hall | 6 | C | T |
| `amu-indira-gandhi-hall.pdf` | Indira Gandhi Hall | 4 | C | T |
| `amu-mohammad-habib-hall.pdf` | Mohammad Habib Hall | 5 | C | T |
| `amu-mohsinul-mulk-hall.pdf` | Mohsinul Mulk Hall | 4 | C | T |
| `amu-nadeem-tarin-hall.pdf` | Nadeem Tarin Hall | 6 | C | T |
| `amu-ross-masood-hall.pdf` | Ross Masood Hall | 3 | C | T |
| `amu-sarojini-naidu-hall.pdf` | Sarojini Naidu Hall | 10 | C | T |
| `amu-sir-syed-hall-south.pdf` | Sir Syed Hall South | 5 | C | T |
| `amu-sir-ziauddin-hall.pdf` | Sir Ziauddin Hall | 2 | C | T |
| `amu-sulaiman-hall.pdf` | Sulaiman Hall | 3 | C | T |
| `amu-viqarul-mulk-hall.pdf` | Viqarul Mulk Hall | 4 | C | T |

### Scholarships and Fellowships (8)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-bharat-sewa-trust-scholarship-notice-2019-20.pdf` | Notice regarding Bharat Sewa Trust Scholarship 2019-20 | 2 | O | S |
| `amu-donor-scholarships-notice-2019-20.pdf` | Notice regarding Donor Scholarships 2019-20 | 14 | O | S |
| `amu-donor-scholarships-notice-ii-2019-20.pdf` | Notice regarding Donor Scholarships-II 2019-20 | 7 | O | S |
| `amu-pmrf-taship-guidelines.pdf` | TAship guidelines | 3 | O | S |
| `amu-saifi-trust-scholarship-notice-2019-20.pdf` | Notice regarding Saifi Trust Scholarship 2019-20 | 2 | O | S |
| `amu-scholarship-directory-2025-01.pdf` | Directory of Fellowships/Scholarships/Aid (Jan 2025 edition) | 92 | O | T |
| `amu-scholarship-directory-2025-08.pdf` | Directory of Fellowships/Scholarships/Aid (Aug 2025 edition) | 104 | O | T |
| `amu-up-govt-scholarship-notice-2019-20.pdf` | Notice regarding U.P. Govt. Scholarship 2019-20 | 2 | O | S |

### Student Services and Welfare (14)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-abc-academic-bank-of-credits-sop.pdf` | Click here for SOP | 1 | O | T |
| `amu-academic-calendar-cdoe-2024-25.pdf` | ACADEMIC CALENDAR SESSION: - 2024-2025 | 1 | O | T |
| `amu-academic-calendar-engineering-even-2025-26.pdf` | Academic Calendar EVEN Semester 2025-2026 | 1 | O | S |
| `amu-academic-calendar-engineering-odd-2025-26.pdf` | Academic Calendar ODD Semester 2025-2026 | 1 | O | S |
| `amu-counselling-process-flowchart.pdf` | Students' Counselling Centre: Counselling Process Flowchart | 1 | O | T |
| `amu-dean-students-welfare.pdf` | Dean Students' Welfare | 8 | C | T |
| `amu-disability-unit.pdf` | Disability Unit | 6 | C | T |
| `amu-engineering-library-book-bank-rules.pdf` | Book Bank Rules | 1 | O | T |
| `amu-library-fair-use-e-resources.pdf` | Guidelines for Fair Use of E-Resources | 1 | O | T |
| `amu-redressal-of-grievances-of-students.pdf` | Redressal of Grievances of Students | 6 | C | T |
| `amu-students-counselling-centre.pdf` | Students' Counselling Centre | 4 | C | T |
| `amu-swayam-courses-sop.pdf` | SOP for SWAYAM Courses | 5 | O | T |
| `amu-university-health-services.pdf` | University Health Services | 11 | C | T |
| `amu-wifi-application-manual.pdf` | Manual for WiFi Application Procedure | 9 | O | T |

### Teaching Staff: Service and Career (13)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-academic-section-sop.pdf` | Standard Operating Procedure of Academic Section | 1 | O | T |
| `amu-adjunct-faculty-guidelines.pdf` | Guidelines for Adjunct Faculty | 5 | O | S |
| `amu-cas-application-form-fn4.docx` | FN4 (CAS - Assistant Professor, Associate Professor, Professor, Senior Professor | - | O | T |
| `amu-cas-pbas-proforma.pdf` | PBAS Proforma for Promotion under CAS | 11 | O | S |
| `amu-code-of-conduct-teachers.pdf` | Code of Conduct for University and School Teachers | 4 | O | T |
| `amu-consultancy-rules-guidelines.pdf` | Consultancy Rules and Guidelines | 16 | O | S |
| `amu-duty-leave-rules-conferences.pdf` | Rules and revised proforma for Duty Leave to the faculty members for attending National/ International Conference/ Seminar etc. on NO COST TO THE UNIVERSITY | 4 | O | T |
| `amu-faculty-entrepreneurship-policy.pdf` | Faculty Entrepreneurship Policy and SOP | 16 | O | T |
| `amu-guidelines-financial-assistance-research-scholars.pdf` | Guidelines for seeking Financial Assistance by the Research Scholars for attending National/ International Conference/ Seminar/ Symposia within India & abroad and for conducting Field Work & Publication Work | 4 | O | T |
| `amu-guidelines-financial-assistance-teachers-conferences.pdf` | Guidelines for seeking Financial Assistance by the University teachers for attending National/ International Conference/ Seminar/ Symposia etc. within India and abroad | 6 | O | T |
| `amu-guidelines-holding-conferences.pdf` | Guidelines for seeking financial assistance for holding National & International Conference/ Seminar etc. in the University | 1 | O | S |
| `amu-startup-policy-sop.pdf` | Start-up Policy and SOP | 9 | O | T |
| `ugc-regulations-minimum-qualifications-teachers-2018.pdf` | UGC Regulations on minimum qualifications for appointment of Teachers and other Academic Staff in Universities and Colleges and measures for the maintenance of standards in Higher Education, 2018 | 77 | O | T |

### Non-Teaching Staff: Service and Career (3)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-cadre-recruitment-rules.pdf` | Cadre Recruitment Rules | 406 | O | T |
| `amu-macp-guidelines.pdf` | MACP Guidelines | 11 | O | T |
| `amu-transfer-policy-non-teaching.pdf` | Transfer Policy [O.M. No. Admin/LD/5138/NT/SAQ dated 24.09.2013]; | 2 | O | S |

### All Employees: Leave, Pay, Advances, Pension (18)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-child-care-leave-proforma.pdf` | Proforma for Child Care Leave | 1 | O | T |
| `amu-computer-loan-form.pdf` | Application Form of Loan for Purchase of Computer | 2 | O | T |
| `amu-family-pension-set.pdf` | Family pension set | 18 | O | T |
| `amu-festival-advance-form.pdf` | Festival Advance Form | 1 | O | T |
| `amu-gpf-withdrawal-application.pdf` | भविष्य निधि से आहरण हेतु आवेदन /Application for Withdrawal from Provident Fund | 1 | O | T |
| `amu-house-building-advance-form.pdf` | Form for House Building Advance | 17 | O | T |
| `amu-hra-claim-form.pdf` | Claim Form for HRA | 1 | O | T |
| `amu-leave-application-form.pdf` | Leave Application for Earned Leave/Detention Leave/Half Pay Leave(Commuted Leave) | 2 | O | T |
| `amu-leave-rules-revised.pdf` | Leave Rules Revised | 65 | O | T |
| `amu-ltc-htc-application-form.pdf` | Application form for seeking permission to avail LTC/HTC facility | 2 | O | T |
| `amu-maternity-leave-om.pdf` | OM regarding eligbility of Maternity leave to a female employees vide O.M. No. 2853/NT dated 30.06.2015; | 1 | O | S |
| `amu-medical-attendance-scheme-membership-form.pdf` | Revised MAS Membership Form 19122024 | 4 | O | T |
| `amu-nps-partial-withdrawal-rules.pdf` | Rules of Partial withdrawal out of NPS corpus | 5 | O | S |
| `amu-paternity-leave-proforma.pdf` | Proforma for Paternity Leave | 1 | O | T |
| `amu-residential-accommodation-regulations.pdf` | AMENDED “REGULATIONS FOR CLASSIFICATION, ALLOTMENT AND VACATION OFRESIDENTIAL HOUSES/ ACCOMMODATIONS OF THE AMU ALIGARH” AS APPROVED BY EXECUTIVECOUNCIL IN ITS MEETING HELD ON 23.07.2022 UNDER ITEM NO. 10. | 3 | O | S |
| `amu-retirement-pension-proforma.pdf` | Retirement Pension Set Proforma | 13 | O | T |
| `amu-study-leave-bond.pdf` | Study Leave Bond | 4 | O | T |
| `amu-ta-da-rules-7th-cpc.pdf` | 7th Pay Commission TA/DA Rules | 20 | O | S |

### Campus Policies and Committees (2)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-internal-complaints-committee-rules.pdf` | Rules and Regulation of Internal Complaint Committee (ICC) | 18 | O | S |
| `amu-it-policies-guidelines.pdf` | A.M.U Information Technology Policies and Guidelines | 30 | O | T |

### Campus Forms and Facilities (6)

| File | Title | Pages | Origin | Text |
|---|---|---|---|---|
| `amu-banner-poster-request-proforma.pdf` | Request Proforma for Display of Banners and Posters | 1 | O | T |
| `amu-character-certificate-form.pdf` | Application Form for Character Certificate | 2 | O | T |
| `amu-cycle-stands-list.pdf` | List of Cycle Stands Working in the University | 2 | O | T |
| `amu-event-request-proforma.pdf` | Request Proforma for Organizing an Event | 1 | O | S |
| `amu-guest-house-room-booking-form.pdf` | Proforma for Booking of Rooms in University Guest House | 2 | O | T |
| `amu-vehicle-registration-form.pdf` | Registration Form for Cycle, Motor Cycle, Scooter, Car | 1 | O | T |

## Useful Test Cases in This Corpus

- **Version pairs:** Guide to Admissions 2025-26 vs 2026-27; FN, M and Schools supplements 2025-26 vs 2026-27; scholarship directory Jan 2025 vs Aug 2025; Ph.D. ordinances from 2018 (scanned) vs the current text; anti-ragging committees 2024-25, 2025-26 and 2026-27.
- **Tables:** fee refund tiers, hall dues (for example Sarojini Naidu Hall), admission intake and fee tables, TA/DA rates, academic calendars.
- **Scanned files:** UGC anti-ragging regulations (49 pages) and other files marked **S**, which exercise the OCR path.
- **DOCX:** `amu-cas-application-form-fn4.docx`.
- **Large reference texts:** Academic Ordinances (478 pages), Cadre Recruitment Rules (406), Executive Ordinances (263), Statutes (125).

## Not Obtained

| Document | Reason |
|---|---|
| Standalone university fee schedule | Not published. Fees appear in the admission guide appendices instead. |
| Statutes regarding appointment of Deans | Link returns a 404 page. |
| Guidelines for Students' Entitlement | Link returns a 404 page. |
| UGC plagiarism regulations 2018 | ugc.gov.in rejected the TLS handshake from the collecting machine. Download it manually in a browser. |
| Centre for Distance and Online Education documents | cdoeamu.ac.in loads its files with JavaScript, so links could not be listed. |
| Older student notices on old.amu.ac.in | The host no longer resolves. |
| A second 2026-27 admissions guide link | An earlier revision of the same guide (10 pages differ). Skipped as a near-duplicate. |

Files that were downloaded and then discarded: an AMU admin login page served at a Ph.D. ordinance link (the correct file was found at another path), a 404 page, a staff recruitment reservation table, a national suicide-prevention strategy (not AMU's), and two scans whose content could not be identified.

## Caveats

- **Size:** 146 documents and 2893 pages. This is far above the 20-50 document guideline in `data/corpus/README.md`, and full ingestion is slow on the free-tier lite models. A curated subset is recommended for the live demo.
- **Scanned files:** 36 scanned files go through OCR. OCR runs locally with Tesseract, so it costs time, not Gemini calls. Gemini is used for embeddings and for the vision pass, which is capped at MAX_VISION_PAGES (80) pages per ingestion run.
- **Personal data:** committee, squad and council member lists contain staff names and phone numbers. They are publicly posted by AMU, but the existing corpus rules ask for no personal data.
- **Dates:** some documents are old (for example the 2019-20 scholarship notices and the 1985 conduct rules). They are still the versions AMU publishes, but answers drawn from them may be outdated.
- **Git:** `files/` is not git-ignored yet, unlike `data/corpus/files/`.

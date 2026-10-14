# MED CASE test evidence

Session date: 8 October 2026.

The interface was the Vite application at `http://localhost:5178/`. The API was Django at `http://127.0.0.1:8000/`. The model configured for the server was `qwen3:4b`, reached through Ollama on the machine. Screenshots are in `docs/screenshots/`. They were taken from the running application. Demonstration passwords that the login page can print were masked in `01_login.png`. One account that is not part of the seeded demonstration set was masked on `15_trainer_dashboard.png`.

The historical 81-check script is not in the repository. It was not rerun. A new 27-check pass was run against the API and then deleted. That pass is not an 81/81 result.

## API pass

| Result | Count |
|---|---|
| Passed | 26 |
| Failed | 1 |
| Total | 27 |

The failure was case generation. The model returned JSON that could not be parsed (`Expecting ',' delimiter`). The call lasted 13970 ms. No case was saved.

The reasoning check required a stored score. A new perfect copy came back `ready`, with a reasoning score of 100 and an automatic score that stayed 100. The log shows that reasoning call at 8646 ms and the debrief at 4317 ms. The seeded paracetamol copy was still automatic 92, final 92, reasoning 95 after the pass. Temporary cases from the pass were deleted, and the demonstration student's competency profile was recomputed from the remaining history.

## Interface tests

| ID | Feature | Test | Result | Screenshot |
|---|---|---|---|---|
| T01 | Authentication | Open the login screen and sign in as the demonstration student | PASS | 01_login.png, 02_student_dashboard.png |
| T02 | Case library | Open the student library and confirm the draft is absent | PASS | 03_case_library.png |
| T03 | Case page | Open the published meningitis case on the summary tab | PASS | 04_case_details.png |
| T04 | Case solving | Fill keywords, summary, concept-map nodes and diagnosis on a temporary case | PASS | 05_case_solving.png |
| T05 | Submission | Submit that case | PASS. Automatic score 100. The temporary case was then deleted. | 06_submission_result.png |
| T06 | Deterministic score beside the other two results | Open the existing paracetamol report | PASS. Automatic 92, reasoning 95, trainer mark 92. The copy was not edited. | 07_deterministic_scoring.png |
| T07 | AI tutor | Request two hints before submission | PASS. Level 0 is the fallback sentence. Level 1 asks about pain intensity and does not name the diagnosis. | 08_ai_tutor_hint.png |
| T08 | RAG excerpts | Look for a screen that shows retrieved chunks | NOT AVAILABLE. The interface has no such panel. The knowledge index was empty. | — |
| T09 | Reasoning evaluation | Store a reasoning score on a new perfect copy, and read the existing paracetamol report | PASS. New copy: reasoning 100, automatic score unchanged at 100. Existing report: 95 beside 92. | 10_reasoning_evaluation.png |
| T10 | AI debrief | Read the stored paracetamol debrief | PASS. Strengths, gaps and revision lines are on the report. | 11_ai_debrief.png |
| T11 | Concept-map reading | Read the stored paracetamol map review | PASS. Semantic reading 92. Automatic score 92. Map points 20. | 12_concept_map_analysis.png |
| T12 | Competency profile | Open the student dashboard | PASS. Eight competencies have scores. Vital signs and laboratory interpretation have no bar. | 13_student_competency_profile.png |
| T13 | Adaptive recommendation | Read the next-case card | PASS. Acute coronary syndrome, with the paracetamol 92 result cited as the reason. | 14_adaptive_recommendations.png |
| T14 | Trainer dashboard | Open the trainer overview | PASS. One account outside the demonstration seed was masked on the figure. | 15_trainer_dashboard.png |
| T15 | Case graph | Scroll to the published-case graph | PASS. Drafts are excluded. Dehydration is named as a shared sign. | 16_trainer_intelligence.png |
| T16 | Trainer review | Open the existing paracetamol report as the trainer | PASS. The trainer comment is visible. No new mark was saved. | 17_trainer_review.png |
| T17 | AI case generation | Request a new draft during this session | FAIL. Invalid JSON, no case created. | — |
| T18 | Unpublished generated draft | Open the draft that was already in the database | PASS. The screen says students do not see it and the model cannot publish it. | 18_ai_generated_case_draft.png |
| T19 | AI rubric suggestion | Request a suggestion on that draft and do not save | PASS. Sliders showed 20 / 15 / 30 / 35. Stored weights stayed 40 / 30 / 20 / 10. Status stayed draft. | 19_ai_rubric_suggestion.png |
| T20 | Separate administrator interface | — | NOT TESTED. An administrator uses the same staff screens. A separate session was not captured, because the user list includes an account outside the demonstration seed. | — |

`10_reasoning_evaluation.png`, `11_ai_debrief.png` and `17_trainer_review.png` are the same paracetamol report as `07_deterministic_scoring.png`. `13_student_competency_profile.png` and `14_adaptive_recommendations.png` are the same dashboard view as `02_student_dashboard.png`. The revised report keeps one capture of each distinct screen. The other files remain here as evidence and are not figures in the PDF.

## Screenshot index

Figure numbers are those of the revised PDF. Diagrams that are not screenshots are omitted.

| Figure | File | What the report uses it for |
|---|---|---|
| 3.1 | 01_login.png | Sign-in, with printable credentials masked |
| 3.2 | 02_student_dashboard.png | Student home, next case and competencies |
| 3.3 | 03_case_library.png | Published library, including a demonstration card later removed |
| 3.5 | 05_case_solving.png | Workshop before submission |
| 3.6 | 06_submission_result.png | Automatic score of 100, with no reasoning score |
| 3.7 | 12_concept_map_analysis.png | Concept-map comment; rubric map points stay at 20 |
| 3.8 | 15_trainer_dashboard.png | Class view; one non-demonstration account masked |
| 3.9 | 08_ai_tutor_hint.png | Two hints that do not name the diagnosis |
| 3.10 | 07_deterministic_scoring.png | Automatic 92, reasoning 95, trainer mark 92 |
| 3.11 | 18_ai_generated_case_draft.png | Generated case kept as an unpublished draft |

Not used as report figures: `04_case_details.png`, `10_reasoning_evaluation.png`, `11_ai_debrief.png`, `13_student_competency_profile.png`, `14_adaptive_recommendations.png`, `16_trainer_intelligence.png`, `17_trainer_review.png`, `19_ai_rubric_suggestion.png`.

## What this session did not change

- The scoring function was not modified.
- The paracetamol copy was not graded again and its analysis was not regenerated.
- The asthma attempt was not submitted. Its three existing hints predate this session and were left in place.
- The knowledge index was not filled in, so no RAG screenshot was invented.
- The new generation that failed was not retried into a published case.
- The scoring behaviour of the application was not changed in order to improve the report.
- The report PDF is `PFE_MED_CASE_REPORT.pdf`, compiled from `report/main.tex`. That PDF is the revised report. `PFE_MED_CASE_REPORT.md` is an earlier reading copy and does not follow the revised chapter numbering.

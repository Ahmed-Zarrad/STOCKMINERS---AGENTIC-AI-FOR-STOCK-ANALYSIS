# StockMiners: Agentic AI for stock analysis

Project for Process Mining and Intelligence, based on the team presentation "StockMiners - Agentic AI for Stock Analysis" (Homo Agenticus, 10 November 2026). It models, simulates and mines the work of an investment professional, first by hand with a standard classifier factory (AS-IS), then with the agentic system of slide 5 (TO-BE). The presentation is in `../STOCK TREND DETECTOR/My teammates presentation/`.

**Start with `6. STOCKMINERS - Report.pdf`** (53 pages, or the `.html` version).

Educational project. The professional takes every final decision and nothing here is investment advice.

## Main results

| For one classifier (6,000 raw sessions) | AS-IS | TO-BE |
|---|---|---|
| Human tasks in the model | 19 (four roles) | 3 (one role) |
| Agent tasks in the model | 0 | 7 (four agents) |
| Configurations | 16.2 | 1.2 |
| Human cost of one decision on one stock | 7,094 units | 1,789 units |
| Total human cost | 36,098,892 units | 9,039,917 units |
| Total cost of the agents | 0 units | 934,578 units |
| **Total cost** | **36,098,892 units** | **9,974,495 units (72% less)** |

One unit is one step of level 1 done by an AI agent, the cheapest worker (2,400 a year). The rules are on the page "Cost rules" of file 3. The levels of the agents are not measured on real runs, and the quality of the predictions is not measured.

**The report, the landscape and the logs (6, 1, 5.0 to 5.6) still show the old version.** The numbers above come from `scripts/run_simulations.py`. They must be checked in BIMP.

Saving of each improvement, added one after the other: handoff level 0.7%, service level 72.0%, task level -0.3% of the AS-IS cost. At the task level the explained proposal saves 4.3%, but one question in five reviews costs more than that. It saves only below 19% of reviews with a question.

## Files

| File | Content |
|---|---|
| `1. Landscape.drawio` | Landscape of the AS-IS and of the TO-BE (2 pages) |
| `2. BPMN models/AS-IS` | 2.1 to 2.7, each one at handoff and at service level |
| `2. BPMN models/TO-BE` | 2.8 is slide 5 in BPMN, 2.9 to 2.12 are the four processes |
| `3. Use cases, mockups and data model.drawio` | Use-case diagram, cost rules, step tables of the 22 use cases and of the 7 agent tasks, 22 mockups, 3 class diagrams (16 pages) |
| `4.1`, `4.3` | Collapsed workflow of the AS-IS (normative model) and of the TO-BE |
| `4.2`, `4.4a`, `4.4b`, `4.4` | The four scenarios with the data for BIMP: AS-IS, + handoff, + service, + task (TO-BE) |
| `4.5` | Normative model with the settings of the brief for the log |
| `5.0` to `5.3` | Normative log (MXML, CSV, XES), transition map, mined models (BPMN and Petri nets) |
| `5.4` to `5.6` | Log with the three new cases, transition map, mined models |
| `5.7` | Improved model that accepts the new cases |
| `figures/`, `results/`, `scripts/` | Pictures, numbers, Python scripts |

## Which project goes with which presentation

| | This folder | `STOCK TREND DETECTOR` |
|---|---|---|
| Presentation | StockMiners - Agentic AI for Stock Analysis.pptx | Stock Trend Detector - event pitch.pptx |
| Client | an investment professional who decides | an investment fund that receives a signal |
| BUY, HOLD, SELL | the decision of the professional | the price change after 5 days (+2% and -2%) |
| Token | one session, which is one stock on one trading day | one record |
| Process log | 100 tokens, as in the brief | 2,000 tokens |

Do not compare the savings of the two reports (72% here, 43% there). This project also counts the daily work of the professional, the other one does not.

## Before you submit

- **Names.** Replace `[names and student numbers]` in `scripts/report_template.html`, then run `python scripts/build_all.py report`.
- **Topic.** The list of the course (`PMI-topics.txt`) has no topic on the stock market. Check that the professor has approved it.
- **Course tools.** BIMP, Disco, Apromore and ProM were not run. The numbers come from the scripts in this folder. The `.bpmn` files were opened with bpmn.io, but the import in the other tools was not tested. Appendix C of the report says which file to open in which tool.
- **Salaries.** They come from one website, read through search results. Check the four links in Appendix E.
- **Assumptions and open points.** Section 8 of the report lists them. The first one is who approves the model.
- **Still missing.** The Trello board and the individual reviews. The text of the cards is ready in `Trello cards.html`.

## Build again

Every number starts in `scripts/usecases.py`. After a change:

```bash
python scripts/build_all.py
```

It takes about one minute. **For now run only `python scripts/build_all.py models simulate heatmaps pictures diagrams`:** the step `report` stops until the report is written again, and the steps `logs` and `mine` replace the logs of section 5. It needs Python 3 with `lxml`, Google Chrome and an internet connection. Close the PDF before you start. `python scripts/test_mining.py` checks the mining algorithms on examples with a known answer.

The mockups and the sentences of the report have some typed numbers, so read them again after a change.

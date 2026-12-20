# Enterprise Business Health Intelligence (EBHI)

**End-to-end enterprise analytics | Data engineering | Business intelligence | Responsible machine learning**

**Author:** Cheki Wangchuk  
**Project type:** Educational enterprise analytics case study  

> **Portfolio and disclosure status:** Educational case study prepared for private technical review. Public disclosure and redistribution of code, data, reports, dashboards and derived results remain subject to permission and content review. 

## Project overview

Enterprise Business Health Intelligence is an integrated analytics project that evaluates how different business functions can be examined through a common, governed reporting framework. Rather than treating performance in each department as an isolated dashboard, the project connects relational data engineering, descriptive business analytics, retrospective predictive modelling and management reporting.

The analysis addresses eight enterprise functions: **finance and accounting, sales and commercial operations, procurement, manufacturing, inventory, human resources, payroll and service management**.

The principal objective is to identify evidence-supported areas for management investigation while distinguishing observed business indicators from unvalidated performance claims and automated decisions.

## Portfolio highlights

[Download the Power BI dashboard](06_PowerBI/Enterprise_Business_Health_Intelligence_Dashboard_Corrected.pbix) · [Read the executive report (PDF)](08_Executive_Reports/04_Final_Report/Enterprise_Business_Health_Assessment_Report_61D_Revised.pdf) · [View the executive presentation](08_Executive_Reports/05_Executive_Presentation/Enterprise_Business_Health_Intelligence_Executive_Presentation.pptx) · [Browse the dashboard gallery](10_Assets/Dashboard_Screenshots/)

![Enterprise Executive Overview](10_Assets/Dashboard_Screenshots/01_Executive_Overview.png)

## Project at a glance

| Measure | Scope |
| :--- | ---: |
| Original enterprise data tables | 82 |
| Original enterprise source records | 2,270,230 |
| Original source attributes | 922 |
| Departmental analytical source rows | 128,496 |
| Departments assessed | 8 |
| Departments with dated historical coverage | 7 |
| Power BI semantic model tables | 67 |
| Power BI semantic model data columns | 614 |
| Explicit governed DAX measures | 32 |
| Active semantic model relationships | 2 |
| Power BI report pages | 12 |
| Excel reporting workbooks | 4 |
| Retrospective predictive model candidates | 2 |
| Operationally approved predictive models | 0 |

The source records and analytical rows represent different data grains; they should not be interpreted as counts of unique enterprise transactions. The semantic model contains restricted reporting extracts, rather than a direct replication of the original relational database.

## Analytical architecture

```mermaid
flowchart TD
    A[Enterprise educational dataset] --> B[Python data profiling and quality assessment]
    B --> C[SQLite relational data model and validated SQL views]
    C --> D[Departmental analytical datasets and reporting controls]
    D --> E[Retrospective descriptive and predictive analysis]
    D --> F[Excel reporting]
    E --> G[Governed Power BI semantic model]
    F --> H[Departmental and executive reporting]
    G --> H
    H --> I[Management assessment and recommendations]
```

Validation evidence, source fingerprints, reporting permissions and analytical limitations accompany the major development stages. The architecture separates descriptive reporting from experimental model evaluation and operational authorization.

## Business questions

1. Which departments have sufficient historical data to support meaningful descriptive reporting?
2. Which recorded operational patterns merit further management investigation?
3. How do changes in coverage and incomplete outcomes affect interpretation of departmental indicators?
4. Do retrospective predictive candidates outperform simple references sufficiently to justify further evaluation?
5. What data quality, definition, governance and process improvements should management consider before operational deployment?

## Technology stack

| Technology | Application |
| :--- | :--- |
| Python | Data profiling, quality checks, ETL orchestration, analytical processing, model evaluation and evidence generation |
| SQLite and SQL | Relational data storage, joins, views, integrity checks, reconciliations and departmental analytical logic |
| Excel and openpyxl | Structured analytical workbooks, departmental reporting, executive summaries and charts |
| Power Query | Preparation and typing of reporting extracts |
| Power BI and DAX | Semantic modelling, governed measures, interactive departmental report pages, executive visualization |
| Machine learning | Chronological retrospective evaluation, baseline comparison, calibration, interpretation and decision-support assessment |
| Mermaid | Technical and process documentation |
| PowerShell | Local automation, artifact inventory, SHA-256 integrity manifests and controlled archival |

## Departmental business assessment

| Department | Analytical focus | Management interpretation |
| :--- | :--- | :--- |
| Finance and accounting | Recorded receipt activity, reconciliation and historical patterns | Approve currency, allocation and ledger definitions before stronger cash or liquidity claims |
| Sales and commercial | Order volume and distinct purchasing customers | Investigate demand and customer cohorts before inferring financial growth or customer value |
| Procurement | Recorded delays, completion outcomes and historical trends | Reconcile delivery commitments and receipts; distinguish unresolved orders from observed completions |
| Manufacturing | Work-order duration, completion coverage and cycle variability | Validate open orders and compare cohorts with equivalent follow-up |
| Inventory | Supply planning activity and negative projections | Reconcile planning recommendations to realized stock movements; a zero projection flag is not proof of stock availability |
| Human resources | Recorded working hours and overtime | Review aggregate workload and shift patterns without individual employee scoring |
| Payroll | Register-key validation and aggregate reconciliation | Resolve the lack of a usable analytical date before time-series reporting |
| Service management | Recorded service entries and billable/nonbillable hours | Validate labor coding and engagement mix before inferring utilization or profitability |

## Selected analytical findings

The restricted executive report identifies procurement and manufacturing as the first proposed investigation priorities. That priority order is a management recommendation based on evidence relevance, not a weighted enterprise health score.

| Finding | Case-study evidence | Interpretation |
| :--- | :--- | :--- |
| Historical analytical coverage | 119,648 of 128,496 rows dated within cutoff (93.1%) | Descriptive time-series reporting is supported for seven departments, subject to period and outcome guards |
| Procurement delivery reliability | 83.24% recorded late completions among 18,305 observed historical outcomes | Review the definition of on-time delivery, original commitments and unresolved orders |
| Manufacturing cycle variability | Median 18 days; 95th percentile 83 days among 12,997 usable completed outcomes | Long durations warrant investigation; declining recent coverage can bias observed cycle statistics |
| Payroll temporal coverage | 8,197 undated register-level rows | Aggregate reconciliation is available, but historical payroll trends are not authorized |
| Predictive readiness | Two experimental candidates; none operationally approved | Continue descriptive analysis and obtain prospective evidence before operational use |

### Reporting safeguards

November 2026 and Q3 2026 are the latest common eligible monthly and quarterly reporting periods. December and Q4 are incomplete at the provisional cutoff. The measures return blanks for excluded reporting contexts rather than presenting misleading zero values.

Calendar period completeness does not establish outcome completeness. Procurement delay and manufacturing cycle summaries require explicit denominators and usable outcome coverage.

## Advanced analytics and responsible model evaluation

The project includes retrospective evaluation of a procurement delay classification candidate and a manufacturing cycle-duration estimation candidate. Chronological holdouts were previously explored; the results are not prospective or external validation.

### Procurement: recorded late outcome classification

| Test metric | Selected candidate | Training-prior reference |
| :--- | ---: | ---: |
| ROC-AUC | 0.529 | 0.500 |
| Recall | 27.73% | 100.00% |
| Precision | 87.05% | 84.37% |
| Balanced accuracy | 52.73% | 50.00% |
| Brier error | 0.270 | 0.132 |

**Test cohort:** 5,343 orders. The selected policy missed 3,258 of 4,508 recorded late outcomes (72.27%). Although it generated fewer alerts than the alert-all reference, weak discrimination, low recall and poorer probability error prevent operational approval.

### Manufacturing: completed cycle-duration estimation

| Test metric | Selected candidate | Baseline |
| :--- | ---: | ---: |
| Constant predicted duration | 17.00 days | 17.00 days |
| Mean absolute error | 22.14 days | 22.14 days |
| Root mean square error | 34.31 days | 34.31 days |
| Mean signed error (predicted minus observed) | -19.62 days | -19.62 days |
| R² | -0.486 | -0.486 |

**Test cohort:** 2,152 usable completed outcomes. The selected candidate equals the constant baseline and systematically underestimates duration. It provides no demonstrated improvement for scheduling.

The modelling work also examines interpretation, feature availability, censoring, calibration and alert trade-offs. Feature attributions are not causal effects. No verified cost reduction, revenue uplift, financial benefit or operational deployment is claimed.

## Reporting and executive communication

### Power BI dashboard

[Download the corrected Power BI dashboard (.pbix)](06_PowerBI/Enterprise_Business_Health_Intelligence_Dashboard_Corrected.pbix)

Open the downloaded PBIX in Microsoft Power BI Desktop to explore the saved semantic model and interactive report pages. Refreshing the model requires the authorized analytical source files and appropriate local path configuration. No public Power BI Service URL or publication authorization has been established.

### Dashboard pages

| Page | Analytical purpose | Dashboard screenshot |
| :--- | :--- | :--- |
| Executive Overview | High-level historical reporting | [View dashboard](10_Assets/Dashboard_Screenshots/01_Executive_Overview.png) |
| Finance | Financial activity and reporting constraints | [View dashboard](10_Assets/Dashboard_Screenshots/02_Finance.png) |
| Sales and Commercial | Order and customer activity | [View dashboard](10_Assets/Dashboard_Screenshots/03_Sales_and_Commercial.png) |
| Procurement | Purchase orders, delays and recorded late outcomes | [View dashboard](10_Assets/Dashboard_Screenshots/04_Procurement.png) |
| Manufacturing | Work-order activity and completed-cycle evidence | [View dashboard](10_Assets/Dashboard_Screenshots/05_Manufacturing.png) |
| Inventory | Planning observations and availability constraints | [View dashboard](10_Assets/Dashboard_Screenshots/06_Inventory.png) |
| Human Resources | Aggregate regular and overtime hours | [View dashboard](10_Assets/Dashboard_Screenshots/07_Human_Resources.png) |
| Payroll | Reconciliation and restricted temporal coverage | [View dashboard](10_Assets/Dashboard_Screenshots/08_Payroll.png) |
| Service Management | Recorded service activities and hours | [View dashboard](10_Assets/Dashboard_Screenshots/09_Service_Management.png) |
| Enterprise Diagnostics | Data coverage and analytical feasibility | [View dashboard](10_Assets/Dashboard_Screenshots/10_Enterprise_Diagnostics.png) |
| Advanced Analytics | Baseline comparisons and retrospective model findings | [View dashboard](10_Assets/Dashboard_Screenshots/11_Advanced_Analytics.png) |
| Management Recommendations | Evidence-based proposed actions | [View dashboard](10_Assets/Dashboard_Screenshots/12_Management_Recommendations.png) |

Four Excel workbooks, a revised 13-page executive management report, a 14-slide executive presentation and 12 Power BI page captures form the reporting deliverables. The dashboard, report and presentation integrate the technical evidence with practical management recommendations.

### Executive deliverables

- [Excel reporting workbooks](05_Excel/)
- [Final executive report (PDF)](08_Executive_Reports/04_Final_Report/Enterprise_Business_Health_Assessment_Report_61D_Revised.pdf)
- [Editable executive report (DOCX)](08_Executive_Reports/04_Final_Report/Enterprise_Business_Health_Assessment_Report_61D_Revised.docx)
- [Executive presentation (PPTX)](08_Executive_Reports/05_Executive_Presentation/Enterprise_Business_Health_Intelligence_Executive_Presentation.pptx)

**Disclosure status:** These relative links describe the curated private portfolio. The PBIX, screenshots, workbooks and reports have not been independently cleared for public disclosure. Review embedded data, visual content, access permissions and redistribution terms before making the repository public.

## Data quality, validation and governance

The project uses documented controls to check relational integrity, calculation standards, reporting eligibility, semantics and artifact preservation.

| Validation milestone | Documented outcome |
| :--- | :--- |
| Power BI semantic implementation (59B) | 783 controls passed according to the script's run result |
| Dashboard technical closure (60D) | 66 structural/numerical controls and 24 user-attested manual checks passed |
| Dashboard correction and report revision (61D) | 6 model structural and 4 numerical evidence controls matched; seven archive files verified locally |
| Executive presentation (62B) | 14 slide XML files and 14 notes files observed; presentation package SHA-256 fingerprint recorded |
| Portfolio candidate curation (63B) | 330 code/documentation candidates copied with matching SHA-256 fingerprints in the local code review run |

These checks have different scopes and are not additive measures of validation rigor. Some evidence files were reconstructed from supplied DAX outputs; manual checks are user attestations. File hashes establish byte-level integrity of the checked copies, not analytical correctness. The author has not claimed an independent live Power BI rerun of the corrected PBIX through this portfolio review.

The source-code review package is a candidate selection, not a claim that 330 files are individually tested, required or authorized for disclosure.

## Proposed management improvement roadmap

| Priority | Proposed sequence | Decision requirement |
| :--- | :--- | :--- |
| 1 | Investigate procurement delivery reliability and manufacturing cycle evidence | Reconcile initial commitments, open orders and comparable completion cohorts |
| 2 | Improve finance, payroll and inventory definitions | Validate ledger and currency treatment, pay-period dates and realized stock movements |
| 3 | Strengthen sales, HR and service reporting | Confirm appropriate aggregate indicators and privacy-aware reporting definitions |

A proposed 90-day roadmap would begin with owner and metric definition confirmation, continue with reconciliations and comparative cohort reporting, and end with a decision on whether new prospective model evaluation is justified. The schedule is indicative and subject to management approval.

## Repository structure

The directory layout is deliberately curated rather than mirroring the full local development and archive environment.

```text
Enterprise-Business-Health-Intelligence/
├── README.md
├── .gitignore
├── requirements.txt
├── 01_Project_Overview/
├── 02_Data_Documentation/
├── 03_Python/
├── 04_SQL/
├── 05_Excel/
├── 06_PowerBI/
├── 07_Machine_Learning/
├── 08_Executive_Reports/
├── 09_Documentation/
└── 10_Assets/
```

This is the curated private portfolio layout. The full original development workspace is retained separately. Raw and processed datasets, database snapshots, virtual environments, duplicate archives and serialized model candidates are intentionally not part of the selected portfolio. The included reporting artifacts may contain embedded data and require a disclosure review.

| Directory | Contents |
| :--- | :--- |
| [01_Project_Overview](01_Project_Overview/) | Project scope and overview |
| [02_Data_Documentation](02_Data_Documentation/) | Data quality, key and relationship validation, and nine [ER diagrams](02_Data_Documentation/ERD/) |
| [03_Python](03_Python/) | Data inspection, cleaning and relationship validation scripts |
| [04_SQL](04_SQL/) | Schema definitions, ETL, analytical views and technical validation |
| [05_Excel](05_Excel/) | Four Excel reporting and handover workbooks |
| [06_PowerBI](06_PowerBI/) | Corrected dashboard, [semantic model scripts](06_PowerBI/01_Semantic_Model/Implementation_Scripts/), [Power Query](06_PowerBI/01_Semantic_Model/PowerQuery/), [DAX measure inventory](06_PowerBI/02_DAX_Measures/) and [validation evidence](06_PowerBI/05_Validation/) |
| [07_Machine_Learning](07_Machine_Learning/) | Selected analytical, model evaluation, interpretability and governance results |
| [08_Executive_Reports](08_Executive_Reports/) | Final executive report and presentation |
| [09_Documentation](09_Documentation/) | Analytical standards, metric definitions and technical certification documents |
| [10_Assets](10_Assets/) | [Twelve dashboard screenshots](10_Assets/Dashboard_Screenshots/) |

## Reproducibility and data access

The source used for this case study is the **Charles River Home Furnishings educational enterprise dataset**. Its ownership, redistribution terms and permitted disclosure scope must be confirmed before distributing its contents or derived artifacts.

The original local project is retained separately. A static import scan of 226 Python scripts identified nine external package candidates with no parsing errors. [requirements.txt](requirements.txt) lists these dependencies without pinning versions because the original virtual environment could not be recovered. Compatibility, dynamic dependencies and exact environment reproducibility have not been independently verified.

### Reproduction requirements

1. Obtain authorized access to the original source dataset.
2. Configure an appropriate Python environment and review the listed dependencies before installing packages.
3. Review the original script numbering, prerequisites and authorization flags in [03_Python](03_Python/) and [04_SQL/ETL](04_SQL/ETL/); configure local paths and database locations.
4. Rebuild the schema, data ingestion and analytical views using the applicable implementation sequence and validation controls.
5. Prepare the governed reporting extracts and Power Query definitions before refreshing the Power BI model.

This repository documents selected code, outputs and governance evidence rather than a self-contained executable reproduction package. The restricted source dependency and omitted intermediate datasets prevent a full standalone reconstruction.

Public release is conditional on the disclosure review establishing permission for the selected source code, embedded report data, visualizations, documentation and derived results. No repository-wide open-source or data license is asserted at this stage.

## Key professional competencies

- Translating enterprise business questions into governed analytical definitions.
- Relational data modelling, SQL implementation, ETL and data quality assessment.
- Departmental reporting and development of executive Excel and Power BI solutions.
- Designing explicit DAX measures with period and filter-context safeguards.
- Evaluating predictive candidates against meaningful baselines and communicating negative results honestly.
- Identifying evidence limitations, separating descriptive reporting from operational decision support, and documenting management actions.
- Preserving reproducible technical evidence through integrity manifests and staged closure reviews.

## Author

**Cheki Wangchuk**  
Business analytics researcher and analyst | M.S. in Business Analytics

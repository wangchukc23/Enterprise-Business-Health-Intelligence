# Data Documentation

## Dataset Overview

The project uses the Charles River Home Furnishings enterprise dataset
to support an integrated assessment of business performance across
eight departments.

| Dataset characteristic | Value |
|---|---:|
| Business tables | 82 |
| Business records | 2,270,230 |
| Business columns | 922 |
| Valid primary key candidates | 82 |
| Foreign key relationship candidates assessed | 201 |
| Fully matched relationship candidates | 165 |
| Partially matched relationship candidates | 36 |

## Data Assessment

The data engineering process included:

- Source data profiling
- Primary key validation
- Foreign key relationship assessment
- Missing value and duplicate identification
- Data type standardization
- Database integrity verification
- Analytical eligibility and temporal coverage assessment
- Data governance and reporting restrictions

Relationship candidates were assessed structurally. Matching keys alone
do not establish an approved business relationship.

## Data Availability

Raw transaction-level datasets and complete database snapshots are
not distributed through this repository. Selected structural
documentation and reviewed validation evidence are included to
demonstrate the analytical methodology while respecting data
redistribution and governance requirements.

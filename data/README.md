# data/

Working data for FAERS case screening. **Nothing in `raw/` or `processed/` is committed** — see the
repo `.gitignore`.

## raw/

Place the original FAERS Quarterly Data Extract files here, one folder per quarter, e.g.:

```
raw/
└── 2024Q2/
    ├── DEMO24Q2.txt
    ├── DRUG24Q2.txt
    ├── REAC24Q2.txt
    ├── OUTC24Q2.txt
    ├── RPSR24Q2.txt
    ├── THER24Q2.txt
    └── INDI24Q2.txt
```

Download from the FAERS Quarterly Data Extract Files page:
<https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html>

## processed/

Cleaned, filtered, and de-duplicated working sets produced by the screening pipeline.
Treat everything here as regenerable output — do not hand-edit.

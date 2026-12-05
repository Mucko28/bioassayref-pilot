# eco-002: dietary risk from contaminants in fish

**Data.** Synthetic. Four contaminant concentrations in mg/kg wet weight, with the oral
reference dose (RfD) and, for one contaminant, the cancer slope factor (CSF) supplied as
inputs. The RfD and CSF values are part of the test input, not a toxicological
recommendation. Released under CC0.

**Method, fully specified.**

- Estimated daily intake: `EDI_i = C_i * IR / BW` (mg per kg body weight per day)
- Target hazard quotient: `THQ_i = EDI_i / RfD_i`
- Hazard index: `HI = THQ_1 + THQ_2 + ... + THQ_n`
- Cancer risk, daily lifetime exposure: `CR_i = EDI_i * CSF_i`, only where a CSF is given

`IR` is the ingestion rate in kg/day and `BW` the body weight in kg. No exposure-frequency,
exposure-duration or averaging-time terms are applied: exposure is daily and lifelong.

**Source of the expected values.** Closed-form formulas, computed by
`reference/compute_reference.py` with exact rational arithmetic and, independently, with
ordinary floating point.

**Tolerance.** Relative 1e-9 on every value.

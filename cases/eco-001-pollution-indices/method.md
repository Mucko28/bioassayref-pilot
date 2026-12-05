# eco-001: pollution indices for one sediment sample

**Data.** Synthetic. Five element concentrations in one sample and five background
concentrations, all in mg/kg dry weight. Released under CC0.

**Method, fully specified.**

- Contamination factor: `CF_i = C_i / B_i`
- Geoaccumulation index (Müller 1969): `Igeo_i = log2( C_i / (1.5 * B_i) )`
- Pollution Load Index (Tomlinson et al. 1980): `PLI = (CF_1 * CF_2 * ... * CF_n)^(1/n)`

`C_i` is the sample concentration and `B_i` the background concentration of element `i`.
The logarithm is base 2 and the factor 1.5 is applied to the background.

**Source of the expected values.** Closed-form formulas (highest tier of the reference
hierarchy), computed by `reference/compute_reference.py` in two independent ways that
must agree: exact rational / 50-digit decimal arithmetic and ordinary floating point.

**Tolerance.** Relative 1e-9 on every value: the calculation is direct arithmetic, so a
correct tool can differ only by floating-point rounding.

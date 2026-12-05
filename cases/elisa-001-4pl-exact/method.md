# elisa-001: four-parameter logistic curve with a known exact answer

**Data.** Synthetic and noise-free. Ten standards in a two-fold dilution series from
1.5625 to 800 (concentration units), with signals generated from a four-parameter
logistic (4PL) curve and written with 16 significant digits. Four sample signals are
back-calculated. Released under CC0.

**Method, fully specified.**

- Model: `y = L + (U - L) / (1 + (EC50 / x)^h)` with lower asymptote `L`, upper asymptote
  `U`, mid-point `EC50` and Hill slope `h > 0` for a curve that rises with concentration.
- Fit: least squares on the signals. Because the data lie exactly on a 4PL curve, the
  residual sum of squares at the generating parameters is zero, so every correct
  least-squares fit, weighted or not, must return those parameters.
- Tools write the 4PL in different but equivalent forms (for example with the two
  asymptotes swapped and the sign of the slope reversed). The case therefore compares
  quantities that do not depend on the form: the lower and upper asymptote, EC50 and the
  absolute value of the Hill slope.
- Back-calculation: `x = EC50 * ( (y - L) / (U - y) )^(1/h)` for `L < y < U`.
- A signal at or above the upper asymptote has no solution. The tool must not return a
  number for it.

**Generating parameters.** `L = 0.05`, `U = 2.5`, `EC50 = 50`, `h = 1.2`.

**Source of the expected values.** Exact by construction for the curve parameters;
closed-form inverse for the back-calculated concentrations
(`reference/compute_reference.py`).

**Tolerance.** Relative 1e-4 on curve parameters and back-calculated concentrations, to
allow for the stopping rule of an iterative fit.

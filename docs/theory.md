# Theory companion

Self-contained reading guide for the whole project. Goal: you can derive and
explain every formula used in the code. Notation: spot `S`, strike `K`,
maturity `T`, rate `r`, dividend yield `q`, volatility `σ`, `N(·)` standard
normal CDF, `φ_N` its density. All formulas are standard; checked bibliographic
references are listed in the report (see section 11 below).

---

## 1. Stochastic calculus

**Brownian motion.** `W` is a Brownian motion if `W_0=0`, increments
`W_t − W_s ~ N(0, t−s)` are independent of the past, and paths are continuous.
Paths are nowhere differentiable, so `dW` is not a normal derivative.

**Quadratic variation.** For a partition of `[0,t]` with mesh → 0,
`Σ (ΔW)² → t`. We write `(dW)² = dt`, `dt·dW = 0`, `(dt)² = 0`. Smooth
functions have zero quadratic variation; Brownian motion does not. This is why
ordinary calculus fails and an extra term appears.

**Itô integral.** `∫ H dW` is the limit of `Σ H_{t_i}(W_{t_{i+1}} − W_{t_i})`,
with `H` evaluated at the *left* endpoint (information available at `t_i`; in
finance: you decide the position before the price moves). It is a martingale
(if `H` is square-integrable), with `E[∫H dW]=0` and `E[(∫H dW)²]=E∫H² dt`
(Itô isometry).

**Itô's lemma.** If `dX = μ dt + σ dW` and `f(t,x)` is smooth,
```
df = (f_t + μ f_x + ½ σ² f_xx) dt + σ f_x dW.
```
Derivation: Taylor-expand to second order and use `(dW)²=dt`. The `½σ²f_xx`
term is the price of non-smoothness.

**Geometric Brownian motion (GBM).** `dS = μ S dt + σ S dW`. Apply Itô to
`ln S`: `d ln S = (μ − σ²/2)dt + σ dW`, so
`S_t = S_0 exp((μ − σ²/2)t + σ W_t)`: lognormal, always positive. The
`−σ²/2` makes `E[S_t]=S_0 e^{μt}`, since `E[e^{σW_t}]=e^{σ²t/2}`.

## 2. No-arbitrage pricing

**Self-financing portfolio.** Hold `Δ_t` shares and a bank account `B_t=e^{rt}`.
Value `Π = Δ S + β B`, self-financing means `dΠ = Δ dS + Δ q S dt + β r B dt`
(gain from price, dividends and interest only; no money added or removed).

**Black–Scholes PDE.** Let `V(t,S)` be the option price. By Itô,
`dV = (V_t + μ S V_S + ½σ²S²V_SS)dt + σ S V_S dW`. Build
`Π = V − Δ S` with `Δ=V_S`: the `dW` terms cancel, the portfolio is locally
riskless, so it must earn `r` (otherwise arbitrage). Result:
```
V_t + (r−q) S V_S + ½ σ² S² V_SS − r V = 0,   V(T,S) = payoff(S).
```
Note `μ` disappeared: the price does not depend on the real-world drift.
This is the central insight. The `V_t` and `½σ²S²V_SS` terms are the same
trade-off that appears in hedging error (section 5): **theta pays for gamma**.

**Feynman–Kac / risk-neutral pricing.** The solution of the PDE is
`V(t,S) = e^{−r(T−t)} E^Q[payoff(S_T) | S_t=S]`, where under `Q`,
`dS = (r−q) S dt + σ S dW^Q`. Under `Q` the discounted asset (with dividends
reinvested) is a martingale.

**Girsanov (idea).** Changing the drift of a Brownian motion is a change of
probability measure: `W^Q_t = W_t + ∫λ ds` with `λ=(μ−r+q)/σ` (market price of
risk) is a Brownian motion under `Q` with density
`dQ/dP = exp(−∫λ dW − ½∫λ² ds)`. Prices use `Q`; real-world statistics
(P&L of a hedger, realised volatility) use `P`. In the synthetic experiments,
the simulated world is `P`; we set `μ` explicitly.

## 3. Black–Scholes formula

Under `Q`, `ln S_T ~ N(ln S_0 + (r−q−σ²/2)T, σ²T)`. Then
`C = e^{−rT} E[(S_T−K)^+] = e^{−rT}(E[S_T 1_{S_T>K}] − K Q(S_T>K))`.
- `Q(S_T>K) = N(d2)`.
- `E[S_T 1_{S_T>K}] = S_0 e^{(r−q)T} N(d1)` (change of numeraire: use the
  stock as numeraire; `d1 = d2 + σ√T`).
```
d1 = [ln(S/K) + (r−q+σ²/2)T] / (σ√T),   d2 = d1 − σ√T
C = S e^{−qT} N(d1) − K e^{−rT} N(d2)
P = K e^{−rT} N(−d2) − S e^{−qT} N(−d1)
```
**Put–call parity:** `C − P = S e^{−qT} − K e^{−rT}` (model-free, from
`(S−K)^+ − (K−S)^+ = S−K`). It is one of our tests.

**Greeks** (call; put differs where noted):
| Greek | Definition | Formula |
|---|---|---|
| Delta | `∂V/∂S` | `e^{−qT}N(d1)`; put: `−e^{−qT}N(−d1)` |
| Gamma | `∂²V/∂S²` | `e^{−qT}φ_N(d1)/(Sσ√T)` (same for put) |
| Vega | `∂V/∂σ` | `S e^{−qT}φ_N(d1)√T` (same for put) |
| Theta | `∂V/∂t` | from the PDE: `Θ = rV − (r−q)SΔ − ½σ²S²Γ` |
| Rho | `∂V/∂r` | `K T e^{−rT}N(d2)` |
Check: Gamma and Vega are linked by `Vega = S²σT Γ`.

**Assumptions and limitations:** constant `σ`, `r`; continuous trading; no
transaction costs; lognormal returns (no jumps, no fat tails, no volatility
clustering); no arbitrage. In real markets implied volatility varies with
strike and maturity (the *smile/skew*), which already contradicts the model.

## 4. Implied volatility and the surface

Because `Vega>0`, `σ ↦ BS(σ)` is strictly increasing, so for a price inside the
no-arbitrage bounds there is a unique `σ_imp`. Solve by Newton (uses Vega) or a
bracketing method (Brent) which is more robust. It is a *quoting convention*,
not a forecast. The surface `σ_imp(K,T)` is not flat: equity indices show a
**skew** (low strikes have higher vol), reflecting negative spot–vol
correlation and crash risk. **A surface parameterisation (e.g. SVI) is not a
pricing model**; it interpolates prices but implies no dynamics, so it cannot
be used to hedge without an extra assumption on how the surface moves
("sticky strike" vs "sticky delta").

## 5. Discrete hedging error (the central object)

Short one option, hedge with `Δ_i = V_S(t_i,S_{t_i})` at dates
`t_i = iΔt`, `Δt=T/N`. Discounted hedging P&L of the seller:
```
P&L = e^{−rT}·(terminal value of the hedge portfolio) − e^{−rT}·payoff(S_T)
```
where the hedge portfolio starts with the option premium received.
**Case A: hedge with the true `σ`.** Between rebalances, the option changes by
Itô, the delta position by `Δ_i ΔS`; the local mismatch is
`½ Γ S² ((ΔW)² − σ²Δt)` (Taylor second-order term minus what theta already
paid for). With `ΔW=√Δt Z`:
```
local error = ½ Γ S² σ² Δt (Z² − 1).
```
`E[Z²−1]=0`, `Var(Z²−1)=2`, so each term has std `~Δt` and the terms are
uncorrelated (martingale differences). Hence
```
Var(P&L) ≈ ½ Σ E[(e^{−rt_i} Γ S² σ² Δt)²] ∝ N·Δt² = T²/N,  std ∝ 1/√N.
```
Halving the error needs 4x more rebalances. Error is **zero-mean** only
because `σ` is the true volatility.

**Case B: hedge with the wrong volatility `σ̂`** (option priced and hedged at
`σ̂`, true realised vol `σ`). In the continuous limit (El Karoui, Jeanblanc,
Shreve):
```
P&L_seller = ∫_0^T e^{−rt} ½ Γ̂(t,S_t) S_t² (σ̂² − σ²_t) dt.
```
Since `Γ̂>0` for a vanilla, the seller profits in expectation if `σ̂ > σ`, loses
otherwise, **and this bias does not vanish as `N→∞`**. The profit is
concentrated where gamma is large (near the strike, near expiry): path
dependence of the P&L even with a European payoff. Rebalancing more often
therefore cannot remove a volatility misspecification; how large it is relative
to the discretisation error depends on the case.

**Transaction costs.** With proportional cost `c` per unit of traded notional,
cost at date `i` is `c·|Δ_i − Δ_{i−1}|·S_{t_i}`. Hedging more often lowers
variance (`~1/√N`) but raises costs (`turnover` grows like `√N` for the
mean absolute delta change). Expect a trade-off and an optimal frequency (examined
as an exploratory analysis in the report).

## 6. Heston model

Under the risk-neutral measure:
```
dS = (r−q) S dt + √v S dW¹
dv = κ(θ − v) dt + ξ √v dW²,     d⟨W¹,W²⟩ = ρ dt
```
`v` is the *variance*, `v_0` its start, `κ` mean-reversion speed, `θ` long-run
variance, `ξ` vol-of-vol, `ρ` spot–vol correlation (negative ⇒ skew).
- `v` is a CIR process: nonnegative, and strictly positive if the **Feller
  condition** `2κθ ≥ ξ²` holds. Equity-fit parameters often violate it, so
  simulations must handle `v` hitting 0.
- The market is **incomplete** (two sources of risk, one traded asset): options
  cannot be replicated by the stock alone, so there is no unique price and no
  perfect delta hedge; vega risk remains. This is exactly why delta-vega
  hedging exists.

**Characteristic function.** `φ(u)=E^Q[e^{iu ln S_T}]` is known in closed form
(affine model). Stable ("Little Trap") formulation, with `i²=−1`:
```
d = sqrt((κ − iρξu)² + ξ²(iu + u²))
g = (κ − iρξu − d) / (κ − iρξu + d)
C(u,T) = (κθ/ξ²) [ (κ − iρξu − d) T − 2 ln((1 − g e^{−dT})/(1 − g)) ]
D(u,T) = ((κ − iρξu − d)/ξ²) · (1 − e^{−dT}) / (1 − g e^{−dT})
φ(u) = exp( iu(ln S_0 + (r−q)T) + C + D v_0 )
```
Using `e^{−dT}` (not `e^{+dT}`) keeps the complex logarithm continuous across
the integration range; the original Heston form has branch-cut jumps for long
maturities.

**Pricing by Fourier inversion (Gil-Pelaez).** With `k=ln K`:
```
C = S e^{−qT} P1 − K e^{−rT} P2
P2 = ½ + (1/π) ∫_0^∞ Re[ e^{−iuk} φ(u) / (iu) ] du
P1 = ½ + (1/π) ∫_0^∞ Re[ e^{−iuk} φ(u−i) / (iu φ(−i)) ] du
```
`P2` is the risk-neutral probability of finishing in the money, `P1` the same
under the stock-numeraire measure. Numerics: truncate the integral at a large
`U` (check convergence in `U`), use adaptive quadrature or Gauss–Legendre; the
integrand is oscillatory and decays, but slowly for short maturities.

**Greeks.** Delta `= e^{−qT} P1`. The code obtains `V_v` by analytic
differentiation of the integrand; finite differences are used to test both.

**Validation checks (physical reasoning, not just "it runs"):**
1. `ξ → 0`, `v_0=θ`: Heston `→` Black–Scholes with `σ=√v_0`.
2. Put–call parity (`P2`, `P1` formulas).
3. Monte Carlo price within standard error of the Fourier price.
4. Prices decrease in `K` (tested); no-arbitrage bounds (no explicit test).

## 7. Simulating Heston

**Euler with full truncation:** `v⁺=max(v,0)`,
`v_{i+1} = v_i + κ(θ − v_i⁺)Δt + ξ√(v_i⁺ Δt) Z²`,
`ln S_{i+1} = ln S_i + (μ − q − v_i⁺/2)Δt + √(v_i⁺ Δt) Z¹`, with
`Z¹, Z²` correlated normals (`Z² = ρ Z¹ + √(1−ρ²) Z⊥`). Simple, but has
discretisation bias when Feller fails; reduce with small steps. **Andersen's QE
scheme** is more accurate for coarse steps (moment-matching with a
quadratic/exponential switch). The *simulation grid is finer than the hedging
grid* so the true path is approximately continuous.
Use fixed seeds, antithetic variates, **common random numbers** across
strategies (same paths for each hedger) so that differences are paired.

## 8. Hedging experiment

For each simulated path under `P` (drift `μ`; keep it explicit):
1. Sell one call at `t=0` at the true model price (the same premium for every
   strategy).
2. At each rebalance date, compute the strategy's delta, trade, pay costs.
3. At `T`, settle the payoff, compute **discounted** P&L.

**Strategies:** (a) BS delta at the implied vol of the premium at `t=0`, held fixed;
(b) Heston delta with the true parameters; (c) Heston delta with perturbed
parameters (misspecification); (d) minimum-variance delta; (e) delta-vega.

**Minimum-variance delta.** Choose `Δ` to minimise the variance of
`dV − Δ dS` over `dt`. Spot and variance move together
(`cov(dS,dv)=ρξ v S dt`), so
```
Δ_MV = V_S + (ρ ξ / S) V_v.
```
(`V_v` is the sensitivity to variance.) For `ρ<0` and a call, `V_v>0`, so
`Δ_MV < V_S`. It hedges part of the vol move through the stock.

**Delta-vega hedge.** Add a second option `O` with `Δ_O, ν_O` (vega-like
sensitivities `V_v`). Solve the 2x2 system: `ν_V − h ν_O = 0` gives
`h = ν_V/ν_O`, and `Δ = Δ_V − h Δ_O`. It neutralises first-order exposure to
both risk factors, but needs a second option and pays costs on trading it. Its
total cost can be higher or lower than a stock-only hedge, because the stock
position changes too.

**Metrics.** Let `E_j` be the discounted hedging error on path `j`, `V_0` the
initial premium, no costs:
```
primary: RMSE/V_0 = sqrt( (1/M) Σ_j E_j² ) / V_0   (= sqrt(bias² + std²)/V_0)
ES95 = mean of the worst 5% of P&L (loss tail)
```
Secondary: ES95, results **with** costs, turnover `Σ|ΔΔ|`, mean, std.
Range restriction: moneyness `K/S_0 ∈ [0.9, 1.1]`, maturities `{1,3,6}` months
(far OTM premiums are tiny, the ratio explodes). The primary metric, the range
and the hypotheses H1, H3, H4 and H5 were written **before the confirmatory runs**
(self-reported, see `preregistration.md`); H2 came from a pilot and is
exploratory, as is any extra analysis.

**Statistics.** Monte Carlo standard error `std(E)/√M`; bootstrap confidence
intervals for *paired* differences in the primary metric between strategies on
common paths (ES95 is reported without intervals). A difference is only
meaningful relative to its standard error. Do not claim general superiority from
one parameter set. The experiments vary `ρ`, `ξ`, `κ`, `N` and the cost level,
but not `v_0`.

## 9. Calibration

Find parameters `p=(v_0,κ,θ,ξ,ρ)` minimising `Σ w_i (model_i(p) − market_i)²`.
- *Price space* overweights expensive (ITM/long) options; *implied-vol space*
  weights uniformly but needs an extra root-find per evaluation. Vega-weighted
  price errors are a first-order approximation to IV errors.
- Constraints: `v_0,κ,θ,ξ>0`, `|ρ|<1`; Feller optional.
- The objective is non-convex: use multiple starts, bounded optimiser
  (`scipy.optimize.least_squares`), diagnostics (status, residuals, parameter
  spread across starts).
- **Identifiability:** different parameter sets can give almost the same
  surface (e.g. `κ`, `θ`, `ξ` trade off), so a close fit need not give stable
  parameters or hedge ratios. The motivating idea of the project is that **fit
  quality is evidence about prices on today's surface, not about dynamics.**
  Parameter stability across dates was not studied.
- The experiment fits Heston to a surface generated by a different "truth"
  (Bates, section 10b) and then hedges in that world. Limitation: the calibrated
  strategies receive the true model's variance state, not one estimated with the
  calibrated model.

## 10. Validation checklist (executing without errors is not evidence)

Covered by `tests/`:
- BS: parity, a reference value, Greeks vs finite differences, implied-vol
  round trip.
- Heston and Bates: limit to BS, zero jump intensity reproduces Heston, Fourier
  vs Monte Carlo, comparison with adaptive quadrature, truncation of the
  integration limit.
- Hedging loop: in a near-BS world the error falls like `1/√N` (**this slope is a
  test of the whole pipeline**); costs are accounted for exactly.

Not covered by a test: BS limits (`σ→0`, `T→0`, deep ITM/OTM), BS against Monte
Carlo, a zero-volatility hedging world.

## 10b. Jumps (Bates model) and calibration

**Bates model.** Heston dynamics plus compensated log-normal jumps in the price:
`dS/S = (r - q - lambda*kappa_J) dt + sqrt(v) dW1 + (e^J - 1) dN`, with `N` a Poisson process of intensity `lambda`,
`J ~ N(m, delta^2)` and `kappa_J = E[e^J - 1] = exp(m + delta^2/2) - 1`. The compensator keeps the discounted price a
martingale. Because the jump part is independent of `v`, the characteristic function of `ln(S_T/K)` is the Heston one
times
```
J(u) = exp( lambda * tau * ( exp(i u m - delta^2 u^2 / 2) - 1 - i u kappa_J ) ),
```
and the same Gil-Pelaez formulas apply with `phi(u)` replaced by `phi(u) J(u)` and `phi(u - i)/phi(-i)` by
`phi(u - i) J(u - i) / phi(-i)`; `J(-i) = 1` by construction of the compensator, so the share measure needs no extra
normalisation. `dV/dv` is unaffected by the jump factor.

**Why plain Heston cannot fit it perfectly.** Heston has continuous paths: it mimics a jump smile (steep short-maturity
skew) only with a very large vol-of-vol and fast mean reversion, so the calibrated parameters differ strongly from
the diffusive part of the true model, even if the fitted implied volatilities are close.

**Calibration objective.** Minimise `sum_i ((C_model_i - C_mkt_i) / vega_mkt_i)^2`, where `vega_mkt_i` is the
Black-Scholes vega at the market implied volatility: to first order this is the implied-volatility error without
inverting the model price at every optimiser step. Fit quality is then reported in implied-volatility points.

**Delta hedging cannot remove jump risk.** A jump in the price over `dt` is not small, so the second-order Taylor
argument of section 5 does not apply: even the true model's delta leaves a residual of order one per jump.

## 11. References
See the reference list in [`report.md`](report.md), section 14.

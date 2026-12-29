"""Discrete hedging of a short European call (docs/theory.md, sections 5 and 8).

The seller receives `premium` at t=0 and rebalances at N equally spaced dates.
Everything is vectorised over paths. P&L is discounted to t=0.
"""

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from pfih.models import black_scholes as bs
from pfih.models import heston as hs


class Strategy(Protocol):
    def decide(self, spot: np.ndarray, v: np.ndarray, tau: float
               ) -> tuple[np.ndarray, np.ndarray | None]:
        """Return (stock units, units of the second hedging option or None)."""

    def option2_price(self, spot: np.ndarray, v: np.ndarray, tau_target: float
                      ) -> np.ndarray | None:
        """Value of the second hedging option when the target has `tau_target` left."""


@dataclass
class BSDelta:
    """Black-Scholes delta at a fixed volatility `sigma_hat`."""
    strike: float
    rate: float
    div_yield: float
    sigma_hat: float

    def decide(self, spot, v, tau):
        return bs.delta(spot, self.strike, tau, self.rate, self.div_yield, self.sigma_hat), None

    def option2_price(self, spot, v, tau_target):
        return None


@dataclass
class HestonDelta:
    """Heston delta computed with `params` (true or perturbed)."""
    strike: float
    rate: float
    div_yield: float
    params: hs.HestonParams

    def decide(self, spot, v, tau):
        return hs.delta(spot, self.strike, tau, self.rate, self.div_yield, v, self.params), None

    def option2_price(self, spot, v, tau_target):
        return None


@dataclass
class MinVarianceDelta:
    """Delta + (rho * xi / S) * dV/dv: minimises the variance of dV - Delta dS."""
    strike: float
    rate: float
    div_yield: float
    params: hs.HestonParams

    def decide(self, spot, v, tau):
        p = self.params
        d, vv = hs.delta_and_variance_sensitivity(
            spot, self.strike, tau, self.rate, self.div_yield, v, p)
        return d + p.rho * p.xi / spot * vv, None

    def option2_price(self, spot, v, tau_target):
        return None


@dataclass
class DeltaVega:
    """Neutralise delta and variance exposure using a second call of longer maturity.

    The second option has strike `strike2` and expires `extra_maturity` after the
    target. At the end of the hedge it is closed at its Heston value.
    """
    strike: float
    strike2: float
    extra_maturity: float
    rate: float
    div_yield: float
    params: hs.HestonParams
    # market valuation of the second option (defaults to the hedger's own model); used when
    # the true world differs from the model the hedger believes in (calibration experiment)
    value_params: hs.HestonParams | None = None
    value_jumps: hs.JumpParams | None = None

    def decide(self, spot, v, tau):
        p, t2 = self.params, tau + self.extra_maturity
        d1, v1 = hs.delta_and_variance_sensitivity(
            spot, self.strike, tau, self.rate, self.div_yield, v, p)
        d2, v2 = hs.delta_and_variance_sensitivity(
            spot, self.strike2, t2, self.rate, self.div_yield, v, p)
        h = v1 / v2
        return d1 - h * d2, h

    def option2_price(self, spot, v, tau_target):
        return hs.price(spot, self.strike2, tau_target + self.extra_maturity,
                        self.rate, self.div_yield, v, self.value_params or self.params,
                        jumps=self.value_jumps)


@dataclass
class BatesDelta:
    """Delta of the true Bates (Heston + jumps) model: an oracle that knows the jump process."""
    strike: float
    rate: float
    div_yield: float
    params: hs.HestonParams
    jumps: hs.JumpParams

    def decide(self, spot, v, tau):
        return hs.delta(spot, self.strike, tau, self.rate, self.div_yield, v, self.params,
                        jumps=self.jumps), None

    def option2_price(self, spot, v, tau_target):
        return None


@dataclass
class HedgeResult:
    pnl: np.ndarray        # discounted P&L of the seller, per path
    costs: np.ndarray      # discounted total transaction costs, per path
    turnover: np.ndarray   # sum of |trades| in stock units, per path
    # present-value notionals traded, so any cost level can be applied afterwards:
    # cost_pv(c_stock, c_option) = c_stock * (stock_notional_pv + closeout_stock_pv)
    #                            + c_option * (option_notional_pv + closeout_option_pv)
    stock_notional_pv: np.ndarray | None = None
    option_notional_pv: np.ndarray | None = None
    closeout_stock_pv: np.ndarray | None = None
    closeout_option_pv: np.ndarray | None = None


def hedge_pnl(spot_paths: np.ndarray, var_paths: np.ndarray, strike: float,
              maturity: float, rate: float, div_yield: float, premium: float,
              strategy: Strategy, n_rebalances: int, cost_rate: float = 0.0
              ) -> HedgeResult:
    """Run the hedge on pre-simulated paths and return the discounted P&L.

    `n_rebalances` hedging dates t_i = i T / N, i = 0..N-1 (no trade at T). The
    seller keeps the premium in a bank account, holds the strategy's positions,
    and pays `cost_rate` times the notional traded in each instrument.
    """
    n_paths, n_cols = spot_paths.shape
    n_steps = n_cols - 1
    if n_steps % n_rebalances:
        raise ValueError("n_rebalances must divide the simulation grid")
    stride = n_steps // n_rebalances
    dt_h = maturity / n_rebalances
    grow = np.exp(rate * dt_h)

    cash = np.full(n_paths, premium, dtype=float)
    stock = np.zeros(n_paths)
    opt2 = np.zeros(n_paths)
    cost_pv = np.zeros(n_paths)
    turnover = np.zeros(n_paths)
    stock_not, opt_not = np.zeros(n_paths), np.zeros(n_paths)
    s_prev = spot_paths[:, 0]

    for i in range(n_rebalances):
        s = spot_paths[:, i * stride]
        v = var_paths[:, i * stride]
        tau = maturity - i * dt_h
        if i > 0:
            cash = cash * grow + stock * s_prev * div_yield * dt_h  # interest, dividends
        new_stock, new_opt2 = strategy.decide(s, v, tau)
        trade_value = (new_stock - stock) * s
        trade_cost = cost_rate * np.abs(trade_value)
        cash -= trade_value
        turnover += np.abs(new_stock - stock)
        stock_not += np.abs(trade_value) * np.exp(-rate * i * dt_h)
        if new_opt2 is not None:
            px = strategy.option2_price(s, v, tau)
            o_trade = (new_opt2 - opt2) * px
            cash -= o_trade
            opt_not += np.abs(o_trade) * np.exp(-rate * i * dt_h)
            trade_cost = trade_cost + cost_rate * np.abs(o_trade)
            opt2 = new_opt2
        cash -= trade_cost
        cost_pv += trade_cost * np.exp(-rate * i * dt_h)
        stock = new_stock
        s_prev = s

    s_t, v_t = spot_paths[:, -1], var_paths[:, -1]
    cash = cash * grow + stock * s_prev * div_yield * dt_h
    value = cash + stock * s_t
    close_opt = np.zeros(n_paths)
    if np.any(opt2 != 0.0):
        opt_px = strategy.option2_price(s_t, v_t, 0.0)
        value = value + opt2 * opt_px
        close_opt = np.abs(opt2 * opt_px) * np.exp(-rate * maturity)
    pnl = np.exp(-rate * maturity) * (value - np.maximum(s_t - strike, 0.0))
    return HedgeResult(pnl=pnl, costs=cost_pv, turnover=turnover, stock_notional_pv=stock_not,
                       option_notional_pv=opt_not,
                       closeout_stock_pv=np.abs(stock * s_t) * np.exp(-rate * maturity),
                       closeout_option_pv=close_opt)

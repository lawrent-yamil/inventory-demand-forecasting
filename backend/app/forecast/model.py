"""Weekly demand forecasting with Scikit-Learn.

The model is a Ridge regression trained per product on weekly units sold. Each
week is described by:

- trend: number of weeks since the start of the history (captures growth),
- season_sin / season_cos: position of the week in the year on a circle, so the
  model can learn a yearly cycle and week 52 is next to week 1,
- lag_1, lag_2: units sold one and two weeks before (recent level),
- rolling_4: average of the previous four weeks (smoothed level).

Future weeks are predicted one at a time and each prediction is used as the lag
for the next one (recursive forecasting).

The model is evaluated with a backtest: it is trained without the last weeks of
history, asked to predict them and compared with what really happened. The same
is done for a naive baseline (average of the last four weeks) so the model has
to prove it is better than the simple rule.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["trend", "season_sin", "season_cos", "lag_1", "lag_2", "rolling_4"]
MAX_LAG = 4
MIN_TRAINING_WEEKS = 26
BACKTEST_WEEKS = 12
Z_80 = 1.2816  # z-score of an 80% two-sided interval


@dataclass
class ForecastPoint:
    week_start: pd.Timestamp
    units: float
    lower: float
    upper: float


@dataclass
class BacktestWeek:
    week_start: pd.Timestamp
    actual: float
    predicted: float
    baseline: float


@dataclass
class Backtest:
    weeks: int
    model_mae: float
    baseline_mae: float
    model_wape: float
    baseline_wape: float
    points: list[BacktestWeek]


@dataclass
class ForecastResult:
    points: list[ForecastPoint]
    residual_std: float
    backtest: Backtest | None
    method: str


def _season(index: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    weeks = np.array([d.isocalendar()[1] for d in index], dtype=float)
    angle = 2 * np.pi * weeks / 52.18
    return np.sin(angle), np.cos(angle)


def build_features(weekly: pd.Series) -> pd.DataFrame:
    """Feature table for weeks with full lag history. `weekly` is indexed by week start."""
    df = pd.DataFrame({"units": weekly.astype(float)})
    df["trend"] = np.arange(len(df), dtype=float)
    df["season_sin"], df["season_cos"] = _season(df.index)
    df["lag_1"] = df["units"].shift(1)
    df["lag_2"] = df["units"].shift(2)
    df["rolling_4"] = df["units"].shift(1).rolling(4).mean()
    return df.iloc[MAX_LAG:]


def fit(weekly: pd.Series) -> Pipeline:
    data = build_features(weekly)
    model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    model.fit(data[FEATURES].to_numpy(), data["units"].to_numpy())
    return model


def predict(model: Pipeline, weekly: pd.Series, horizon: int) -> list[float]:
    """Recursive forecast: each predicted week feeds the lags of the next one."""
    history = list(weekly.astype(float))
    last_week = weekly.index[-1]
    weeks = pd.DatetimeIndex([last_week + pd.Timedelta(weeks=s) for s in range(1, horizon + 1)])
    season_sin, season_cos = _season(weeks)
    predictions = []
    for step in range(horizon):
        row = np.array(
            [
                [
                    # In training, week i of the history has trend i.
                    float(len(weekly) + step),
                    season_sin[step],
                    season_cos[step],
                    history[-1],
                    history[-2],
                    float(np.mean(history[-4:])),
                ]
            ]
        )
        value = max(0.0, float(model.predict(row)[0]))
        predictions.append(value)
        history.append(value)
    return predictions


def baseline(weekly: pd.Series, horizon: int) -> list[float]:
    """Naive forecast: the average of the last four weeks, repeated."""
    level = float(weekly.iloc[-4:].mean())
    return [level] * horizon


def _wape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Weighted absolute percentage error: total absolute error over total units sold."""
    total = actual.sum()
    return float(np.abs(actual - predicted).sum() / total) if total > 0 else 0.0


def backtest(weekly: pd.Series, weeks: int = BACKTEST_WEEKS) -> Backtest | None:
    if len(weekly) < MIN_TRAINING_WEEKS + weeks + MAX_LAG:
        return None
    train, test = weekly.iloc[:-weeks], weekly.iloc[-weeks:]
    actual = test.to_numpy(dtype=float)
    model_pred = np.array(predict(fit(train), train, weeks))
    base_pred = np.array(baseline(train, weeks))
    return Backtest(
        weeks=weeks,
        model_mae=float(np.abs(actual - model_pred).mean()),
        baseline_mae=float(np.abs(actual - base_pred).mean()),
        model_wape=_wape(actual, model_pred),
        baseline_wape=_wape(actual, base_pred),
        points=[
            BacktestWeek(week, float(a), float(m), float(b))
            for week, a, m, b in zip(test.index, actual, model_pred, base_pred, strict=True)
        ],
    )


def forecast(weekly: pd.Series, horizon: int, with_backtest: bool = True) -> ForecastResult:
    """Forecast the next `horizon` weeks with an 80% prediction interval.

    With too little history, falls back to the naive baseline.
    """
    last_week = weekly.index[-1] if len(weekly) else pd.Timestamp.today().normalize()
    weeks_ahead = [last_week + pd.Timedelta(weeks=s) for s in range(1, horizon + 1)]

    if len(weekly) < MIN_TRAINING_WEEKS + MAX_LAG:
        level = float(weekly.iloc[-4:].mean()) if len(weekly) else 0.0
        std = float(weekly.iloc[-8:].std(ddof=1)) if len(weekly) > 2 else 0.0
        values, method, result_backtest = [level] * horizon, "baseline", None
    else:
        model = fit(weekly)
        data = build_features(weekly)
        residuals = data["units"] - model.predict(data[FEATURES].to_numpy())
        std = float(residuals.std(ddof=1))
        values = predict(model, weekly, horizon)
        method = "ridge_regression"
        result_backtest = backtest(weekly) if with_backtest else None

    points = []
    for step, (week, value) in enumerate(zip(weeks_ahead, values, strict=True), start=1):
        # Uncertainty grows with the distance into the future.
        margin = Z_80 * std * np.sqrt(step)
        points.append(ForecastPoint(week, value, max(0.0, value - margin), value + margin))
    return ForecastResult(points=points, residual_std=std, backtest=result_backtest, method=method)

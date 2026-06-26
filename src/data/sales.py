"""Synthetic ("imaginary") sales data for the Penjualan page.

Generates a deterministic daily sales dataset across Indonesian provinces and
8 fictional "Alamaha" motorcycle products, from 1 Jan 2021 to today. The data is
seeded so every run/process produces the same numbers, and cached so it is built
only once per process.
"""

from __future__ import annotations

from datetime import date
from functools import lru_cache

import numpy as np
import pandas as pd

START_DATE = date(2021, 1, 1)

# Province -> relative market weight (loosely population/market driven).
PROVINCES: dict[str, float] = {
    "DKI Jakarta": 1.6,
    "Jawa Barat": 2.0,
    "Jawa Tengah": 1.5,
    "Jawa Timur": 1.7,
    "Banten": 1.1,
    "DI Yogyakarta": 0.7,
    "Bali": 0.9,
    "Sumatera Utara": 1.2,
    "Sumatera Selatan": 0.8,
    "Sulawesi Selatan": 0.8,
    "Kalimantan Timur": 0.6,
}

# Product -> (relative popularity, unit price in million Rupiah).
PRODUCTS: dict[str, tuple[float, float]] = {
    "Alamaha Vixar": (1.0, 31.0),
    "Alamaha NMax Pro": (1.4, 33.5),
    "Alamaha Mio Z": (1.6, 17.5),
    "Alamaha Aerox X": (1.2, 28.0),
    "Alamaha R15M": (0.7, 39.0),
    "Alamaha XSR Neo": (0.6, 36.0),
    "Alamaha Fazzio": (1.1, 22.0),
    "Alamaha Lexi S": (0.9, 24.0),
}


@lru_cache(maxsize=1)
def load_sales() -> pd.DataFrame:
    """Return the full sales dataset as a DataFrame.

    Columns: ``date`` (datetime), ``province``, ``product``, ``units`` (int),
    ``revenue`` (float, in million Rupiah).
    """
    rng = np.random.default_rng(42)
    dates = pd.date_range(START_DATE, date.today(), freq="D")
    n = len(dates)

    t = np.arange(n)
    trend = 1.0 + 0.00025 * t  # gentle long-term growth
    month = dates.month.to_numpy()
    seasonal = 1.0 + 0.15 * np.sin(2 * np.pi * (month - 3) / 12)  # mid-year peak
    weekend = np.where(dates.dayofweek.to_numpy() >= 5, 1.15, 1.0)

    frames = []
    for province, prov_weight in PROVINCES.items():
        for product, (popularity, price) in PRODUCTS.items():
            base = 6.0 * prov_weight * popularity
            noise = rng.normal(1.0, 0.18, n).clip(0.3, None)
            units = np.clip((base * trend * seasonal * weekend * noise).round(), 0, None)
            units = units.astype(int)
            frames.append(
                pd.DataFrame(
                    {
                        "date": dates,
                        "province": province,
                        "product": product,
                        "units": units,
                        "revenue": units * price,
                    }
                )
            )

    return pd.concat(frames, ignore_index=True)

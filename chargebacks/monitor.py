"""Card-network chargeback ratio monitoring.

The chargeback ratio is the share of transactions that turn into chargebacks:

    ratio = chargebacks / transactions          (count basis, the network default)

Card networks place merchants into escalating programs once both a ratio
threshold *and* a minimum chargeback count are breached. The default tables
below approximate Visa's Dispute Monitoring Program and Mastercard's Excessive
Chargeback programs (illustrative figures — networks revise them periodically):

    Visa        standard   0.90% and >= 100 disputes
                excessive  1.80% and >= 1000 disputes
    Mastercard  ECM        1.50% and >= 100 chargebacks
                HECM       3.00% and >= 300 chargebacks

A tier applies only when *both* conditions hold, which is why a tiny merchant
with a high ratio but few chargebacks is not yet in a program. Pure standard
library.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

# Each program tier: (name, min_ratio_pct, min_count). Ordered low -> high.
NETWORK_PROGRAMS = {
    "visa": [
        ("standard", 0.90, 100),
        ("excessive", 1.80, 1000),
    ],
    "mastercard": [
        ("ECM", 1.50, 100),
        ("HECM", 3.00, 300),
    ],
}


@dataclass(frozen=True)
class MerchantMonth:
    transactions: int
    chargebacks: int

    def __post_init__(self):
        if self.transactions < 0 or self.chargebacks < 0:
            raise ValueError("counts must be non-negative")
        if self.chargebacks > self.transactions:
            raise ValueError("chargebacks cannot exceed transactions")


def chargeback_ratio(chargebacks: int, transactions: int) -> float:
    """Chargeback ratio as a percentage (count basis)."""
    if transactions <= 0:
        raise ValueError("transactions must be positive")
    return chargebacks / transactions * 100.0


def classify(ratio_pct: float, chargeback_count: int,
             network: str = "visa") -> Optional[str]:
    """Highest program tier whose ratio AND count thresholds are both met.

    Returns None when the merchant is below all program thresholds (compliant).
    """
    tiers = NETWORK_PROGRAMS.get(network.strip().lower())
    if tiers is None:
        raise ValueError(f"unknown network {network!r}")
    current = None
    for name, min_ratio, min_count in tiers:
        if ratio_pct >= min_ratio and chargeback_count >= min_count:
            current = name
    return current


def assess(month: MerchantMonth, network: str = "visa") -> dict:
    ratio = chargeback_ratio(month.chargebacks, month.transactions)
    tier = classify(ratio, month.chargebacks, network)
    return {
        "network": network.strip().lower(),
        "transactions": month.transactions,
        "chargebacks": month.chargebacks,
        "ratio_pct": round(ratio, 4),
        "program_tier": tier,
        "compliant": tier is None,
    }


def transactions_to_next_tier(month: MerchantMonth,
                              network: str = "visa") -> Optional[Tuple[str, int]]:
    """Extra clean transactions needed this month to drop below the next-worse
    ratio threshold, holding chargebacks fixed.

    Returns (tier_name, transactions_needed) for the lowest breached ratio tier,
    or None if the ratio is already under every tier's threshold.
    """
    tiers = NETWORK_PROGRAMS.get(network.strip().lower())
    if tiers is None:
        raise ValueError(f"unknown network {network!r}")
    ratio = chargeback_ratio(month.chargebacks, month.transactions)
    for name, min_ratio, min_count in tiers:
        if ratio >= min_ratio and month.chargebacks >= min_count:
            # need transactions T such that chargebacks / T * 100 < min_ratio
            needed_total = month.chargebacks * 100.0 / min_ratio
            extra = max(0, int(needed_total - month.transactions) + 1)
            return (name, extra)
    return None

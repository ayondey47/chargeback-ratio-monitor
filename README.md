# chargeback-ratio-monitor

![tests](https://github.com/ayondey47/chargeback-ratio-monitor/actions/workflows/tests.yml/badge.svg)

Monitor a merchant's **chargeback ratio** against card-network program
thresholds (Visa Dispute Monitoring, Mastercard Excessive Chargeback). Pure
Python standard library, no dependencies.

## How program tiers work

```
ratio = chargebacks / transactions          (count basis)
```

A merchant enters a program only when **both** a ratio threshold *and* a minimum
chargeback count are breached — so a tiny merchant with a high ratio but few
chargebacks is not yet in a program. Default (illustrative) tables:

| Network | Tier | Ratio | Min count |
|---------|------|-------|-----------|
| Visa | standard | 0.90% | 100 disputes |
| Visa | excessive | 1.80% | 1000 disputes |
| Mastercard | ECM | 1.50% | 100 chargebacks |
| Mastercard | HECM | 3.00% | 300 chargebacks |

## Usage

```bash
python cli.py --transactions 10000 --chargebacks 120 --network visa
python cli.py --transactions 5000 --chargebacks 160 --network mastercard
```

```python
from chargebacks import MerchantMonth, assess, transactions_to_next_tier

assess(MerchantMonth(10_000, 150), "visa")
# {'ratio_pct': 1.5, 'program_tier': 'standard', 'compliant': False, ...}

transactions_to_next_tier(MerchantMonth(10_000, 120), "visa")
# ('standard', N)  -- clean transactions needed to drop below 0.90%
```

## Tests

```bash
python -m pytest -q
```

Covers the ratio math, the both-conditions rule, every Visa/Mastercard tier, the
high-ratio-but-low-count case, and the remedy calculation.

## Disclaimer

Threshold figures are illustrative and approximate; card networks revise their
monitoring programs periodically. Educational/portfolio tooling.

## License

MIT © Ayon Dey

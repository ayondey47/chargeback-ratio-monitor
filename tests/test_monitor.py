import pytest

from chargebacks import (
    MerchantMonth, chargeback_ratio, classify, assess, transactions_to_next_tier,
)


def test_ratio_percentage():
    assert chargeback_ratio(100, 10_000) == pytest.approx(1.0)
    assert chargeback_ratio(120, 10_000) == pytest.approx(1.2)


def test_ratio_requires_transactions():
    with pytest.raises(ValueError):
        chargeback_ratio(1, 0)


def test_merchant_month_validation():
    with pytest.raises(ValueError):
        MerchantMonth(-1, 0)
    with pytest.raises(ValueError):
        MerchantMonth(100, 200)   # chargebacks > transactions


def test_compliant_below_thresholds():
    # 0.5% ratio, 50 chargebacks -> below Visa standard on both counts
    assert classify(0.5, 50, "visa") is None


def test_high_ratio_low_count_not_yet_in_program():
    # 5% ratio but only 20 chargebacks -> count threshold (100) not met
    assert classify(5.0, 20, "visa") is None


def test_visa_standard_tier():
    # 1.0% and 150 disputes -> standard (>=0.9% & >=100), not excessive
    assert classify(1.0, 150, "visa") == "standard"


def test_visa_excessive_tier():
    assert classify(2.0, 1500, "visa") == "excessive"


def test_visa_excessive_needs_both():
    # 2.0% ratio but only 500 disputes -> still standard (excessive needs 1000)
    assert classify(2.0, 500, "visa") == "standard"


def test_mastercard_ecm_and_hecm():
    assert classify(1.6, 150, "mastercard") == "ECM"
    assert classify(3.5, 400, "mastercard") == "HECM"


def test_unknown_network():
    with pytest.raises(ValueError):
        classify(1.0, 100, "amex")


def test_assess_reports_compliance():
    a = assess(MerchantMonth(10_000, 50), "visa")   # 0.5%
    assert a["compliant"] is True
    assert a["program_tier"] is None
    b = assess(MerchantMonth(10_000, 150), "visa")  # 1.5%, 150 disputes
    assert b["compliant"] is False
    assert b["program_tier"] == "standard"


def test_transactions_to_next_tier():
    # 10,000 txns, 120 chargebacks -> 1.2% in Visa standard (>=0.9%, >=100)
    month = MerchantMonth(10_000, 120)
    remedy = transactions_to_next_tier(month, "visa")
    assert remedy is not None
    tier, extra = remedy
    assert tier == "standard"
    # adding `extra` clean txns should push ratio below 0.9%
    new_ratio = chargeback_ratio(120, 10_000 + extra)
    assert new_ratio < 0.90


def test_transactions_to_next_tier_none_when_compliant():
    assert transactions_to_next_tier(MerchantMonth(10_000, 50), "visa") is None

"""Deterministic USD conventions shared by all simulation strategies."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN, localcontext

ZERO = Decimal("0.00")
CENT = Decimal("0.01")
ONE = Decimal(1)
PAYMENTS_PER_YEAR = {
    "weekly": 52,
    "biweekly": 26,
    "semimonthly": 24,
    "monthly": 12,
    "quarterly": 4,
    "annual": 1,
}


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_EVEN)


def monthly_pay(amount, frequency):
    return money(amount * PAYMENTS_PER_YEAR[frequency] / 12)


def monthly_effective(annual):
    with localcontext() as context:
        context.prec = 50
        return (ONE + annual) ** (ONE / 12) - ONE


def loan_payment(principal, apr, months):
    if not principal:
        return ZERO
    rate = apr / 12
    if not rate:
        return money(principal / months)
    with localcontext() as context:
        context.prec = 50
        return money(principal * rate / (ONE - (ONE + rate) ** -months))


@dataclass
class Loan:
    balance: Decimal
    apr: Decimal
    payment: Decimal
    remaining_months: int | None = None

    @classmethod
    def mortgage(cls, principal, apr, term):
        return cls(principal, apr, loan_payment(principal, apr, term), term)

    def due(self):
        interest = money(self.balance * self.apr / 12)
        total = self.balance + interest
        at_maturity = self.remaining_months is not None and self.remaining_months <= 1
        return interest, total if at_maturity else min(total, self.payment)

    def post_payment(self, payment, interest):
        principal = min(self.balance, max(ZERO, payment - interest))
        self.balance -= principal
        if self.remaining_months:
            self.remaining_months -= 1
        return min(payment, interest), principal

    def prepay(self, budget):
        principal = min(self.balance, budget)
        self.balance -= principal
        return principal

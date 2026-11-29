"""Accounting for separately owned rentals and rental income at the primary home."""

from dataclasses import dataclass
from decimal import Decimal

from .finance import Loan, ONE, ZERO, money


@dataclass
class RentalIncome:
    terms: dict
    rent: Decimal
    repairs: Decimal
    capex: Decimal

    @classmethod
    def from_home(cls, home):
        terms = home.get("rental_income")
        if terms is not None:
            return cls(
                terms,
                terms["monthly_rent"],
                terms["monthly_repairs"],
                terms["monthly_capex"],
            )
        return None

    def operating_statement(self, costs=ZERO):
        received = money(self.rent * (ONE - self.terms["vacancy"]))
        fee = money(received * self.terms["management_fee_rate"])
        return {
            "potential_rent": self.rent,
            "vacancy_loss": self.rent - received,
            "rent_received": received,
            "management_fee": fee,
            "repairs": self.repairs,
            "operating_costs": costs + fee + self.repairs,
            "capital_expenditure": self.capex,
            "net_operating_income": received - costs - fee - self.repairs,
            "management_hours": self.terms.get("management_hours_monthly"),
        }

    def escalate(self, rates):
        self.rent += money(self.rent * rates["rent"])
        self.repairs += money(self.repairs * rates["inflation"])
        self.capex += money(self.capex * rates["inflation"])


@dataclass
class RentalProperty:
    price: Decimal
    value: Decimal
    loan: Loan
    initial_cash: Decimal
    costs: dict
    income: RentalIncome
    selling_rate: Decimal | None
    pmi_cutoff: Decimal | None = None
    cash_flow_to_date: Decimal = ZERO

    def fees(self):
        costs = self.costs.copy()
        if self.loan.balance == 0 or (
            self.pmi_cutoff is not None
            and self.loan.balance <= self.value * self.pmi_cutoff
        ):
            costs["monthly_pmi"] = ZERO
        return costs

    def snapshot(self):
        return {
            "purchase_price": self.price,
            "property_value": self.value,
            "mortgage_balance": self.loan.balance,
            "equity": self.value - self.loan.balance,
            "initial_cash_invested": self.initial_cash,
            "cumulative_after_financing_cash_flow": self.cash_flow_to_date,
            "cumulative_cash_on_cash_return": (
                self.cash_flow_to_date / self.initial_cash
                if self.initial_cash
                else None
            ),
        }

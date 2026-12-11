"""Find the highest supported purchase price under the opening household budget."""

from decimal import Decimal, localcontext

from .engine import Ledger, purchase
from .finance import CENT

# Matches the maximum price accepted by the Simulation money serializer.
MAX_PRICE_CENTS = 10**14 - 1


def estimate(baseline, home, constraints):
    with localcontext() as context:
        context.prec = 50

        def check(cents):
            price = Decimal(cents) * CENT
            return purchase(Ledger(baseline), {**home, "price": price}, constraints, price, 1)

        low = max(1, int(home["down_payment"] / CENT))
        high = MAX_PRICE_CENTS
        first = check(low)
        if first["status"] != "feasible":
            return {"maximum_price": None, "purchase": first, "at_limit": False}

        best = first
        # With fixed dollar costs and down payment, the payment and LTV can only rise.
        while low < high:
            middle = (low + high + 1) // 2
            candidate = check(middle)
            if candidate["status"] == "feasible":
                low = middle
                best = candidate
            else:
                high = middle - 1
        return {"maximum_price": best["property_price"], "purchase": best, "at_limit": low == MAX_PRICE_CENTS}

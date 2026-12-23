"""Static configuration shared by all users (no user-specific paths)."""

SALES_ORG = "ES01"
SALESFORCE_URL = "https://br-automation.lightning.force.com/"
QUOTE_TYPE = "Price Information"

MODE_UNIT = "unit"
MODE_CONSUMPTION = "consumption"

# Delivery item categories of internal sub-items of a configured product (e.g. ZM1U under the ZM1H header):
# they are not sold to the customer on their own (no price), so their lines are left out of the consumption.
# The same material sold separately as a spare part (e.g. TAN) is kept, counting only those units.
SUBITEM_CATEGORIES = frozenset({"ZM1U"})

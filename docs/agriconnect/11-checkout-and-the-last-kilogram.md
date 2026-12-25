# Checkout and the last kilogram

![Checkout and the last kilogram](diagrams/checkout.png)

## The critical section

Join.handle serializes key session and market work on the sessions monitor. Basket.edit compares the submitted cart revision, validates all lines and rejects the whole checkout if one item cannot be fulfilled. It creates one Requested order per line with the saved line UUID, reduces availability and rotates lot revisions. The market file is committed before cart cleanup.

Suppose two carts contain the last kilogram. A commits first. B's cart revision may still be current, but the server rechecks actual stock and refuses B. A stale version check alone cannot protect a shared lot in two distinct carts.

## Crash window

If the market commit succeeds and cart deletion fails, a later basket load finds an already committed line ID and treats the cart as consumed. A disconnect after commit is an unknown outcome. Reload orders before retrying. This design assumes all lines commit together and one writer controls the files. A second JVM would invalidate the locking argument.

---

[Contents](README.md) · [Next chapter](12-orders-money-and-fulfilment.md)

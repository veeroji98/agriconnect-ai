package com.agriconnect;

enum OrderState {
    Reserved, Paid, Dispatched, Delivered, Cancelled;

    record Transition(OrderState next, String payment) {}

    Transition apply(String action, boolean farmer) {
        return switch (action) {
            case String s when s.equals("pay") && !farmer && this == Reserved -> new Transition(Paid, "Held");
            case String s when s.equals("ship") && farmer && this == Paid -> new Transition(Dispatched, "Held");
            case String s when s.equals("receive") && !farmer && this == Dispatched -> new Transition(Delivered, "Settled");
            case String s when s.equals("cancel") && (this == Paid || this == Reserved) ->
                new Transition(Cancelled, this == Paid ? "Refunded" : "Voided");
            default -> throw new Conflict("Invalid transition for this role and order state");
        };
    }
}
class Conflict extends RuntimeException {
    private static final long serialVersionUID = 1L;
    Conflict(String reason) { super(reason); }
}

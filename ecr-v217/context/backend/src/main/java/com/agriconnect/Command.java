package com.agriconnect;

import java.time.LocalDate;

record Command(String type, String role, String key, Long id, Integer crop, Integer kg,
               Long price, String grade, String place, LocalDate date, Long need, Integer rating) {
    boolean validQuantity() { return kg != null && kg > 0 && kg <= 100_000; }
    boolean validCrop() { return crop != null && crop >= 0 && crop < 9; }
}

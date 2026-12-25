# Explainable decision support

## Reproduce the V42 outlook

The signed-in dashboard considers up to three open plans. It compares normalized crop names exactly, selects the most recent matching quote and breaks date ties by market name. This can select a distant market. Show the market, grade, observation date and unit next to each result. The wholesale comparison is separate from the farmer's asking price.

estimate42 compares last week, the three-week median and a weighted mean of the newest three observations with weights 0.5, 0.3 and 0.2. It needs at least seven points. The surrounding code checks freshness and takes up to twelve consecutive weeks. For each forecast origin, take only earlier weeks. Mean absolute error is the sum of absolute prediction errors divided by the number of forecasts.

## Worked example in INR per kg

For weekly values 10, 11, 12, 13, 14, 15, 16, the four one-step errors for last week are each 1. Median errors are 2. Weighted errors are 1.7. Last week wins and predicts 16 for the following week. Report the historical MAE of 1. A sudden fall to 9 would produce a new error of 7. A historical mean is no guarantee.

## How to improve the evidence

Selecting and scoring the winning model on the same short window biases the reported error downward. Freeze a test period, select on earlier windows and measure performance on later untouched weeks. Report coverage, skipped markets, bias and MAE by commodity, grade, location and horizon. Compare against a seasonal baseline once long enough history exists.

## Assistant scope

The product combines local guides, scenario arithmetic, market lookup and short forecasts. Voice controls depend on browser and device capabilities. Verify the actual recognized text before submitting. English, Telugu, Hindi and Tamil require independent answer and unit checks. Avoid sending identity, address or payment information to speech services. Do not claim a trained proprietary language model, verified yield uplift or continuous live prices.

---

[Contents](README.md) · [Next chapter](15-security-and-privacy-review.md)

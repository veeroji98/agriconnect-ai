# AgriConnect AI V19 | Portal security and paid AI controls

This update uses the existing V15.1 lab, Java 21, Kubernetes, gateway port forward and Spring V13.3. Keep those dependencies running. Stop the old workspace-v18 portal with Ctrl+C and wait for it to exit. From ~/Downloads/agriconnect-enterprise run

    bash security-v19/run.sh check && bash security-v19/run.sh start

In a second terminal in the same directory run

    bash security-v19/run.sh verify && bash spring-v133/run.sh verify
    bash security-v19/run.sh open

Sign in with a linked account. Choose Crop intelligence → Ask with sources. To roll back, stop the new portal with Ctrl+C and run bash workspace-v18/run.sh start.

## V19 operator notes

Use start for local retrieval. Use start-ai for a hidden, session-only prompt. For an externally provisioned secret, start-file reads AGRI_AI_KEY_FILE as an absolute path outside this repository. Only an owner-matched regular file with mode 0400 or 0600 and one link is accepted. Use a private directory without shared ACLs. Symlink-based Kubernetes secret mounts need a separate adapter. The launcher never writes the key. Restart to pick up a rotated key. Never paste credentials in chat or commit .local, logs, databases, kubeconfig or key files. Revoke any previously shared keys.

Paid questions are limited by the verified account subject to three attempts per rolling minute, five across this JVM per rolling minute and 25 per process lifetime. Rejected attempts do not consume quota. Admitted failures and local fallbacks do. Each question may trigger multiple provider requests. These limits do not guarantee a spending ceiling. Local retrieval shares the two worker slots but uses no paid quota. Startup and verify do not request paid answers.

This build remains a local demo with HTTP loopback, Keycloak development mode, demo users and simulated payments. Never expose it directly. Production still requires TLS, production identity configuration, managed secrets and shared limits across replicas. The accounts command prints demo passwords only to an interactive terminal.

## Dashboard tour

Sign in to a linked farmer, consumer or business account. On narrower screens open Menu. The first group links to the current role’s marketplace action, orders, account records and private drafts. Personal profiles still use onboarding.

Recent crop mix ranks up to five crops by quantity or record count from the newest 20 account records. Select a bar for that exact crop, edit the search to match text, or filter by status or deadline. Clear filters restores all recent records. A cancelled order still counts in recorded volume. The headline delivered figure only includes deliveries.

Use the eight Crop intelligence links to open individual tools. Ask AgriConnect handles calculations and Ask with sources searches the guide. The dashboard itself makes no AI calls. On a phone, check menu opening, navigation and dismissal. The Node tests use simulated page elements and do not measure browser layout.

## Semantic retrieval

The default start command runs free local keyword retrieval with synonym expansion. To use optional cloud generation instead, run bash security-v19/run.sh start-ai after stopping the old portal. Keep the other lab services running. Confirm the project key allows the Responses and Embeddings endpoints. Enter the key only in the hidden terminal prompt.

Under Crop intelligence → Ask with sources type “How can I divide my harvest among customers?” first. Then check Generate a summary with OpenAI and Add semantic search. Click Generate with sources. The footer displays the retrieval method. Both checkboxes reset on edits and submission.

- Portal security and paid AI controls · guide embedded means the app requested the guide and question vectors together.
- Portal security and paid AI controls · cached guide means it reused the document vectors and requested a fresh query vector.
- Embeddings unavailable means retrieval fell back to local keyword search. Check endpoint access, quota and connectivity. Summary generation may still work if the Responses endpoint is available.
- Exact mandi lookup skips vector search. An opted-in summary may still send your question and matched quotes.

Each hybrid guide question can use one additional paid embeddings request, even when retrieval finds no useful evidence. The first request includes all twelve built-in guide entries. The local cache at .local/semantic-v171/guide-vectors.json contains only document vectors and a version hash. It refreshes when the guide, model or dimension changes. The calculation uses text-embedding-3-small with 512 dimensions. Each document and query vector is normalized. Exact cosine search scans the small guide and combines the best three candidates with local results using reciprocal rank fusion. Similarity cutoffs are provisional. The score is not a probability of factual correctness.

Run bash security-v19/run.sh test to compare local first-result matches and exercise simulated embedding tests without a key. The 12 curated questions are a development check and do not measure general accuracy. To measure actual hybrid performance, optionally run python3 -B security-v19/evaluate.py --live from the project root. This requires a separate hidden key prompt, makes 12 paid embedding requests and does not call the generation model. No API calls are needed to run check or verify.

Reference https://developers.openai.com/api/docs/guides/embeddings

## V19 quick tour

Run bash security-v19/run.sh test for the Python retrieval and model-contract suite plus the Node tests if Node is available. Check and start also run a Java 21 bridge test. Verify exercises the authenticated research endpoint and rejects requests without a valid anti-forgery token for the three demo roles. Verification always uses local mode.

Open Crop intelligence → Ask with sources. Choose a sample and press Find sources. Try “How do buyer limits affect split shipments?” and “What is the tomato price in Andhra Pradesh?” The second needs .local/mandi-v81/report.json on the Mac. Its update time can differ from the Kubernetes snapshot. The tool shows at most three observations from the latest valid matching date, with original market, grade and variety. It never refreshes the feed. The existing Ask AgriConnect tab remains available for personalized calculations.

## Optional generation

Stop the V19 portal only and use bash security-v19/run.sh start-ai. Enter an OpenAI API key only at the hidden terminal prompt. The launcher uses stdin to send the key to the portal, keeps it in server process memory and does not save it to disk. Stop the portal to end access. Do not run AI mode for untrusted users. Any authorized marketplace session on this lab can use the configured key. This version is for local testing only.

Select a sample or type a question, then check Generate a summary with OpenAI. Submit once. Each opt-in can cause two billed Responses API calls. The question and the retrieved guide or market excerpts leave the machine. Exclude private information. The application sends store=false, which does not guarantee zero provider retention. No account records or chat history are automatically included. Generating is disabled by default on each new question.

## Architecture and limits

- Java 21 checks the session, marketplace authorization, Origin, CSRF token, request size and session expiry. The local Research adapter limits concurrency to two workers and applies the three limits above. AGRI_RAG logs show request ID, requested mode, HTTP status and elapsed time. A 200 may contain a local fallback. See the result label in the UI.
- Python runs once per request with a restricted environment. It uses keyword overlap weighted by inverse document frequency on twelve application guide entries and a separate exact matching path for named mandi prices. The optional embedding index is a small local file. The guide explains application behavior. It is not an agronomic reference corpus.
- With opt-in and evidence, the first gpt-4.1-mini call must request the single read_evidence tool with empty arguments. The server supplies only the selected records. A second request asks for structured text and citation IDs. Unexpected calls, missing citations, numbers absent from cited text and provider errors lead to local fallback. Missing evidence skips generation. Hard process timeouts can return a service error.
- Citation and number checks cannot establish factual correctness. Inspect generated claims against the displayed excerpts. Do not rely on a summary alone for financial or planting decisions.
- Python tests use a simulated provider. A local-mode PASS does not prove API access. A successful live test shows AI summary with cited sources. The app will show Local fallback if validation or the provider fails.

API references

- https://developers.openai.com/api/docs/guides/function-calling
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/models/gpt-4.1-mini

Earlier features follow.

## Export split shipments

Under Crop intelligence → Net returns, calculate a complete split using the example below. The two buttons appear directly below the buyer allocations.

- Export financial CSV includes buyer limits, allocations, offered prices, losses, sales, freight, other charges, fees and net proceeds. Unused offers have zero charges. Production cost, profit, target and the signed difference from target appear once on the total row. Blank optional entries remain blank.
- Export dispatch CSV includes assigned buyers, lot size, lots, weight and export time. It includes all assigned buyer names in a single file. Review these names before sharing. This file does not include prices or financial totals.

Both are local planning downloads. Neither books transport nor submits orders. Edit any input and recalculate before downloading a new version. The files use UTF-8 and comma separators. Omit the Total row when summing allocations.

In the sample, with a ₹3,000 target, total shipments are 1,000 kg, sales ₹18,700, freight ₹2,500, proceeds ₹16,200, profit ₹1,200 and the signed difference is −₹1,800.

## Split shipment

In Net returns restore the example, leave the original two offers in place and enter a 100 kg lot size. Set the buyer limits to 600 kg for Route A and 700 kg for Route B. Enter ₹15,000 production cost for the full 1,000 kg. Click Compare net returns. With zero fees, other charges and spoilage, Route A gets 300 kg and Route B gets 700 kg. Sales of ₹18,700 less ₹2,500 freight give ₹16,200 net proceeds and ₹1,200 profit.

The optimizer assigns all lots or reports a shortage. Shipment and lot size must be whole kilograms and divide exactly into at most 500 lots. Blank capacity allows a buyer to take everything. Zero excludes a buyer. Limits apply to weight shipped before spoilage. A 650 kg limit allows only 600 kg when lots weigh 100 kg. Each used buyer incurs its own transport and other charges. Manual freight stays fixed even for a partial load. For distance-based freight, the input panel previews the whole load and the result recalculates trips per assigned load. Production cost is deducted once. The result is a planning scenario and never submits orders.

For each buyer, dynamic programming tracks the best net proceeds at each assigned lot count. For every feasible addition to the current buyer it combines the earlier best assignment with that buyer's revenue after selling costs. Ties favor fewer buyers. Backtracking recovers the assigned quantities. For B buyers and L lots, time is O(B × L²) and storage O(B × L). Clear lot size and buyer limits to use the earlier whole-shipment ranking.

## Buyer ranking

Choose Crop intelligence → Net returns. Restore the example and set production cost to ₹15,000 and target profit to ₹3,000. Click Add buyer offer, name it Buyer C and enter ₹20/kg with ₹1,200 total transport. Leave the additional costs, spoilage and fee at zero for this demonstration. Click Compare net returns.

| Rank | Offer | Net proceeds | Profit | Target |
| --- | --- | ---: | ---: | --- |
| 1 | Buyer C | ₹18,800 | ₹3,800 | ₹800 above |
| 2 | Route A | ₹17,500 | ₹2,500 | ₹500 below |
| 3 | Route B | ₹17,000 | ₹2,000 | ₹1,000 below |

Change Buyer C's selling fee to 15% and calculate again. Its ₹3,000 fee lowers net proceeds to ₹15,800 and Route A takes first place. Fees in the example are hypothetical.

The first two routes support freight estimation. For up to six additional buyers enter distinct names, full shipment transport, other charges, fee and spoilage. All buyers are assumed able to accept the whole shipment at their quoted price. No orders are submitted. Ranking compares net proceeds in paise after selling costs, with equal proceeds receiving equal ranks. Production cost is common to all routes. The pairwise negotiation section continues to compare the original two routes only. Refreshing, restoring the example or importing a new pair clears additional offers.

Optional local tests with Node

    node security-v19/test-returns.cjs
    node security-v19/test-quotes.cjs

## Target profit

Open Crop intelligence → Net returns. Restore the example, enter ₹15,000 for production cost and ₹3,000 for target profit, then click Compare net returns.

| Measure | Route A | Route B |
| --- | ---: | ---: |
| Profit at the current offer | ₹2,500 | ₹2,000 |
| Shortfall | ₹500 | ₹1,000 |
| Minimum buyer offer at current freight | ₹18.50/kg | ₹20/kg |
| Maximum total freight at current offer | ₹0 | ₹1,000 |

These are separate negotiation options. The first holds freight fixed, while the second holds the buyer price fixed. The example assumes 1,000 kg with no fees, spoilage or other selling charges. A freight ceiling of zero means only free transport meets the target at the current offer. A negative ceiling is displayed as a shortfall even with free transport.

Enter the target in rupees for the whole shipment after all entered costs. Leaving it empty retains the existing comparison. Zero requests break-even. A target requires an explicit production cost. Include all production expenses once and avoid counting selling expenses twice. The calculation assumes all unspoiled produce sells at the entered price. The target is a scenario, not an earnings guarantee.

The minimum-offer search uses sale proceeds after fees and selling costs, with a goal equal to production cost plus target profit. The freight ceiling is the current transport cost plus the amount above target, or minus the shortfall. Tests run with node security-v19/test-returns.cjs.

## Buyer price and freight limits

Open Crop intelligence → Net returns. Restore the example, enter ₹15,000 as total production cost and click Compare net returns. Scroll to Buyer price and freight limits.

| Measure | Route A | Route B |
| --- | ---: | ---: |
| Minimum price to cover entered costs | ₹15.50/kg | ₹17/kg |
| Minimum price to match or beat the other route | ₹17.50/kg | ₹19.50/kg |
| Maximum freight for the whole shipment to tie | ₹1,000 | ₹1,500 |

Change one input at a time. At ₹19/kg, Route B needs ₹500 less freight to tie. Alternatively, with freight fixed at ₹2,000 it needs ₹19.50/kg. Matching a losing route can still leave a loss. When production cost is blank the cost threshold covers only transport, other selling charges and selling fees. Use actual costs for your own scenario.

The minimum price search checks whole paise from zero to ₹10,00,000/kg using binary search. It applies the same shipment-level rounding of gross sales and selling fees as the main calculation. Fees are a percentage of sales after spoilage. The threshold can be unreachable if no produce sells, fees consume all sales or the required price exceeds the input limit. The maximum freight is the route’s net proceeds before transport minus the other route’s net proceeds. A negative value means even free freight would be insufficient. All calculations are local.

## Freight estimator

Open Crop intelligence → Net returns. Each route supports a manual total, a known road distance or an estimate from two coordinate pairs. When using distance, supply your own per-km fare, return charge percentage, vehicle payload and per-trip fixed costs. All trips use the same fare, including a partially loaded last trip. The return percentage applies to the distance charge only. Put any shipment-wide costs in Other charges. Avoid including any cost twice.

Example for a 1,000 kg shipment with 500 kg capacity, 40 km one way, ₹20/km, ₹100 fixed per trip and 50% return fare

- Outbound fare is ₹800 and return fare is ₹400 per trip.
- Two trips at ₹1,300 each cost ₹2,600.
- Increasing the shipment to 1,000.01 kg requires a third trip, raising the charge to ₹3,900.

Coordinates are decimal degrees and stay in the browser. The calculator uses a spherical great-circle distance with a 6,371 km radius and multiplies by your road factor. For instance 1.25 means a road 25% longer than the straight-line distance. This cannot account for actual roads, bridges, closures or tariffs. Confirm your route and price before committing. Switching back to manual restores the previous manual total. Restoring the example or importing another price pair resets both freight methods.

Run node security-v19/test-returns.cjs for the optional calculation tests.

## Net returns

Open Crop intelligence → Net returns and click Compare net returns. For 1,000 kg at ₹18/kg and ₹500 transport, Route A returns ₹17,500. Route B at ₹19/kg and ₹2,000 transport returns ₹17,000. Other charges, selling fee and spoilage are zero in this example.

Use actual comparable buyer offers, or choose Ask AgriConnect → Compare potato prices in AP and Telangana. When a match exists, click Compare net returns for the desired variety and grade. This replaces the current form, labels each route and copies the two stored median prices. Check the date. Enter shipment weight, total trip costs, other charges, fee and spoilage, entering zero where appropriate. Estimates are local and reset on reload.

Net proceeds equal shipped weight × (1 − spoilage fraction) × price, less selling fee on sales, transport and other charges. The denominator for per-kg proceeds is shipped weight. Optional crop production cost is a total for the shipment and applies equally to both routes. Do not include selling expenses twice. A higher return can still be a loss. The calculator does not estimate travel distance or look up freight tariffs.

Optional Node checks from project root

    node security-v19/test-returns.cjs
    node security-v19/test-quotes.cjs

## Compare two states

Click Compare potato prices in AP and Telangana or type a question like “Compare tomato prices in Karnataka and Andhra Pradesh”. The comparison uses the stored series snapshots only. Older daily history from the original data provider may be absent. It looks for the newest shared date with equal variety and grade labels, ignoring case and repeated whitespace. Unknown grades, generic Other entries, nonpositive prices and future dates are excluded. Each matched variety and grade is listed separately. The two medians give equal weight to each available quote. The difference excludes shipping, fees and volume discounts.

Read the comparison date before interpreting results. Each state's newest quote may be more recent than the match. The local test snapshot matched potato on 5 November 2025 with one Andhra Pradesh quote and two Telangana quotes. Your results depend on the report loaded. No difference is shown without a comparable pair.

## Named mandi prices

Ask “What’s the tomato price in Andhra Pradesh?” or “Banana rate in Tamil Nadu”. Use the English crop name shown in Regional markets and one state. AP, KA, TN, TS and TG are supported. A named query leaves your active selections unchanged. To use your existing selections ask “Show the selected mandi price”.

The lookup uses a local dictionary and exact crop and state matching before displaying up to three observations from the latest valid date in India. Price is converted from the report's rupees per quintal to rupees per kilogram. Quotes are sorted alphabetically by market within the day. The report can be stale. No live request is made. Unsupported locations, multiple choices or missing data should prompt clarification or show no quote.

If Node is installed, run the optional JavaScript tests from the project root with node security-v19/test-quotes.cjs. To also check the local report, append .local/mandi-v81/report.json to that command. These tests exercise question routing with a simulated UI. Use the browser to confirm rendering on the Mac.

## Ask AgriConnect

In Crop intelligence, open Crop planner, check the example assumptions, click Calculate allocation and switch to Ask AgriConnect on the same page. Try the suggested English questions. With default inputs, a 20% price drop alone gives a margin of ₹1,79,280 from ₹9,06,600 gross sales before the drop and ₹5,46,000 costs. This is a hypothetical scenario.

The seven topics cover one-season allocation, water use, percentage price drops, mandi quotes, simulated demand rankings, rainfall and deliveries. Change crop and state in Regional markets before asking for a quote. Select a crop in My orders to summarize deliveries. In Weather & soil, load weather explicitly before asking about rain. The demand answer sums 12 monthly or four weekly simulated periods and lists up to three crops. Check the dates. No local buyer commitments are inferred.

### Engineering notes

The browser builds binary term-frequency vectors from short English examples, weights terms by inverse document frequency and routes the query by cosine similarity. A minimum score and separation from the runner-up reduce ambiguous matches. These thresholds are heuristics. A dictionary of calculations and report lookups produces answers. There is no LLM, model subscription or conversation memory. The assistant can misclassify unfamiliar phrasing. Use the source link to check the selection. Questions stay in the open page and do not trigger transactions or additional external queries.

For price decline, the formula is (base margin + costs) × (1 − price decline / 100) − costs. It assumes fixed costs, yield and acreage. The local price calculation does not include the separate financial stress controls. Editing planner inputs invalidates the prior allocation until recalculated.

### Quick checks

- Before calculating, ask what to cultivate. Expect a prompt to calculate.
- On the demo plan, try a 20% drop and verify the figure above.
- A 120% drop should prompt a sample question.
- Asking for 50 acres with a 30-acre plan should request a matching plan.
- The demand answer should explicitly identify simulated data.
- The rain question should request a weather lookup if none has been loaded.

## Planning a season

Replace the demonstration acreage and usable water in Crop planner. Select a crop, starting month and duration in whole months. Use a nearby point in India. Load weather requests seven days of forecasts and the corresponding seasonal rainfall from five past periods. Dates use India time. The historical median is withheld if data is incomplete. It is a comparison for planning, not a prediction for next year. Copy it manually or enter a rain scenario offline.

Only clicking Load weather sends the rounded coordinates and dates to Open-Meteo. Soil entries remain in the browser. If you copy the irrigation estimate into Crop planner and calculate the plan, the local portal receives the planning inputs. Review the privacy implications of using a precise farm location.

## Example

With 500 mm crop water demand, 400 mm rainfall, 75% effective rain and 80% irrigation efficiency, the net deficit is 200 mm. Multiply by 4.0468564224 to convert mm to cubic metres per acre, divide by 0.8 and round up to 1,012 m³ per acre. Negative deficits are set to zero. Compare the result with the farm budget before other crops consume water. These are illustrative inputs.

Copying the estimate clears the crop-fit checkbox. Verify pH requirements, drainage, salinity and usable water locally before confirming fit. The panel cannot establish soil or water suitability.

## Sources

[Forecast](https://open-meteo.com/en/docs) and [historical weather](https://open-meteo.com/en/docs/historical-weather-api) from Open-Meteo. The lab uses the noncommercial endpoint. Review [terms](https://open-meteo.com/en/terms) before commercial deployment.

The included screenshot shows a test scenario. Java checks and browser tests used an isolated environment with simulated gateway responses and recorded weather data. Run the verification commands against your own lab.

## Compare three plans

Open Crop intelligence → Crop planner. Review all example inputs, then scroll to What if water runs short? and click Compare three plans. The comparison uses the authenticated allocation service three times and leaves the form unchanged. Editing the inputs clears prior results.

The current case uses the planner inputs. For each alternative the app reduces usable water by the specified percentage, rounding down to whole cubic metres. It adds the same extra net deficit in mm to every crop after converting to gross m³ per acre and rounding up. Enter only the additional unmet water requirement after effective rain and any surplus. Set this to zero to model supply cuts alone. No weather observations are imported automatically.

Shortfall compares water needed for the original acreage under the changed deficit against reduced supply. Margins describe the newly optimized crop mixes. The model holds unit costs, prices and yields constant across water scenarios and shows a separate price and yield downside calculation. No probability is assigned.

With the default example, expect 26, 15 and 6 allocated acres respectively. The severe case leaves 1,800 m³ available and would need another 4,502 m³ to retain the current mix. These figures illustrate the calculation only.

## Financial stress test

After calculating, the financial panel holds the allocated acres fixed. Its price and yield declines start at the planner values. Costs initially stay unchanged. Adjusting these three financial controls only updates the browser simulation. Recalculating resets them. Changing farm inputs hides the old result. The water comparison separately optimizes acreage before planting.

For a repeatable demo, reset the sample plan and set the financial panel to 20% price decline, 15% yield decline and 20% cost increase. The 26 planted acres generate ₹6,16,488 in sales against ₹6,55,200 in expenses, a ₹38,712 loss. The ₹55,200 budget shortfall compares expenses with the ₹6,00,000 budget. The two figures answer different questions.

The panel multiplies each crop's adjusted yield by adjusted price and acreage, then subtracts adjusted costs. The break-even price rounds up to the next paisa when required. It is undefined for zero harvest. The allocation service rounds downside revenue per acre to whole rupees, so its downside margin may differ slightly from the panel, which preserves fractions until display. All output is assumed sold. Costs omitted from your inputs are excluded.

## Compare crop plans

Calculate the default allocation and click Pin as baseline. Change usable irrigation from 3,000 to 1,500 m³ and calculate again. The sample uses the current downside weighting to choose whole acres. The baseline allocates 26 acres and the second plan allocates 10. Base margin falls from ₹3,60,600 to ₹2,30,000. Downside margin falls by ₹6,888. These are hypothetical outputs.

Review Changed assumptions before interpreting differences. For a controlled comparison, change one input at a time. The panel compares the planner's base and downside calculations independently of the financial stress controls. The pinned snapshot lives in memory only. Clear baseline, reset the demo or reload to remove it.

## Export a plan or comparison

Click Export plan CSV after calculating. To save a comparison, pin a baseline, change an input, calculate again and click Export comparison CSV. The downloaded file remains on your device. It does not restore the interactive form. The browser creates the file locally with no extra server request. Review the farm data before sharing it.

Open as UTF-8 with comma separators. Each row shows the section, crop, measure, unit, baseline, current value, numeric change and export timestamp in UTC. Change is current minus baseline. Percentage differences are percentage points. Missing assumptions stay blank. A crop absent from a plan contributes zero acres and zero output. Without a pinned plan the baseline and change columns stay empty.

Only planner results and their assumptions are included. Separate financial stress controls, water scenarios, coordinates, weather records, profile and sign-in details are excluded. After changing an input, calculate again before exporting.

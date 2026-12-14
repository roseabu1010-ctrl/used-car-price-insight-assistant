# Test Log

Run at least 10 tests and record the actual result.

| # | Test input / scenario | Expected result | Pass / Fail | Notes |
|---|---|---|---|---|
| 1 | Valid CSV with 150+ rows | Dataset loads | | |
| 2 | Empty CSV | Clear empty-file error | | |
| 3 | CSV missing `price_lakhs` | Missing-column error | | |
| 4 | Duplicate `car_id` | Duplicate-ID error | | |
| 5 | Invalid text in `year` | Numeric-value error | | |
| 6 | Exactly 2 comparable cars | Not enough data | | |
| 7 | 3+ comparables; price within +/-10% median | Fair | | |
| 8 | Price more than 10% above median | High | | |
| 9 | Price more than 10% below median | Low | | |
| 10 | Car with 0 km driven | App handles zero km | | |
| 11 | Missing Groq API key | Clear API-key message | | |
| 12 | Groq API unavailable | Clear API error | | |

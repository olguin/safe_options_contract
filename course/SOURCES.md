# Primary sources and further study

Reviewed September 17, 2026. Lessons are original explanations and calculations; links below support contract mechanics, model interpretation, and provider behavior. Provider access, rules, and broker deadlines can change; use current primary documentation for operational decisions.

| Lessons | Primary reference | Use |
|---|---|---|
| 00–08, 16 | [OCC options disclosure document](https://www.theocc.com/company-information/documents-and-archives/options-disclosure-document) | Standardized contracts and their exercise/assignment risks |
| 03–15 | [OIC strategy directory](https://www.optionseducation.org/strategies/all-strategies-en) | Compare calls, puts, hedges, verticals, volatility combinations, and calendars |
| 06 | [OIC covered calls](https://www.optionseducation.org/strategies/all-strategies/covered-call-buy-write) | Share coverage, capped upside, remaining downside |
| 07 | [OIC cash-secured puts](https://www.optionseducation.org/strategies/all-strategies/cash-secured-put) | Stock acquisition obligation and premium economics |
| 05, 16 | [OIC exercising options](https://www.optionseducation.org/optionsoverview/exercising-options) | American exercise and holder choices |
| 05, 16 | [OIC assignment FAQ](https://www.optionseducation.org/referencelibrary/faq/options-assignment) | Assignment and exercise-by-exception context |
| 06, 16 | [OIC exercise FAQ](https://www.optionseducation.org/referencelibrary/faq/options-exercise) | Dividend timing, closing versus exercising |
| 09, 13 | [OIC advanced concepts](https://www.optionseducation.org/advancedconcepts/getting-started) | Pricing, Greek sensitivities, and volatility interpretation |
| 09, 13 | [OIC volatility and Greeks](https://prd-web.optionseducation.org/advancedconcepts/volatility-the-greeks) | Delta, gamma, theta, and vega definitions |
| 00–02, 18 | [Alpaca historical option data](https://docs.alpaca.markets/us/docs/historical-option-data) | History availability and indicative-feed distinction |
| 00–02, 18 | [Alpaca historical option bars](https://docs.alpaca.markets/us/reference/optionbars) | Actual option transaction aggregates, pagination, interval limits |
| 00–02 | [Alpaca latest option quotes](https://docs.alpaca.markets/us/reference/optionlatestquotes) | Quote fields and OPRA/indicative feeds |
| 00–02 | [Alpaca option contracts](https://docs.alpaca.markets/us/reference/get-options-contracts) | Contract metadata and expiration selection |
| 01, 18 | [Tiingo end-of-day documentation](https://www.tiingo.com/documentation/end-of-day) | Raw and adjusted daily stock observations |
| Setup | [IBKR market data types](https://www.interactivebrokers.com/docs/tws-api/doc/market-data-delayed/introduction) | Live, frozen, delayed, and delayed-frozen requests require honest labels |

The BSM implementation is a European continuous-dividend teaching benchmark. Its known reference values, put-call parity, implied-volatility inversion, and Greek units are checked numerically. It is not an American-option pricing engine. The course's exact expiration payoff arithmetic is independent of the BSM model.

The observed NVDA data belongs to the configured providers and is cached locally under ignored paths. Notebook figures and derived tables retain provenance; consult your provider agreement before redistributing market data outside your permitted use.

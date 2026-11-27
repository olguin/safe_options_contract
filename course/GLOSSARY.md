# Stock options glossary and notation

| Term | Meaning in this course |
|---|---|
| Underlying | The stock an option concerns; NVDA throughout |
| Share | One unit of stock ownership |
| Contract | An option agreement; verified examples cover 100 shares |
| Multiplier | Share-equivalent units per option contract, 100 here |
| Strike, K | Contractual stock purchase/sale price on exercise |
| Expiration | Date the option's contractual life ends |
| DTE | Calendar days from the observation date to expiry |
| Call | Holder's right to buy stock at strike |
| Put | Holder's right to sell stock at strike |
| Long | Own the option/right; positive signed quantity |
| Short | Owe the option obligation; negative signed quantity |
| Premium | Option purchase/sale price, quoted per share here |
| Debit / credit | Cash paid / received; neither automatically equals P/L |
| Buy/sell to open | Establish a new long/short option position |
| Sell/buy to close | Remove an existing long/short option position |
| Exercise | Holder invokes the contractual stock transaction |
| Assignment | Seller is required to fulfill an exercised option |
| American style | Holder can exercise before expiration |
| European style | Holder exercises at expiration; still may trade to close earlier |
| Deliverable | Exact shares/cash/assets exchanged on exercise; adjusted contracts can differ |
| ITM / OTM / ATM | Positive intrinsic value / zero intrinsic value / near the strike |
| Intrinsic value | Immediate exercise value: call max(S−K,0), put max(K−S,0) |
| Extrinsic/time value | Premium above intrinsic; asynchronous references can distort this calculation |
| Bid / ask | Displayed buying / selling price |
| Midpoint | Average bid/ask; not a guaranteed fill |
| Spread (quote) | Ask minus bid |
| Spread (strategy) | A combination of option positions |
| Slippage | Adverse execution price difference relative to the stated reference |
| Volume | Transactions during the observation interval, in contracts for options |
| Open interest | Outstanding option contracts as of the reported clearing date |
| Breakeven | Price where P/L is zero under specified costs and horizon |
| Collateral/reservation | Resources set aside for obligations; distinct from economic loss |
| Maximum loss | Worst P/L under the specified intact-position and horizon assumptions |
| Delta | Local option-price sensitivity to stock price |
| Gamma | Local change in delta per stock-price dollar |
| Theta | Local value change as time passes; displayed per calendar day |
| Vega | Local value change per one volatility percentage point |
| Rho | Local value sensitivity to interest rate; a further pricing-model sensitivity |
| Implied volatility | Model input inferred from an option price |
| Realized volatility | Historical dispersion of stock returns |
| Skew/smile | Variation of inferred IV across strikes |
| Term structure | Variation of inferred IV across expirations |
| Drawdown | Decline from a previous peak within a stated sample |
| Roll | Close an old option and open a replacement; preserve old realized P/L |
| Pin risk | Uncertainty about exercise/assignment and stock exposure near a strike |
| Look-ahead bias | Using information that was unavailable at the historical decision time |
| Selection bias | Drawing conclusions from a sample chosen using outcome-related or later information |
| Paper journal | Recorded hypothetical position and assumptions, not an actual fill |
| Scenario | Hypothetical input/outcome; not an observed market fact |
| BSM | Black–Scholes–Merton European pricing benchmark |
| S0 / ST | Entry stock reference / terminal stock scenario |
| F | Total dollar option fee reserve for the complete position |
| mu / sigma | Assumed return drift / annual volatility in the lognormal scenario model |
| r / q | Assumed continuous interest rate / dividend yield in BSM |

All option premiums are USD per option share; multiply by 100 and signed contract quantity for dollar cash flows. All charts specify their horizon and whether they display observed history, exact expiration scenarios, or model valuations.

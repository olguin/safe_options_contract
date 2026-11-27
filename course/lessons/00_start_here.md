# 00 · Start here: stocks, options, and reproducible research

**Prerequisites:** basic Python variables, functions, and plots. No finance background required. **Time:** 45–60 minutes.

By the end you should be able to identify the asset, the contract, the cash flow, and the data source in an options example. You will also distinguish a market observation from a hypothetical future outcome.

A share is a small ownership interest in a company. Its market price changes when buyers and sellers revise what they will pay. NVDA is NVIDIA's stock symbol. Owning shares does not promise a return. A stock option is a separate, expiring contract whose value depends on that stock. We study exchange-listed stock calls and puts, not employee compensation options.

A **call** gives its owner the right to buy stock at a stated **strike price**; a **put** gives its owner the right to sell stock at that price. A standard US stock option usually represents 100 shares. The quoted **premium** is usually per share, so a $3 quote means $300 for one standard contract. The course verifies that its examples have the standard 100-share multiplier. Adjusted contracts after corporate actions require different arithmetic and are excluded.

Buying is called going **long**. Selling a contract to establish an obligation is going **short**. Short is a position direction, not a short holding period. An option buyer pays premium for a right; an option seller receives premium in exchange for an obligation. Neither side receives free money.

The curriculum first teaches the four building blocks, then combines them into stock hedges and option spreads, then studies time, volatility, execution, and evidence. More legs do not automatically reduce risk: a spread may reduce expiration loss while introducing assignment and liquidity problems. We compare explicit tradeoffs. Swaps and futures are outside this course.

## Our laboratory contract

The setup cell below loads an actual NVDA dataset. A timestamped capture lets you repeat a calculation later. The observations determine entry references; the prices on a payoff chart are **what-if scenarios**, not downloaded future prices.
<!-- code -->
p = book['long_call']
contract = p.legs[0]
table(leg_table(p), 'first_contract')
table(pd.DataFrame([
    ['One stock share', SPOT, 'USD/share'],
    ['100 stock shares', 100*SPOT, 'USD'],
    ['One call premium', contract.premium, 'USD/option share, with assumed slippage'],
    ['One call contract', 100*contract.premium, 'USD before fees'],
]), 'first_units')
<!-- /code -->

## Cash paid is not the same as value earned

For a long call the initial cash flow is negative: you pay the premium. For a short call it is positive, but the contract is a liability. Treating every cash receipt as profit is like treating a loan deposit as income. **Profit and loss (P/L)** measures the change in the value of the entire position after costs.

The plot separates the stock purchase and the option premium. They have different rights, lifetimes, and risk; a cheaper initial price is not proof that the option is better value. A stock has no contractual expiration; a call can lose its whole premium at its expiration.
<!-- code -->
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(['1 NVDA share', '100 NVDA shares', '1 call (100-share contract)'],
       [SPOT, 100*SPOT, 100*contract.premium])
ax.set(ylabel='Initial purchase cost (USD, before fees)', title='Keep shares and contracts in different units')
show(fig, 'units_and_cost')
<!-- /code -->

## Three labels that must survive every calculation

**Observed:** a provider supplied a price with a date/time and a source. **Assumed:** we chose a fee, slippage allowance, interest rate, or future stock scenario. **Modeled:** a formula combines observations and assumptions to estimate a value. A model estimate is not another market quote.

Live quotes require appropriate subscriptions and a current session. Historical transaction bars are acceptable for learning but do not contain simultaneous bid/ask prices. The price at which the last trade occurred may be unavailable to you. This course never fills missing bid/ask fields with a fake spread. Instead, it labels hypothetical entry assumptions separately.
<!-- code -->
table(chain.groupby(['expiry', 'type']).agg(contracts=('symbol', 'count'),
      first_observation=('observed_at', 'min'), last_observation=('observed_at', 'max')), 'coverage')
print('Provider attempts:', bundle['attempts'])
print('Scope:', bundle['scope'])
<!-- /code -->

## Exercise · Think in units before using a formula

Change `CONTRACTS` below from 1 to 3. Predict the total premium and the share-equivalent deliverable. Does paying for three calls mean you already own 300 shares? Write your answer first. Then explain why the source's capture time can be later than its observation date.
<!-- code -->
CONTRACTS = 3
my_total_premium = CONTRACTS * 100 * contract.premium
my_deliverable_shares = CONTRACTS * 100
print({'premium_USD_before_fees': my_total_premium, 'share_deliverable_if_exercised': my_deliverable_shares})
assert my_deliverable_shares == 300
<!-- /code -->

<details><summary>Worked solution and mastery check</summary>

Three contracts cost three times the displayed one-contract premium and concern 300 shares. You own contracts, not those shares. Exercising a long call generally requires additional cash equal to strike × 300. Capture time tells you when we retrieved the data; observation time tells you when the provider measured it. Explain this distinction without using the words “real time” ambiguously before continuing.

</details>

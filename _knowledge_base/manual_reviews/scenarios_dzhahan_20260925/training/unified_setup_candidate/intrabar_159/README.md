# Scenario 159: minute-history verification

Verified WLDUSDT linear, 2026-04-11 17:00-18:00 UTC using the existing read-only BybitHistoryClient. All 60 closed minutes are present, without gaps. Their OHLC aggregate exactly matches the original H1: 0.2897 / 0.2900 / 0.2865 / 0.2884. The original history and labels were preserved.

After confirmation at 17:00 UTC, the configured entry zone is **0.28795493460458693-0.28824231477884293** (0.2-0.3% above the supplied level).

- The first minute whose range reaches this zone is **17:03-17:04 UTC**. Its low is **0.2882**, inside the zone. The minute history does not expose the exact time of that low.
- The first actual open/close observation in the zone is the **17:07-17:08 minute close, 0.2881**, available by **17:08 UTC**. The next minute opens at the same price.
- Supplying that observation to the existing confirmation/proximity branch triggers entry readiness at 17:08. No future H1 colour or closing price is used. This verifies the explicit branch; automatic setup selection is tested separately.

Minute OHLC establishes a historical price observation, not a filled order. Bid/ask, liquidity, commission and slippage remain unverified. The first low proves the zone was visited earlier than the conservative 17:08 open/close observation.

The public fetch succeeded after network escalation; the sandbox attempt was blocked with WinError 10013. No credentials or alternate-market fallback were used. Data, request parameters, response hashes, original/new cache hashes, coverage checks and the observed event are saved in [audit.json](audit.json), [minute_history.json](minute_history.json), and the dedicated cache subdirectory. API: https://bybit-exchange.github.io/docs/v5/market/kline

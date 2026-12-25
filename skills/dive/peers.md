# Peer comparison

1. Resolve each listing, economic issuer and primary operating segment. Keep local classification codes with the source and date. Consult [the comparison guide](../../docs/industries/README.md).
2. Retrieve financial statements once per issuer. Reconcile accounting treatments, dates, capital structure and ratio definitions. Exclude incomparable issuers and explain why.
3. Run `industry_benchmark` with the target and other issuers. Report metric definitions, currency basis, n, median, interquartile range, raw percentile and exclusions. Suppress quartiles and rank with fewer than three valid peers.
4. Explain the operating driver of the gap. Only then carry a justified range into valuation. Disclose missing inputs and keep regulatory requirements distinct from peer statistics.

Use `peer_universe(ticker, markets)` for covered bank and auto listings. Collapse A/H shares before counting issuers. For historical US or mainland auto margins or capex ratios, `benchmark_history(ticker, metric, years)` already fetches the annual tables. Label this current-cohort comparison as retrospective and single-source. For other analyses, keep the manual comparison path above.

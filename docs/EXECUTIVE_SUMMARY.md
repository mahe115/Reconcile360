# Synthetic operations review

Six local batches yielded 15,500 primary gateway records and 3,100 engine cases. 2,053 were reconciled (66.23%). The remaining cases include legitimate no-action and review outcomes. 13,884 payment attempts including the secondary feed totalled ₹538,287,319.00. This volume includes retries and failed payments.

The combined review queue contains **1,840 findings**. Gross suspected exposure was **₹36,571,995.04**. Another **₹84,006,109.05** requires attribution. Confirmed loss and recovered funds were both zero at review time. No recovery history has been invented.

|Control|Findings|Gross exposure|
|---|---:|---:|
|Eligible events without settlement|191|₹12,446,132.64|
|Missing bank credit|114|₹7,644,257.40|
|Cancelled with outstanding payment|130|₹5,160,221.20|
|Repeated bank credits|78|₹4,655,920.27|
|Excess payment captures|131|₹4,590,800.09|

Start with settlement traces and bank confirmations. Compare UTRs before escalating missing credits. For cancelled orders, check refund completion and contact fulfilment before initiating another refund. Keep the 348 ambiguous refund cases in review. The 146 fee and tax variances total only ₹76.70, so investigate rate configuration collectively before assigning each to an analyst.

This scenario is designed for testing. Frequencies, overlaps and case amounts cannot estimate a company's loss rate or expected savings. Business users should approve local tolerances, merchant calendars and materiality before operational use.

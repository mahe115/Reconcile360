# Data flow and contracts
Five files feed load_batch. Ledger keyed by event_id (positive paise, direction by event_type), detail by detail_id (signed gross less fee and tax equals net), summary by settlement_id (gross less refunds, fees and tax), bank by bank_row_id grouped by UTR, pricing by payment method in basis points. See headers below. Refunds share txn_id with a parent payment. Blank references on anonymous refund lines are intentional. Configuration and metadata describe synthesis.

Only case_id and pipe-delimited record memberships cross into case assembly from answer_key_cases. answer_key_allocations is for scoring. Claims identify detail, event and settlement. Dispositions carry category, reasons, confidence and exposure. Journal logs claims, abstentions, rejections and case dispositions. Exceptions CSV includes only EXCEPTION and ABSTAIN ordered by decreasing paise then case ID. Dashboard and console compare against ground truth. Throughput in controller counts ledger, unique lines and summaries.

## Source headers
- answer_key_allocations.csv event_id,settlement_id,bank_row_id
- answer_key_cases.csv case_id,scenario,expected_outcome,settlement_ids,bank_row_ids,event_ids,expected_exception_category,notes
- bank_statement.csv bank_row_id,utr,posted_at,credit_amount_paise,currency,narration,bank_ref
- batch_config.csv batch_id,seed,family,n_gateway_events,n_cases,generated_at
- gateway_ledger.csv event_id,event_type,txn_id,order_id,amount_paise,currency,status,created_at,method,description
- pricing_rules.csv method,fee_rate_bps,gst_rate_bps
- settlement_detail.csv detail_id,settlement_id,event_id,line_type,gross_effect_paise,fee_paise,tax_paise,net_effect_paise,settled_at,currency,reference_text
- settlement_summary.csv settlement_id,utr,settlement_date,gross_payment_paise,refund_paise,fee_paise,tax_paise,net_amount_paise,line_count,currency,status

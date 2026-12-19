-- Each query operates at one grain. All monetary values in paise.
WITH m AS (
 SELECT LEFT(occurred,7) period, COUNT_BIG(*) attempts, SUM(amount) volume,
 SUM(CASE WHEN status IN ('PROCESSED','CAPTURED') THEN amount ELSE 0 END) captured
 FROM analytics.Payments GROUP BY LEFT(occurred,7))
SELECT *, AVG(CONVERT(decimal(20,2),volume)) OVER(ORDER BY period ROWS 2 PRECEDING) rolling_3m,
 captured-LAG(captured) OVER(ORDER BY period) change_paise FROM m
GO
SELECT channel,COUNT(*) attempts,AVG(CASE WHEN status IN ('PROCESSED','CAPTURED') THEN 1.0 ELSE 0.0 END) success_rate,
 SUM(CASE WHEN matched=0 AND status IN ('PROCESSED','CAPTURED') THEN amount ELSE 0 END) unmatched
 FROM analytics.Payments GROUP BY channel
GO
SELECT batch,COUNT(*) cases,AVG(CASE WHEN outcome='RECONCILED' THEN 1.0 ELSE 0.0 END) reconciled_share,
 SUM(CASE WHEN outcome='ABSTAIN' THEN 1 ELSE 0 END) reviews
 FROM gold.FactReconciliation GROUP BY batch
GO
SELECT batch,COUNT(*) breaks,SUM(delta) signed_delta,SUM(ABS(delta)) absolute_delta
 FROM analytics.SettlementControl WHERE delta<>0 GROUP BY batch
GO
WITH amounts AS (SELECT order_key,
 SUM(CASE WHEN kind='PAYMENT' THEN amount ELSE 0 END) paid,
 SUM(CASE WHEN kind='REFUND' THEN amount ELSE 0 END) refunded
 FROM silver.GatewayEvents WHERE status IN ('CAPTURED','PROCESSED') GROUP BY order_key)
SELECT o.merchant,SUM(refunded)*1.0/NULLIF(SUM(paid),0) refund_ratio,
 SUM(CASE WHEN refunded>paid THEN 1 ELSE 0 END) excess_orders,
 SUM(CASE WHEN paid>amount THEN 1 ELSE 0 END) overpaid
 FROM amounts a JOIN gold.FactOrders o ON a.order_key=o.id GROUP BY o.merchant
GO
SELECT LEFT(occurred,7) period,COUNT(*) payments,
 AVG(CONVERT(decimal(12,3),DATEDIFF(day,occurred,settled))) mean_calendar_days
 FROM analytics.Payments p JOIN gold.Allocations a ON p.id=a.event_key
 JOIN gold.FactSettlements s ON s.id=a.settlement_key GROUP BY LEFT(occurred,7)
GO
SELECT LEFT(created,7) period,department,COUNT(*) cases,AVG(age_hours*1.0) age_hours,
 1-AVG(breach*1.0) sla_met,SUM(exposure) detected,SUM(loss) confirmed,SUM(recovered) recovered,
 SUM(recovered)*1.0/NULLIF(SUM(loss),0) recovery_rate FROM analytics.Operations GROUP BY LEFT(created,7),department
GO
WITH reasons AS (SELECT COALESCE(cause,category) reason,COUNT(*) frequency,SUM(exposure) exposure
 FROM analytics.Operations GROUP BY COALESCE(cause,category))
SELECT *,SUM(exposure) OVER(ORDER BY exposure DESC,reason ROWS UNBOUNDED PRECEDING)*1.0/
 NULLIF(SUM(exposure) OVER(),0) cumulative_share FROM reasons
GO
SELECT TOP (20) id,category,department,exposure,age_hours FROM analytics.Operations
 WHERE resolved IS NULL ORDER BY exposure DESC,id
GO
SELECT source,SUM(received) received,SUM(accepted) accepted,SUM(repeats) duplicate_rows,SUM(rejected) rejected,
 SUM(received-accepted-repeats-rejected) unexplained FROM audit.DataQualityResults GROUP BY source
GO
SELECT batch,events,elapsed_ms,events*1000.0/NULLIF(elapsed_ms,0) events_per_sec FROM audit.PipelineRuns
GO
SELECT LEFT(created,7) period,merchant,COUNT(*) duplicate_cases,SUM(exposure) excess
 FROM analytics.Operations WHERE rule_id='REC-001' GROUP BY LEFT(created,7),merchant
GO
SELECT batch,source,COUNT_BIG(*) raw_count FROM bronze.RawRecords GROUP BY batch,source
GO
SELECT batch,COUNT(*) orders,COUNT(invoice)*1.0/NULLIF(COUNT(*),0) delivered_invoice_completeness
 FROM gold.FactOrders WHERE status='Delivered' GROUP BY batch

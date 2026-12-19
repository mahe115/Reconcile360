CREATE OR ALTER VIEW analytics.Payments AS
SELECT e.id,e.batch,e.order_key,e.channel,e.amount,e.status,e.occurred,e.origin,o.merchant,
CASE WHEN a.event_key IS NULL THEN 0 ELSE 1 END AS matched
FROM silver.GatewayEvents e JOIN gold.FactOrders o ON o.id=e.order_key
LEFT JOIN gold.Allocations a ON a.event_key=e.id WHERE e.kind='PAYMENT'
GO
CREATE OR ALTER VIEW analytics.Refunds AS
SELECT id,batch,order_key,amount,occurred,txn FROM silver.GatewayEvents WHERE kind='REFUND'
GO
CREATE OR ALTER VIEW analytics.SettlementControl AS
WITH b AS (SELECT batch,utr,SUM(credit) credit,COUNT_BIG(*) credits FROM gold.FactBankTransactions GROUP BY batch,utr)
SELECT s.*,COALESCE(b.credit,0)-s.net AS delta,COALESCE(b.credits,0) AS credits
FROM gold.FactSettlements s LEFT JOIN b ON s.batch=b.batch AND s.utr=b.utr
GO
CREATE OR ALTER VIEW analytics.Operations AS
SELECT c.*,r.category,r.action,
DATEDIFF(hour,c.created,COALESCE(c.resolved,SYSUTCDATETIME())) AS age_hours,
CASE WHEN COALESCE(c.resolved,CONVERT(varchar(33),SYSUTCDATETIME(),126))>c.deadline THEN 1 ELSE 0 END breach
FROM gold.ExceptionCases c JOIN audit.BusinessRules r ON r.id=c.rule_id
GO
CREATE OR ALTER PROCEDURE analytics.DepartmentSummary @batch varchar(110) AS
BEGIN
SET NOCOUNT ON
SET XACT_ABORT ON
BEGIN TRY
 BEGIN TRAN
 SELECT department,COUNT_BIG(*) cases,SUM(exposure) exposure,SUM(breach) breaches
 INTO #queue FROM analytics.Operations WHERE batch=@batch GROUP BY department
 SELECT *,DENSE_RANK() OVER(ORDER BY exposure DESC) AS priority FROM #queue
 COMMIT
END TRY
BEGIN CATCH
 IF XACT_STATE()<>0 ROLLBACK;
 THROW
END CATCH
END

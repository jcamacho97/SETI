
SELECT
BackendLog.serviceOperation,
substring(BackendLog.REQUEST,
charindex('<PAYMENT_AMOUNT>',BackendLog.request)+len('<PAYMENT_AMOUNT>'),
IIF(charindex('</PAYMENT_AMOUNT>',BackendLog.request) - (charindex('<PAYMENT_AMOUNT>',BackendLog.request)+ len('<PAYMENT_AMOUNT>')) > 0,
charindex('</PAYMENT_AMOUNT>',BackendLog.request) - (charindex('<PAYMENT_AMOUNT>',BackendLog.request)+ len('<PAYMENT_AMOUNT>')),0) ) Monto_PaymentAmount,

substring(BackendLog.REQUEST,
charindex('<AMOUNT>',BackendLog.request)+len('<AMOUNT>'),
IIF(charindex('</AMOUNT>',BackendLog.request) - (charindex('<AMOUNT>',BackendLog.request)+ len('<AMOUNT>')) > 0,
charindex('</AMOUNT>',BackendLog.request) - (charindex('<AMOUNT>',BackendLog.request)+ len('<AMOUNT>')),0) ) Monto_Amount,

substring(BackendLog.REQUEST,
charindex('<TOTAL_PAYMENT>',BackendLog.request)+len('<TOTAL_PAYMENT>'),
IIF(charindex('</TOTAL_PAYMENT>',BackendLog.request) - (charindex('<TOTAL_PAYMENT>',BackendLog.request)+ len('<TOTAL_PAYMENT>')) > 0,
charindex('</TOTAL_PAYMENT>',BackendLog.request) - (charindex('<TOTAL_PAYMENT>',BackendLog.request)+ len('<TOTAL_PAYMENT>')),0) ) Monto_TotalPayment,

substring(BackendLog.REQUEST,
charindex('<DEBTOR_CODE>',BackendLog.request)+len('<DEBTOR_CODE>'),
IIF(charindex('</DEBTOR_CODE>',BackendLog.request) - (charindex('<DEBTOR_CODE>',BackendLog.request)+ len('<DEBTOR_CODE>')) > 0,
charindex('</DEBTOR_CODE>',BackendLog.request) - (charindex('<DEBTOR_CODE>',BackendLog.request)+ len('<DEBTOR_CODE>')),0) ) Debtor,

substring(BackendLog.REQUEST,
charindex('<DEBTOR_NAME>',BackendLog.request)+len('<DEBTOR_NAME>'),
IIF(charindex('</DEBTOR_NAME>',BackendLog.request) - (charindex('<DEBTOR_NAME>',BackendLog.request)+ len('<DEBTOR_NAME>')) > 0,
charindex('</DEBTOR_NAME>',BackendLog.request) - (charindex('<DEBTOR_NAME>',BackendLog.request)+ len('<DEBTOR_NAME>')),0) ) DEBTOR_NAME,
--charindex('<DEBTOR_NAME>',BackendLog.request)+len('<DEBTOR_NAME>'),
--(charindex('</DEBTOR_NAME>',BackendLog.request)) - (charindex('<DEBTOR_NAME>',BackendLog.request)+ len('<DEBTOR_NAME>')), BackendLog.request,

substring(BackendLog.Response,
charindex('<successIndicator>',BackendLog.Response)+len('<successIndicator>'),
IIF(charindex('</successIndicator>',BackendLog.Response) - (charindex('<successIndicator>',BackendLog.Response)+ len('<successIndicator>')) > 0,
charindex('</successIndicator>',BackendLog.Response) - (charindex('<successIndicator>',BackendLog.Response)+ len('<successIndicator>')),0) ) INDICATOR,

substring(BackendLog.REQUEST,
charindex('<SourceBank>',BackendLog.request)+len('<SourceBank>'),
IIF(charindex('</SourceBank>',BackendLog.request) - (charindex('<SourceBank>',BackendLog.request)+ len('<SourceBank>')) > 0,
charindex('</SourceBank>',BackendLog.request) - (charindex('<SourceBank>',BackendLog.request)+ len('<SourceBank>')),0) ) SourceBank,

substring(BackendLog.REQUEST,
charindex('<PAYMENT_CURRENCY>',BackendLog.request)+len('<PAYMENT_CURRENCY>'),
IIF(charindex('</PAYMENT_CURRENCY>',BackendLog.request) - (charindex('<PAYMENT_CURRENCY>',BackendLog.request)+ len('<PAYMENT_CURRENCY>')) > 0,
charindex('</PAYMENT_CURRENCY>',BackendLog.request) - (charindex('<PAYMENT_CURRENCY>',BackendLog.request)+ len('<PAYMENT_CURRENCY>')),0) ) PAYMENT_CURRENCY,

substring(BackendLog.REQUEST,
charindex('<CURRENCY>',BackendLog.request)+len('<CURRENCY>'),
IIF(charindex('</CURRENCY>',BackendLog.request) - (charindex('<CURRENCY>',BackendLog.request)+ len('<CURRENCY>')) > 0,
charindex('</CURRENCY>',BackendLog.request) - (charindex('<CURRENCY>',BackendLog.request)+ len('<CURRENCY>')),0) ) CURRENCY,

----------   SERVICIO NUEVO PayTaxesBulletins   -------------------------
substring(BackendLog.REQUEST,
charindex('<BulletinTotalAmount>',BackendLog.request)+len('<BulletinTotalAmount>'),
IIF(charindex('</BulletinTotalAmount>',BackendLog.request) - (charindex('<BulletinTotalAmount>',BackendLog.request)+ len('<BulletinTotalAmount>')) > 0,
charindex('</BulletinTotalAmount>',BackendLog.request) - (charindex('<BulletinTotalAmount>',BackendLog.request)+ len('<BulletinTotalAmount>')),0) ) BULLET_AMOUNT,

substring(BackendLog.Response,
charindex('<Status>',BackendLog.Response)+len('<Status>'),
IIF(charindex('</Status>',BackendLog.Response) - (charindex('<Status>',BackendLog.Response)+ len('<Status>')) > 0,
charindex('</Status>',BackendLog.Response) - (charindex('<Status>',BackendLog.Response)+ len('<Status>')),0) ) BULLET_STATUS
-------------------------------------------------------------------------
INTO #TEMP2
from [HN_Ficohsa_ICBanking_Log_2026].[dbo].[BackendLog_05] as BackendLog
where BackendLog.LogDate >= convert(datetime,'2026/05/01',101)
  and BackendLog.LogDate   <   convert(datetime,'2026/06/01',101)
and BackendLog.serviceOperation IN ('PayTaxesBulletins')
and BackendLog.BackendLogStatusId = 0;


--- QUITAR ULTIMOS DOS FILTROS PARA DWH
---------------------------------------------------------------------------------------------------------------------------------------------------

SELECT 
serviceOperation,
INDICATOR,
BULLET_STATUS,
SourceBank,
PAYMENT_CURRENCY,
CURRENCY,
SUM(CAST(Monto_PaymentAmount AS FLOAT)) AS Monto_PaymentAmount,
SUM(CAST(Monto_Amount AS FLOAT)) AS Monto_Amount,
SUM(CAST(Monto_TotalPayment AS FLOAT)) AS Monto_TotalPayment,
SUM(CAST(BULLET_AMOUNT AS FLOAT)) AS Monto_BulletIns,
COUNT(serviceOperation) AS TRANSACCIONES
FROM #TEMP2
WHERE SourceBank = 'HN01'			--- QUITAR FILTRO PARA D
GROUP BY 
serviceOperation,
INDICATOR,
BULLET_STATUS,
SourceBank,
PAYMENT_CURRENCY,
CURRENCY


DROP TABLE #TEMP2











--select top 10 BackendLog.Response from [dbo].[BackendLog_12] as BackendLog where BackendLog.serviceOperation = 'PagoMultipleRecaudo'
--and BackendLog.BackendLogStatusId = 0;


--select * from [HN_Ficohsa_ICBanking_Log_2021].[dbo].[BackendLog_06] where serviceOperation = 'PagoRecaudo'


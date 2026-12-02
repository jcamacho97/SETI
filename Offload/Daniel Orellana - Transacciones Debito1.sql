select 
datein Fecha,
substr(to_char(TIMEIN,'000000'),1,3)||':'||
       substr(to_char(TIMEIN,'000000'),4,2)||':'||
       substr(to_char(TIMEIN,'000000'),6,2) HORA,
       trace,
       auth_id autorizador,
       pan,
     acctid1 cuenta,
                     prcode proccesing_code,
decode(REPLACE(prcode,' ','')
,'0','Compra'
,'1000','Compra'
,'2000','Compra'
,'3000','Compra'
,'4000','Compra'
,'200000','Reembolso rapido'
,'201000','Reembolso rapido'
,'202000','Reembolso rapido'
,'203000','Reembolso rapido'
,'260000','Visa Fast Funds'
,'141000','Retiro Multimoneda'
,'142000','Retiro Multimoneda'
,'10000','Retiro'
,'11000','Retiro'
,'12000','Retiro'
,'13000','Retiro'
,'14000','Retiro'
,'180000','Credito Anticipo'
,'181000','Credito Anticipo'
,'182000','Credito Anticipo'
,'141010','Retiro'
,'142020','Retiro'
,'141020','Retiro'
,'142010','Retiro'
,'310000','Consulta'
,'311010','Consulta'
,'311000','Consulta'
,'312000','Consulta'
,'313000','Consulta'
,'350000','Consulta anticipo'
,'351000','Consulta anticipo'
,'352000','Consulta anticipo'
,'391001','Ultimos movimientos'
,'392001','Ultimos movimientos'
,'401010','Transferencias'
,'401020','Transferencias'
,'402010','Transferencias'
,'402020','Transferencias'
,'411010','Transferencias'
,'411020','Transferencias'
,'412010','Transferencias'
,'412020','Transferencias'
,'880001','Consulta Enee'
,'881001','Consulta Enee'
,'882001','Consulta Enee'
,'880002','Consulta Hondutel'
,'881002','Consulta Hondutel'
,'882002','Consulta Hondutel'
,'880003','Consulta Tigo'
,'881003','Consulta Tigo'
,'882003','Consulta Tigo'
,'890001','Pago Enee'
,'891001','Pago Enee'
,'892001','Pago Enee'
,'890002','Pago Hondutel'
,'891002','Pago Hondutel'
,'892002','Pago Hondutel'
,'890003','Pago Tigo'
,'891003','Pago Tigo'
,'892003','Pago Tigo'
,'890006','Recarga Tigo'
,'891006','Recarga Tigo'
,'892006','Recarga Tigo'
,'890008','Recarga Claro'
,'891008','Recarga Claro'
,'892008','Recarga Claro'
,'891010','Paquetes Tigo/Claro'
,'151000','BONO(TENGO)'
,'152000','BILLETERA(TENGO)') Detalle_processing_code,
txnamt2/100 monto,
cur_tran moneda,
       merchant codigo_Merchan_type,
acc_ident,
acc_termid,
acceptorname ubicacion,
respcode Codigo_Respuesta,
decode(respcode,
0,'Transaccion  Aprobada'              
,1,'Refer to card issuer'              
,3,'Invalid merchant'                   
,5,'Do not honor'                       
,8,'Honor with id only'                 
,10,'Partial dispense'                   
,11,'Format error'                       
,12,'Invalid message'                    
,13,'Invalid dollar amount'              
,14,'Invalid card number'                
,17,'Customer cancelled'                 
,20,'Invalid response from ATM'          
,21,'No action taken'                    
,22,'Hardware error at ATM'              
,24,'No file update allowed'             
,25,'Record not found in file'           
,26,'Duplicate record on file'           
,28,'Record or file locked'              
,29,'Other problem, action not done'     
,30,'Format error'                       
,31,'Invalid acquirer institution'       
,33,'Card expired (CAPTURE)'             
,39,'No credit account'                  
,40,'Invalid Function'                   
,41,'Lost card'                          
,43,'Card is Hot-Stolen'                 
,51,'Insufficient funds'                 
,54,'Expired Card - Do not capture'      
,55,'Invalid PIN - retry'                
,56,'Card holder not on file'            
,57,'Txn not allowed for card'           
,58,'Txn not allowed in terminal'        
,61,'Exceeds withdrawal limit'           
,62,'Restricted card'                    
,63,'Invalid MAC'                        
,64,'Invalid original amount'            
,65,'Number of withdrawal exceeded'      
,67,'Force capture of card'              
,75,'PIN retries exceeded'               
,76,'Invalid interchange amount'         
,77,'Invalid business date'              
,78,'Deactivated card'                   
,79,'Invalid Account'                    
,80,'Transaction denied'                 
,81,'Cancelled card'                    
,82,'No ack from ATM'                    
,83,'No host'                            
,84,'Issuer down and stfwd not allowed'  
,85,'Invalid originator processor'       
,86,'Not allowed on device'              
,87,'PIN key sync error'                 
,88,'MAC key sync error'                 
,89,'External switch decline'            
,90,'Cutoff in process'                  
,91,'Message time out'                   
,92,'Issuer not found'                   
,94,'Possible duplicated transaction'    
,96,'Internal switch error'              
,97,'Key exchange in process'            
,98,'Switch considers originator down'   
,99,'Invalid Auth Number'                
,300,'Invalid CVV'                        
,7,'Possible Fraud'                     
,32,'Partial Dispense'                   
,93,'Violation of Law'                   
,301,'Invalid CVV2'                       
,52,'INVALID ACCOUNT'                    
,53,'No Checking Account'                
,100,'Unmatched Transaction Response'     
,101,'Valid Unmatched Transaction Respons'
,163,'Formatter detected MAC Error'       
,188,'Formatter detected MAC Error'       
,600,'No hay pagos de Servicios Pendiente'
,601,'Cuenta Bloqueada'                   
,602,'Cuenta Vigilada'                    
,9,'Possible Warning'                   
,6,'INTERNAL ERROR'                     
,68,'RESPCODE 68 (WE DONT SET THIS)'     
,151,'ALREADY OPEN'                       
,152,'ALREADY CLOSED'                     
,153,'OUT OF BALANCE'                     
,161,'Invalid Reference Number'           
,164,'Error Mecanico en Cajero'           
,500,'File has no balance info',respcode) Detalla_Codigo_Respuesta,
decode(acqinst,879,'Banet',
              3000,'Atlantida',
              3001,'Atlantida',
              4000,'Visa',
              5000,'Mastercar',
              6000,'Tengo',
              7000,'BI',
              7005,'Avanz',
              7006,'BDF',
              8000,'Ficohsa HN',
              8005,'Banpais',
              8006,'Ficohsa PA',
              8007,'Ficohsa GT',
              8008,'Ficohsa NI',
              258000,'VASA','Desconocido') Red_adquirente,
decode(issinst,879,'Banet',
              3000,'Atlantida',
              3001,'Atlantida',
              4000,'Visa',
              5000,'Mastercar',
              6000,'Tengo',
              7000,'BI',
              7005,'Avanz',
              7006,'BDF',
              8000,'Ficohsa HN',
              8005,'Banpais',
              8006,'Ficohsa PA',
              8007,'Ficohsa GT',
              8008,'Ficohsa NI',
              258000,'VASA','Desconocido') Red_Emisor,terminal_country pais,
              pos_entry_mode modo_entrada
from itxn
where capdate  between '19-may-2020' and '20-may-2020'
and datein ='19-may-2020'
and timein between 090000 and 100000
and substr(prcode,1,2) not in (97,37,22)
and status in (210,110,0)

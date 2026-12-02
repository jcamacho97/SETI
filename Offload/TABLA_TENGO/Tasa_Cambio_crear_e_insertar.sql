-- Tasa de cambio (compra) al cierre de cada mes. Origen: TABLA_TENGO\Tasa_Cambio.xlsx (hoja FX).
-- Spark SQL / Delta. Los nombres van calificados con el lakehouse bronze (lh_canales_offload_bronze_dev) porque el lakehouse
-- predeterminado del notebook es silver. Quedan: lh_canales_offload_bronze_dev.tasa_cambio.tasa_cambio_compra

CREATE SCHEMA IF NOT EXISTS lh_canales_offload_bronze_dev.tasa_cambio;

CREATE TABLE IF NOT EXISTS lh_canales_offload_bronze_dev.tasa_cambio.tasa_cambio_compra (
    fecha       DATE           COMMENT 'Ultimo dia del mes',
    nombre_dia  STRING         COMMENT 'Nombre del dia en ingles',
    compra      DECIMAL(10,4)  COMMENT 'Tasa de compra HNL por USD'
) USING DELTA;

-- Si se vuelve a correr el script, vaciar antes para no duplicar filas:
-- TRUNCATE TABLE lh_canales_offload_bronze_dev.tasa_cambio.tasa_cambio_compra;

INSERT INTO lh_canales_offload_bronze_dev.tasa_cambio.tasa_cambio_compra (fecha, nombre_dia, compra) VALUES
    (DATE'2023-01-31', 'Tuesday', 24.5596),
    (DATE'2023-02-28', 'Tuesday', 24.5684),
    (DATE'2023-03-31', 'Friday', 24.5805),
    (DATE'2023-04-30', 'Sunday', 24.5541),
    (DATE'2023-05-31', 'Wednesday', 24.5724),
    (DATE'2023-06-30', 'Friday', 24.5932),
    (DATE'2023-07-31', 'Monday', 24.5773),
    (DATE'2023-08-31', 'Thursday', 24.6063),
    (DATE'2023-09-30', 'Saturday', 24.6419),
    (DATE'2023-10-31', 'Tuesday', 24.6752),
    (DATE'2023-11-30', 'Thursday', 24.6563),
    (DATE'2023-12-31', 'Sunday', 24.6513),
    (DATE'2024-01-31', 'Wednesday', 24.6485),
    (DATE'2024-02-29', 'Thursday', 24.6755),
    (DATE'2024-03-31', 'Sunday', 24.6648),
    (DATE'2024-04-30', 'Tuesday', 24.68),
    (DATE'2024-05-31', 'Friday', 24.687),
    (DATE'2024-06-30', 'Sunday', 24.7393),
    (DATE'2024-07-31', 'Wednesday', 24.7337),
    (DATE'2024-08-31', 'Saturday', 24.7588),
    (DATE'2024-09-30', 'Monday', 24.8455),
    (DATE'2024-10-31', 'Thursday', 24.9661),
    (DATE'2024-11-30', 'Saturday', 25.1766),
    (DATE'2024-12-31', 'Tuesday', 25.3731),
    (DATE'2025-01-31', 'Friday', 25.5063),
    (DATE'2025-02-28', 'Friday', 25.5893),
    (DATE'2025-03-31', 'Monday', 25.6225),
    (DATE'2025-04-30', 'Wednesday', 25.7827),
    (DATE'2025-05-31', 'Saturday', 25.9805),
    (DATE'2025-06-30', 'Monday', 26.1194),
    (DATE'2025-07-31', 'Thursday', 26.2099),
    (DATE'2025-08-31', 'Sunday', 26.0334),
    (DATE'2025-09-30', 'Tuesday', 26.1696),
    (DATE'2025-10-31', 'Friday', 26.2944),
    (DATE'2025-11-30', 'Sunday', 26.3178),
    (DATE'2025-12-31', 'Wednesday', 26.3737),
    (DATE'2026-01-31', 'Saturday', 26.4491),
    (DATE'2026-02-28', 'Saturday', 26.4932),
    (DATE'2026-03-31', 'Tuesday', 26.5631),
    (DATE'2026-04-30', 'Thursday', 26.5988),
    (DATE'2026-05-31', 'Sunday', 26.6608),
    (DATE'2026-06-30', 'Tuesday', 26.7183),
    (DATE'2026-07-31', 'Friday', 26.7935),
    (DATE'2026-08-31', 'Monday', 26.8661),
    (DATE'2026-09-30', 'Wednesday', 26.8937),
    (DATE'2026-10-31', 'Saturday', 26.9107);

-- Control: debe dar 46 filas, del 2023-01-31 al 2026-10-31
SELECT COUNT(*) AS filas, MIN(fecha) AS desde, MAX(fecha) AS hasta FROM lh_canales_offload_bronze_dev.tasa_cambio.tasa_cambio_compra;

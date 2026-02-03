-- Carga incremental bronze.roofing por ATTOMID e EffectiveDate.
-- 1) Garante que a tabela existe (estrutura do parquet).
CREATE TABLE IF NOT EXISTS bronze.roofing AS SELECT * FROM read_parquet('{{ params.path }}') LIMIT 0;

-- 2) Insere apenas linhas novas (ATTOMID, EffectiveDate) que ainda não estão em bronze.roofing.
INSERT INTO bronze.roofing
SELECT * FROM read_parquet('{{ params.path }}') p
WHERE NOT EXISTS (
    SELECT 1 FROM bronze.roofing b
    WHERE b.ATTOMID IS NOT DISTINCT FROM p.ATTOMID
      AND b.EffectiveDate IS NOT DISTINCT FROM p.EffectiveDate
) and p.EffectiveDate > (SELECT max(EffectiveDate) FROM bronze.roofing);

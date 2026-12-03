CREATE TABLE exhibit_accessions (
    accession_id BIGINT PRIMARY KEY,
    accession_code VARCHAR(40) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    INDEX accessions_by_code (accession_code)
);

SELECT accession_id, accession_code
FROM exhibit_accessions
WHERE accession_code LIKE 'OCEAN-%'
ORDER BY accession_code, accession_id
LIMIT 25;

CREATE TABLE exhibits (
    exhibit_id BIGINT PRIMARY KEY,
    accession_code VARCHAR(60) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    accession_suffix VARCHAR(60) CHARACTER SET ascii COLLATE ascii_bin
        GENERATED ALWAYS AS (REVERSE(accession_code)) STORED,
    title VARCHAR(200) NOT NULL,
    INDEX exhibits_accession (accession_code),
    INDEX exhibits_suffix (accession_suffix)
);

SELECT exhibit_id, title
FROM exhibits
WHERE accession_suffix LIKE '6402-%'
ORDER BY exhibit_id
LIMIT 50;

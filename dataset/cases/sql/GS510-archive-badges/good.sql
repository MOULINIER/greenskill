CREATE TABLE dbo.exhibits (
    exhibit_id bigint NOT NULL PRIMARY KEY,
    opened_on date NOT NULL,
    is_published bit NOT NULL,
    archive_badge bit NOT NULL DEFAULT (0)
);
CREATE INDEX exhibits_publication_date ON dbo.exhibits (is_published, opened_on);
GO

UPDATE dbo.exhibits
SET archive_badge = 1
WHERE is_published = 1
  AND opened_on >= '20060101'
  AND opened_on < '20470101'
  AND archive_badge = 0;

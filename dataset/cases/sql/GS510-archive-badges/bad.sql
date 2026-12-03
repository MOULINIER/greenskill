CREATE TABLE dbo.exhibits (
    exhibit_id bigint NOT NULL PRIMARY KEY,
    opened_on date NOT NULL,
    is_published bit NOT NULL,
    archive_badge bit NOT NULL DEFAULT (0)
);
CREATE INDEX exhibits_publication_date ON dbo.exhibits (is_published, opened_on);
GO

CREATE FUNCTION dbo.EligibleForBadge(@opened_on date, @is_published bit)
RETURNS bit
AS
BEGIN
    RETURN CAST(CASE WHEN @is_published = 1
                         AND @opened_on >= '20060101'
                         AND @opened_on < '20470101' THEN 1 ELSE 0 END AS bit);
END;
GO

DECLARE @exhibit_id bigint;
DECLARE archive_cursor CURSOR LOCAL FAST_FORWARD FOR
    SELECT exhibit_id
    FROM dbo.exhibits
    WHERE dbo.EligibleForBadge(opened_on, is_published) = 1
      AND archive_badge = 0;

OPEN archive_cursor;
FETCH NEXT FROM archive_cursor INTO @exhibit_id;
WHILE @@FETCH_STATUS = 0
BEGIN
    UPDATE dbo.exhibits SET archive_badge = 1 WHERE exhibit_id = @exhibit_id;
    FETCH NEXT FROM archive_cursor INTO @exhibit_id;
END;
CLOSE archive_cursor;
DEALLOCATE archive_cursor;

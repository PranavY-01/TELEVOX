BEGIN READ ONLY;
SELECT i.id,i.rule,i.state,i.revision,count(*) AS links
FROM incidents i JOIN evidence e ON i.id=e.incident GROUP BY i.id;
SELECT recorded,actor,incident,message FROM audit ORDER BY id DESC LIMIT 25;
ROLLBACK;

ALTER SYSTEM SET log_statement = 'all';
SELECT pg_reload_conf();
SHOW log_statement;

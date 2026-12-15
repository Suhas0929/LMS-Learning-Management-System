-- ============================================================================
-- LMS - DROP ALL SCHEMA OBJECTS (Oracle 11g+)
-- ============================================================================
BEGIN
    FOR rec IN (SELECT table_name FROM user_tables WHERE table_name LIKE 'LMS_%') LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || rec.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
    FOR rec IN (SELECT sequence_name FROM user_sequences WHERE sequence_name LIKE 'SEQ_LMS_%') LOOP
        EXECUTE IMMEDIATE 'DROP SEQUENCE ' || rec.sequence_name;
    END LOOP;
END;
/
PROMPT Dropped existing LMS_* tables and sequences.

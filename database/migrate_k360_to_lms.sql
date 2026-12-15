-- ============================================================================
-- LMS - MIGRATE EXISTING K360_* TABLES TO LMS_* WITHOUT DATA LOSS
-- Run this only if you previously created K360_* tables with existing records.
-- ============================================================================
DECLARE
    v_new_name VARCHAR2(30);
    v_seq_new  VARCHAR2(30);
BEGIN
    FOR t IN (SELECT table_name FROM user_tables WHERE table_name LIKE 'K360_%') LOOP
        v_new_name := 'LMS_' || SUBSTR(t.table_name, 6);
        EXECUTE IMMEDIATE 'ALTER TABLE ' || t.table_name || ' RENAME TO ' || v_new_name;
    END LOOP;

    FOR s IN (SELECT sequence_name FROM user_sequences WHERE sequence_name LIKE 'SEQ_K360_%') LOOP
        v_seq_new := 'SEQ_LMS_' || SUBSTR(s.sequence_name, 10);
        EXECUTE IMMEDIATE 'RENAME ' || s.sequence_name || ' TO ' || v_seq_new;
    END LOOP;
END;
/

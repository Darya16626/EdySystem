-- ✅ ХРАНИМАЯ ПРОЦЕДУРА 1: log_user_action
CREATE OR REPLACE PROCEDURE log_user_action(
    p_user_id INTEGER,
    p_action VARCHAR(50),
    p_target VARCHAR(200),
    p_details TEXT DEFAULT ''
)
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO firstproject_useraction (user_id, action, target, details, timestamp)
    VALUES (p_user_id, p_action, p_target, p_details, NOW());
END;
$$;

-- ✅ ХРАНИМАЯ ПРОЦЕДУРА 2: update_group_students_count
CREATE OR REPLACE PROCEDURE update_group_students_count(p_group_id INTEGER)
LANGUAGE plpgsql
AS $$
DECLARE
    v_students_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO v_students_count
    FROM firstproject_teacherassignment ta
    JOIN firstproject_studygroup sg ON ta.group_id = sg.id
    WHERE sg.id = p_group_id AND ta.is_active = true;
    
    UPDATE firstproject_studygroup 
    SET students_count = v_students_count 
    WHERE id = p_group_id;
END;
$$;

-- ✅ ХРАНИМАЯ ПРОЦЕДУРА 3: deactivate_old_disciplines
CREATE OR REPLACE PROCEDURE deactivate_old_disciplines()
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE firstproject_discipline 
    SET is_active = false 
    WHERE created_at < NOW() - INTERVAL '1 year' 
    AND is_active = true;
END;
$$;

-- ✅ ФУНКЦИЯ 1: get_teacher_load
CREATE OR REPLACE FUNCTION get_teacher_load(p_teacher_id INTEGER)
RETURNS TABLE(discipline_name VARCHAR, group_name VARCHAR, hours INTEGER) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        d.name,
        sg.name,
        ta.hours_per_week
    FROM firstproject_teacherassignment ta
    JOIN firstproject_discipline d ON ta.discipline_id = d.id
    JOIN firstproject_studygroup sg ON ta.group_id = sg.id
    WHERE ta.teacher_id = p_teacher_id AND ta.is_active = true;
END;
$$ LANGUAGE plpgsql;

-- ✅ ФУНКЦИЯ 2: get_semester_stats
CREATE OR REPLACE FUNCTION get_semester_stats()
RETURNS TABLE(semester VARCHAR, active_count INTEGER, total_hours INTEGER) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        d.semester,
        COUNT(*)::INTEGER,
        SUM(d.hours)::INTEGER
    FROM firstproject_discipline d
    WHERE d.is_active = true
    GROUP BY d.semester
    ORDER BY d.semester;
END;
$$ LANGUAGE plpgsql;

-- ✅ ТРИГГЕРНАЯ ФУНКЦИЯ 1: Для TeacherAssignment
CREATE OR REPLACE FUNCTION trg_teacher_assignment_audit()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        PERFORM log_user_action(
            NEW.teacher_id, 
            'create_teacher_assignment'::varchar,
            CONCAT(NEW.teacher_id::varchar, ' - ', NEW.discipline_id::varchar),
            'Assignment created/updated'
        );
        PERFORM update_group_students_count(NEW.group_id);
    ELSIF TG_OP = 'DELETE' THEN
        PERFORM log_user_action(
            OLD.teacher_id, 
            'delete_teacher_assignment'::varchar,
            CONCAT(OLD.teacher_id::varchar, ' - ', OLD.discipline_id::varchar),
            'Assignment deleted'
        );
        PERFORM update_group_students_count(OLD.group_id);
    END IF;
    
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        RETURN NEW;
    ELSE
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- ✅ ТРИГГЕРНАЯ ФУНКЦИЯ 2: Для Discipline
CREATE OR REPLACE FUNCTION trg_discipline_status()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.is_active = false AND OLD.is_active = true THEN
        PERFORM log_user_action(
            1,  -- admin user id
            'deactivate_discipline',
            NEW.name,
            'Discipline deactivated'
        );
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ✅ ТРИГГЕРНАЯ ФУНКЦИЯ 3: Для StudyGroup
CREATE OR REPLACE FUNCTION trg_group_students_sync()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM update_group_students_count(NEW.id);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ✅ ТРИГГЕРЫ (создаются ПОСЛЕ таблиц!)
CREATE TRIGGER teacher_assignment_audit
    AFTER INSERT OR UPDATE OR DELETE ON firstproject_teacherassignment
    FOR EACH ROW EXECUTE PROCEDURE trg_teacher_assignment_audit();

CREATE TRIGGER discipline_status_trigger
    AFTER UPDATE ON firstproject_discipline
    FOR EACH ROW 
    WHEN (OLD.is_active IS DISTINCT FROM NEW.is_active)
    EXECUTE PROCEDURE trg_discipline_status();

CREATE TRIGGER group_students_sync
    AFTER INSERT OR UPDATE ON firstproject_studygroup
    FOR EACH ROW EXECUTE PROCEDURE trg_group_students_sync();

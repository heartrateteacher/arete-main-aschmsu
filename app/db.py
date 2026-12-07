import os
import psycopg2
from psycopg2.extras import RealDictCursor
from app.config import Config

def get_db():
    conn = psycopg2.connect(Config.DATABASE_URL)
    conn.cursor_factory = RealDictCursor
    conn.autocommit = False
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # === ОСНОВНЫЕ ТАБЛИЦЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        email TEXT UNIQUE NOT NULL,
        username TEXT UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'teacher',
        current_mode TEXT DEFAULT 'teacher'
    )''')

    try:
        cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS username TEXT UNIQUE")
    except:
        pass

    
    cursor.execute('''CREATE TABLE IF NOT EXISTS login_history (
        id SERIAL PRIMARY KEY,
        user_id INTEGER,
        ip_address TEXT,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS connection_requests (
        id SERIAL PRIMARY KEY,
        from_user_id INTEGER NOT NULL,
        to_user_id INTEGER NOT NULL,
        request_type TEXT NOT NULL,  -- 'teacher_to_student' или 'student_to_teacher'
        status TEXT DEFAULT 'pending',  -- 'pending', 'accepted', 'rejected'
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (from_user_id) REFERENCES users(id),
        FOREIGN KEY (to_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS saved_collections (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        query_text TEXT,
        content TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS knowledge_base (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        content TEXT,
        keywords TEXT,
        embedding TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    try:
        cursor.execute("ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS type TEXT DEFAULT 'rules'")
    except:
        pass
        
    cursor.execute('''CREATE TABLE IF NOT EXISTS generation_prompts (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        key TEXT NOT NULL UNIQUE,
        text TEXT NOT NULL,
        type TEXT DEFAULT 'generation',
        search_config TEXT
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS public_prompts (
        id SERIAL PRIMARY KEY,
        content TEXT NOT NULL,
        keywords TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS user_prompts (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        keywords TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # === ТАБЛИЦЫ CRM ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_profiles (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL UNIQUE,
        display_name TEXT,
        phone TEXT,
        default_hourly_rate INTEGER DEFAULT 1000,
        notes TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_profiles (
        id SERIAL PRIMARY KEY,
        user_id INTEGER,
        name TEXT NOT NULL DEFAULT 'Ученик',
        grade INTEGER,
        school TEXT,
        parent_contact TEXT,
        student_contact TEXT,
        goals TEXT,
        notes TEXT,
        status TEXT DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_students (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        display_name TEXT,
        grade INTEGER,
        school TEXT,
        parent_contact TEXT,
        student_contact TEXT,
        goals TEXT,
        subject TEXT,
        hourly_rate INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        UNIQUE(teacher_user_id, student_profile_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS lessons (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        date DATE NOT NULL,
        duration INTEGER DEFAULT 60,
        topic TEXT,
        content TEXT,
        homework TEXT,
        homework_status TEXT DEFAULT 'given',
        notes TEXT,
        price INTEGER,
        paid INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_topics (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        topic TEXT NOT NULL,
        level TEXT DEFAULT 'not_started',
        last_practiced DATE,
        notes TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS transactions (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        amount INTEGER NOT NULL,
        trans_type TEXT NOT NULL,
        description TEXT,
        lesson_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (lesson_id) REFERENCES lessons(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_notes (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_progress_notes (
        id SERIAL PRIMARY KEY,
        student_profile_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS teacher_notes (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    # === ТАБЛИЦЫ ДЛЯ ГРУПП ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS groups (
        id SERIAL PRIMARY KEY,
        teacher_user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        subject TEXT,
        hourly_rate INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_students (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        hourly_rate INTEGER,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        UNIQUE(group_id, student_profile_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_lessons (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        date DATE NOT NULL,
        duration INTEGER DEFAULT 60,
        topic TEXT,
        content TEXT,
        homework TEXT,
        homework_status TEXT DEFAULT 'given',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_lesson_attendance (
        id SERIAL PRIMARY KEY,
        group_lesson_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        attended INTEGER DEFAULT 1,
        paid INTEGER DEFAULT 0,
        FOREIGN KEY (group_lesson_id) REFERENCES group_lessons(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS group_progress_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS student_group_notes (
        id SERIAL PRIMARY KEY,
        group_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    # === БАНК ЗАДАЧ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id SERIAL PRIMARY KEY,
        condition TEXT NOT NULL,
        hint TEXT,
        solution TEXT,
        answer TEXT,
        keywords TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    # === ВАРИАНТЫ И ШАБЛОНЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_variants (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_variant_tasks (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        position INTEGER,
        keywords TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (task_id) REFERENCES tasks(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_templates (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS exam_template_blocks (
        id SERIAL PRIMARY KEY,
        template_id INTEGER NOT NULL,
        position INTEGER,
        count INTEGER,
        keywords TEXT,
        FOREIGN KEY (template_id) REFERENCES exam_templates(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS favorite_tasks (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        task_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (task_id) REFERENCES tasks(id),
        UNIQUE(user_id, task_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS catalog_templates (
        id SERIAL PRIMARY KEY,
        title TEXT,
        keywords TEXT,
        blocks TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # === БАНК ТЕСТОВЫХ ВОПРОСОВ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_questions (
        id SERIAL PRIMARY KEY,
        type TEXT NOT NULL DEFAULT 'multiple_choice',
        question TEXT NOT NULL,
        options TEXT,
        allow_multiple INTEGER DEFAULT 0,
        correct_answer TEXT NOT NULL,
        case_sensitive INTEGER DEFAULT 0,
        acceptable_answers TEXT,
        explanation TEXT,
        keywords TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_variants (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_variant_questions (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        position INTEGER,
        keywords TEXT,
        FOREIGN KEY (variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (question_id) REFERENCES quiz_questions(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_results (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        student_profile_id INTEGER,
        answers TEXT,
        score INTEGER,
        total INTEGER,
        assigned_quiz_id INTEGER,
        assignment_type TEXT DEFAULT 'individual',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS favorite_questions (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        created_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (question_id) REFERENCES quiz_questions(id),
        UNIQUE(user_id, question_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_templates (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS quiz_template_blocks (
        id SERIAL PRIMARY KEY,
        template_id INTEGER NOT NULL,
        position INTEGER NOT NULL,
        count INTEGER NOT NULL,
        keywords TEXT,
        question_type TEXT NOT NULL DEFAULT 'multiple_choice',
        FOREIGN KEY (template_id) REFERENCES quiz_templates(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS catalog_quiz_templates (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        keywords TEXT,
        blocks TEXT NOT NULL,
        created_at TEXT
    )''')

    # === НАЗНАЧЕННЫЕ МАТЕРИАЛЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_materials (
        id SERIAL PRIMARY KEY,
        collection_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (collection_id) REFERENCES saved_collections(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_materials (
        id SERIAL PRIMARY KEY,
        collection_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (collection_id) REFERENCES saved_collections(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === НАЗНАЧЕННЫЕ ПОДБОРКИ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_variants (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_variants (
        id SERIAL PRIMARY KEY,
        variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (variant_id) REFERENCES exam_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === НАЗНАЧЕННЫЕ ТЕСТЫ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_quizzes (
        id SERIAL PRIMARY KEY,
        quiz_variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        student_profile_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (quiz_variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS assigned_group_quizzes (
        id SERIAL PRIMARY KEY,
        quiz_variant_id INTEGER NOT NULL,
        teacher_user_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        title TEXT,
        assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'assigned',
        edited_at TEXT,
        notes TEXT,
        FOREIGN KEY (quiz_variant_id) REFERENCES quiz_variants(id),
        FOREIGN KEY (teacher_user_id) REFERENCES users(id),
        FOREIGN KEY (group_id) REFERENCES groups(id)
    )''')

    # === ВИДИМОСТЬ ПОЛЕЙ НАЗНАЧЕНИЙ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS assignment_field_visibility (
        id SERIAL PRIMARY KEY,
        assignment_type TEXT NOT NULL,
        assignment_id INTEGER NOT NULL,
        task_position INTEGER NOT NULL,
        show_task INTEGER DEFAULT 1,
        show_hint INTEGER DEFAULT 0,
        show_solution INTEGER DEFAULT 0,
        show_answer INTEGER DEFAULT 0,
        show_explanation INTEGER DEFAULT 0,
        UNIQUE(assignment_type, assignment_id, task_position)
    )''')

    # === ЧАТЫ ГЕНЕРАТОРА ПОДБОРОК ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS chats (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        title TEXT DEFAULT 'Новый чат',
        student_profile_id INTEGER,
        collection_content TEXT,
        collection_title TEXT,
        prompt_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (student_profile_id) REFERENCES student_profiles(id),
        FOREIGN KEY (prompt_id) REFERENCES generation_prompts(id)
    )''')
    
    # === МИГРАЦИЯ: Настройки чата ===
    try:
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS temperature REAL DEFAULT 0.7")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS top_p REAL DEFAULT 1.0")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS top_k INTEGER DEFAULT 40")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS max_tokens INTEGER DEFAULT 16000")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS enable_reasoning BOOLEAN DEFAULT false")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS model TEXT DEFAULT 'openai-gpt-6-luna'")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS group_id INTEGER")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS frequency_penalty REAL DEFAULT 0")
        cursor.execute("ALTER TABLE chats ADD COLUMN IF NOT EXISTS presence_penalty REAL DEFAULT 0")
    except:
        pass

    cursor.execute('''CREATE TABLE IF NOT EXISTS chat_messages (
        id SERIAL PRIMARY KEY,
        chat_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT,
        image_url TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
    )''')

    # === ТРЕНИРОВКИ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS training_series (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        short_name TEXT,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS training_series (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        short_name TEXT,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # МИГРАЦИЯ: Добавляем контекст для ИИ-генерации
    cursor.execute("ALTER TABLE training_series ADD COLUMN IF NOT EXISTS context TEXT")

    cursor.execute('''CREATE TABLE IF NOT EXISTS trainings (
        id SERIAL PRIMARY KEY,
        series_id INTEGER NOT NULL,
        content TEXT,
        publish_date TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (series_id) REFERENCES training_series(id) ON DELETE CASCADE
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS training_subscriptions (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        series_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (series_id) REFERENCES training_series(id),
        UNIQUE(user_id, series_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS training_responses (
        id SERIAL PRIMARY KEY,
        training_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        answer TEXT,
        image_url TEXT,
        ai_score TEXT,
        ai_comment TEXT,
        admin_score TEXT,
        admin_comment TEXT,
        status TEXT DEFAULT 'submitted',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (training_id) REFERENCES trainings(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id),
        UNIQUE(training_id, user_id)
    )''')

    cursor.execute("ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS type TEXT DEFAULT 'rules'")
    cursor.execute("ALTER TABLE knowledge_base ADD COLUMN IF NOT EXISTS folder TEXT")
    # === МИГРАЦИЯ: Интерактивные ответы ===
    cursor.execute("ALTER TABLE training_responses ADD COLUMN IF NOT EXISTS interactive_answers JSONB")

    # === ОНЛАЙН-ДОСКИ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS whiteboards (
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL DEFAULT 'Новая доска',
        owner_id INTEGER NOT NULL,
        share_token TEXT UNIQUE,
        bg_color TEXT DEFAULT '#ffffff',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (owner_id) REFERENCES users(id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS whiteboard_permissions (
        id SERIAL PRIMARY KEY,
        whiteboard_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        can_draw BOOLEAN DEFAULT false,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (whiteboard_id) REFERENCES whiteboards(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id),
        UNIQUE(whiteboard_id, user_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS whiteboard_group_permissions (
        id SERIAL PRIMARY KEY,
        whiteboard_id INTEGER NOT NULL,
        group_id INTEGER NOT NULL,
        can_draw BOOLEAN DEFAULT false,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (whiteboard_id) REFERENCES whiteboards(id) ON DELETE CASCADE,
        FOREIGN KEY (group_id) REFERENCES groups(id),
        UNIQUE(whiteboard_id, group_id)
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS whiteboard_strokes (
        id SERIAL PRIMARY KEY,
        whiteboard_id INTEGER NOT NULL,
        user_id INTEGER,
        stroke_data JSONB NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (whiteboard_id) REFERENCES whiteboards(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    
    # === МИГРАЦИЯ ДЛЯ ЛАСТИКА ===
    try:
        cursor.execute("ALTER TABLE whiteboard_strokes ADD COLUMN IF NOT EXISTS deleted BOOLEAN DEFAULT false")
    except:
        pass
    
    try:
        cursor.execute("ALTER TABLE whiteboards ADD COLUMN IF NOT EXISTS bg_color TEXT DEFAULT '#ffffff'")
    except:
        pass

    # === ЛОГИ ИИ ===
    cursor.execute('''CREATE TABLE IF NOT EXISTS ai_logs (
        id SERIAL PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_id INTEGER,
        endpoint TEXT,
        model TEXT,
        system_prompt TEXT,
        messages TEXT,
        tools TEXT,
        parameters TEXT,
        response_raw TEXT,
        response_content TEXT,
        tool_calls TEXT,
        finish_reason TEXT,
        duration_ms INTEGER,
        prompt_tokens INTEGER,
        completion_tokens INTEGER,
        total_tokens INTEGER,
        status TEXT DEFAULT 'success',
        error_message TEXT
    )''')

    # === МИГРАЦИЯ: Логи ИИ — reasoning и group_id ===
    try:
        cursor.execute("ALTER TABLE ai_logs ADD COLUMN IF NOT EXISTS reasoning_content TEXT")
        cursor.execute("ALTER TABLE ai_logs ADD COLUMN IF COLUMN NOT EXISTS request_group_id TEXT")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_ai_logs_group ON ai_logs(request_group_id)")
    except:
        pass
    
    # === ИНДЕКСЫ ===
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_favorite_questions_user ON favorite_questions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_favorite_questions_question ON favorite_questions(question_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_templates_user ON quiz_templates(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_template_blocks_template ON quiz_template_blocks(template_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_afv_type_id ON assignment_field_visibility(assignment_type, assignment_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_requests_from ON connection_requests(from_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_requests_to ON connection_requests(to_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_requests_status ON connection_requests(status)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_keywords ON tasks(keywords)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variants_user ON exam_variants(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variant_tasks_variant ON exam_variant_tasks(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_variant_tasks_task ON exam_variant_tasks(task_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_templates_user ON exam_templates(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_exam_template_blocks_template ON exam_template_blocks(template_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_questions_user ON quiz_questions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_questions_keywords ON quiz_questions(keywords)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variants_user ON quiz_variants(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variant_questions_variant ON quiz_variant_questions(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_variant_questions_question ON quiz_variant_questions(question_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_variant ON quiz_results(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_user ON quiz_results(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_student ON quiz_results(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_assigned ON quiz_results(assigned_quiz_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_quiz_results_assignment_type ON quiz_results(assignment_type)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_saved_collections_user ON saved_collections(user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_notes_student ON student_notes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_notes_teacher ON student_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_progress_notes_student ON student_progress_notes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_progress_notes_teacher ON student_progress_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_notes_teacher ON teacher_notes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_notes_student ON teacher_notes(student_profile_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_students_teacher ON teacher_students(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_students_student ON teacher_students(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_student_profiles_user ON student_profiles(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_teacher_profiles_user ON teacher_profiles(user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_lessons_student ON lessons(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_lessons_teacher ON lessons(teacher_user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_student ON transactions(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_teacher ON transactions(teacher_user_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_groups_teacher ON groups(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_students_group ON group_students(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_students_student ON group_students(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_lessons_group ON group_lessons(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_notes_group ON group_notes(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_group_progress_group ON group_progress_notes(group_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_teacher ON assigned_materials(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_student ON assigned_materials(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_materials_collection ON assigned_materials(collection_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_teacher ON assigned_group_materials(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_group ON assigned_group_materials(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_materials_collection ON assigned_group_materials(collection_id)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_teacher ON assigned_variants(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_student ON assigned_variants(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_variants_variant ON assigned_variants(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_teacher ON assigned_group_variants(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_group ON assigned_group_variants(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_variants_variant ON assigned_group_variants(variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_teacher ON assigned_quizzes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_student ON assigned_quizzes(student_profile_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_quizzes_quiz ON assigned_quizzes(quiz_variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_teacher ON assigned_group_quizzes(teacher_user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_group ON assigned_group_quizzes(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_assigned_group_quizzes_quiz ON assigned_group_quizzes(quiz_variant_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chats_user ON chats(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_chat_messages_chat ON chat_messages(chat_id)')
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_type ON knowledge_base(type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_knowledge_folder ON knowledge_base(folder)")

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_series_id ON training_series(id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_trainings_series ON trainings(series_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_trainings_publish ON trainings(publish_date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_subs_user ON training_subscriptions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_subs_series ON training_subscriptions(series_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_responses_training ON training_responses(training_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_responses_user ON training_responses(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_responses_status ON training_responses(status)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboards_owner ON whiteboards(owner_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_perms_board ON whiteboard_permissions(whiteboard_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_perms_user ON whiteboard_permissions(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_group_perms_board ON whiteboard_group_permissions(whiteboard_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_group_perms_group ON whiteboard_group_permissions(group_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_strokes_board ON whiteboard_strokes(whiteboard_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_whiteboard_strokes_created ON whiteboard_strokes(created_at)')

    cursor.execute('CREATE INDEX IF NOT EXISTS idx_ai_logs_user ON ai_logs(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_ai_logs_endpoint ON ai_logs(endpoint)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_ai_logs_created ON ai_logs(created_at DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_ai_logs_status ON ai_logs(status)')

    conn.commit()
    conn.close()

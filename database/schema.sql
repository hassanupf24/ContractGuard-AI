CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contracts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    filename VARCHAR(512) NOT NULL,
    file_path VARCHAR(1024) NOT NULL,
    raw_text TEXT,
    structured_json JSONB,
    page_count INTEGER,
    status VARCHAR(50) DEFAULT 'uploaded', -- uploaded, parsing, extracting, scoring, complete, failed
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clauses (
    id SERIAL PRIMARY KEY,
    contract_id INTEGER REFERENCES contracts(id) ON DELETE CASCADE,
    clause_type VARCHAR(100),
    heading VARCHAR(512),
    content TEXT NOT NULL,
    classification_confidence FLOAT,
    metadata_tags JSONB,
    section_index INTEGER
);

CREATE TABLE IF NOT EXISTS risk_reports (
    id SERIAL PRIMARY KEY,
    contract_id INTEGER REFERENCES contracts(id) ON DELETE CASCADE,
    clause_id INTEGER REFERENCES clauses(id) ON DELETE CASCADE,
    risk_level VARCHAR(50), -- Low, Medium, High
    risk_explanation TEXT,
    counter_proposal TEXT,
    deviation_score FLOAT,
    fair_clause_reference TEXT,
    arabic_translation TEXT,
    mena_compliance_note TEXT,
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS approved_clauses (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    clause_category VARCHAR(100),
    clause_text TEXT NOT NULL,
    embedding JSONB,
    approved_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

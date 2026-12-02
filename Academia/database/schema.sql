CREATE TABLE IF NOT EXISTS matriculas (
    id INTEGER PRIMARY KEY,
    periodo INTEGER NOT NULL,
    curso_id VARCHAR(80) NOT NULL,
    curso VARCHAR(200) NOT NULL,
    actividad_fuente VARCHAR(250) NOT NULL,
    sede VARCHAR(150),
    modalidad VARCHAR(100),
    nota_final NUMERIC(4,2) NOT NULL CHECK (nota_final >= 0 AND nota_final <= 20),
    resultado VARCHAR(50) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_matriculas_periodo ON matriculas(periodo);
CREATE INDEX IF NOT EXISTS idx_matriculas_curso ON matriculas(curso_id);
CREATE INDEX IF NOT EXISTS idx_matriculas_sede ON matriculas(sede);

"""Materialize searchable FTS5 projections of the authoritative corpus."""

from sqlalchemy.engine import Connection


def rebuild_fts(connection: Connection) -> dict:
    connection.exec_driver_sql("""
        CREATE VIRTUAL TABLE IF NOT EXISTS section_fts USING fts5(
            section_id UNINDEXED, document_name, identifier, heading, body,
            tokenize='porter unicode61'
        )
    """)
    connection.exec_driver_sql("""
        CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(
            chunk_id UNINDEXED, section_id UNINDEXED, document_name, identifier, heading, body,
            tokenize='porter unicode61'
        )
    """)
    connection.exec_driver_sql("DELETE FROM section_fts")
    connection.exec_driver_sql("DELETE FROM chunk_fts")
    connection.exec_driver_sql("""
        INSERT INTO section_fts(section_id, document_name, identifier, heading, body)
        SELECT s.id, d.title, s.provision_type || ' ' || s.provision_number || ' ' || s.id,
               s.heading, s.text
        FROM sections s JOIN documents d ON d.id = s.document_id
        WHERE d.verification_status = 'verified'
        ORDER BY s.id
    """)
    connection.exec_driver_sql("""
        INSERT INTO chunk_fts(chunk_id, section_id, document_name, identifier, heading, body)
        SELECT c.id, s.id, d.title, s.provision_type || ' ' || s.provision_number || ' ' || s.id,
               s.heading, c.text
        FROM chunks c JOIN sections s ON s.id = c.section_id JOIN documents d ON d.id = s.document_id
        WHERE d.verification_status = 'verified'
        ORDER BY c.id
    """)
    return {
        "sections": connection.exec_driver_sql("SELECT count(*) FROM section_fts").scalar_one(),
        "chunks": connection.exec_driver_sql("SELECT count(*) FROM chunk_fts").scalar_one(),
    }

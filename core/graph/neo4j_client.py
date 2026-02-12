"""
Neo4j Client for TruthLayer
Manages connection to Neo4j graph database for exact fact matching
"""
from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase, Session, Driver
from loguru import logger
from config import settings


class Neo4jClient:
    """
    Neo4j database client for exact fact matching.

    Uses the Neo4j Python driver to execute Cypher queries for
    100% accurate fact verification without LLM involvement.
    """

    def __init__(
        self,
        uri: str = None,
        username: str = None,
        password: str = None,
        database: str = None
    ):
        """
        Initialize Neo4j client connection.

        Args:
            uri: Neo4j connection URI (default from settings)
            username: Neo4j username (default from settings)
            password: Neo4j password (default from settings)
            database: Neo4j database name (default from settings)
        """
        self.uri = uri or settings.neo4j_uri
        self.username = username or settings.neo4j_username
        self.password = password or settings.neo4j_password
        self.database = database or settings.neo4j_database

        self._driver: Optional[Driver] = None
        self._connect()

    def _connect(self):
        """Establish connection to Neo4j database"""
        try:
            self._driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            # Verify connectivity
            self._driver.verify_connectivity()
            logger.info(f"Neo4j connection established: {self.uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise

    def close(self):
        """Close Neo4j driver connection"""
        if self._driver:
            self._driver.close()
            logger.info("Neo4j connection closed")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

    def verify_connection(self) -> bool:
        """
        Verify Neo4j connection is alive.

        Returns:
            True if connection is active, False otherwise
        """
        try:
            self._driver.verify_connectivity()
            return True
        except Exception as e:
            logger.error(f"Neo4j connection verification failed: {e}")
            return False

    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a Cypher query and return results.

        Args:
            query: Cypher query string
            parameters: Query parameters dict
            database: Database name (defaults to configured database)

        Returns:
            List of result records as dictionaries
        """
        db = database or self.database
        parameters = parameters or {}

        try:
            with self._driver.session(database=db) as session:
                result = session.run(query, parameters)
                records = [dict(record) for record in result]
                return records
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Parameters: {parameters}")
            raise

    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a write transaction (CREATE, MERGE, DELETE, etc.).

        Args:
            query: Cypher query string
            parameters: Query parameters dict
            database: Database name (defaults to configured database)

        Returns:
            List of result records as dictionaries
        """
        db = database or self.database
        parameters = parameters or {}

        def _write_tx(tx):
            result = tx.run(query, parameters)
            return [dict(record) for record in result]

        try:
            with self._driver.session(database=db) as session:
                records = session.execute_write(_write_tx)
                return records
        except Exception as e:
            logger.error(f"Write transaction failed: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Parameters: {parameters}")
            raise

    def execute_read(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Execute a read transaction (MATCH, RETURN, etc.).

        Args:
            query: Cypher query string
            parameters: Query parameters dict
            database: Database name (defaults to configured database)

        Returns:
            List of result records as dictionaries
        """
        db = database or self.database
        parameters = parameters or {}

        def _read_tx(tx):
            result = tx.run(query, parameters)
            return [dict(record) for record in result]

        try:
            with self._driver.session(database=db) as session:
                records = session.execute_read(_read_tx)
                return records
        except Exception as e:
            logger.error(f"Read transaction failed: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Parameters: {parameters}")
            raise

    def batch_execute_write(
        self,
        queries: List[tuple[str, Dict[str, Any]]],
        database: Optional[str] = None
    ) -> int:
        """
        Execute multiple write queries in a single transaction.

        Args:
            queries: List of (query, parameters) tuples
            database: Database name (defaults to configured database)

        Returns:
            Number of queries executed
        """
        db = database or self.database

        def _batch_write_tx(tx):
            count = 0
            for query, params in queries:
                tx.run(query, params)
                count += 1
            return count

        try:
            with self._driver.session(database=db) as session:
                count = session.execute_write(_batch_write_tx)
                logger.info(f"Batch executed {count} write queries")
                return count
        except Exception as e:
            logger.error(f"Batch write transaction failed: {e}")
            raise

    def create_indexes(self):
        """Create indexes for fast lookups on Drug, Dosage, Indication nodes"""
        index_queries = [
            # Drug indexes
            "CREATE INDEX drug_name_idx IF NOT EXISTS FOR (d:Drug) ON (d.name)",
            "CREATE INDEX drug_generic_idx IF NOT EXISTS FOR (d:Drug) ON (d.generic_name)",

            # Dosage indexes
            "CREATE INDEX dosage_value_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.value)",
            "CREATE INDEX dosage_unit_idx IF NOT EXISTS FOR (dose:Dosage) ON (dose.unit)",

            # Indication indexes
            "CREATE INDEX indication_condition_idx IF NOT EXISTS FOR (i:Indication) ON (i.condition)",

            # Warning indexes
            "CREATE INDEX warning_type_idx IF NOT EXISTS FOR (w:Warning) ON (w.type)",

            # Contraindication indexes
            "CREATE INDEX contra_condition_idx IF NOT EXISTS FOR (c:Contraindication) ON (c.condition)",
        ]

        for query in index_queries:
            try:
                self.execute_write(query)
                logger.info(f"Created index: {query}")
            except Exception as e:
                logger.warning(f"Index creation failed (may already exist): {e}")


# Global singleton instance
_neo4j_client: Optional[Neo4jClient] = None


def get_neo4j_client() -> Neo4jClient:
    """
    Get or create global Neo4j client instance.

    Returns:
        Neo4jClient singleton instance
    """
    global _neo4j_client

    if _neo4j_client is None:
        _neo4j_client = Neo4jClient()

    return _neo4j_client

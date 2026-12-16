import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional
from contextlib import contextmanager
import logging
from threading import Lock

from ..settings import settings

logger = logging.getLogger(__name__)


class DatabaseService:
    def __init__(self):
        self._connection_pool = None
        self._pool_lock = Lock()

    def _get_pool(self):
        with self._pool_lock:
            if self._connection_pool is None:
                self._connection_pool = pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=20,
                    host=settings.DB_HOST,
                    port=settings.DB_PORT,
                    database=settings.DB_NAME,
                    user=settings.DB_USER,
                    password=settings.DB_PASSWORD,
                    cursor_factory=RealDictCursor,
                    connect_timeout=3,
                    options="-c statement_timeout=5000",
                )
            return self._connection_pool
    
    @contextmanager
    def get_connection(self):
        connection_pool = self._get_pool()
        conn = connection_pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception:
            if not conn.closed:
                conn.rollback()
            raise
        finally:
            connection_pool.putconn(conn, close=bool(conn.closed))
    
    def execute_query(
        self,
        query: str,
        params: Optional[tuple] = None,
        fetch_one: bool = False
    ) -> Optional[List[Dict[str, Any]]]:
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                
                if fetch_one:
                    result = cursor.fetchone()
                    return dict(result) if result else None
                else:
                    results = cursor.fetchall()
                    return [dict(row) for row in results]
    
    def get_health_status(self) -> Dict[str, Any]:
        try:
            self.execute_query("SELECT 1 as status", fetch_one=True)
            return {"status": "healthy", "database": "connected"}
        except (psycopg2.Error, pool.PoolError):
            logger.warning("Database health check failed")
            return {"status": "unhealthy", "database": "disconnected"}
    
    def get_top_companies(self, limit: int = 10) -> List[Dict[str, Any]]:
        query = """
            SELECT 
                symbol,
                name,
                sector,
                total_esg_risk_score
            FROM esg_companies
            WHERE total_esg_risk_score IS NOT NULL
            ORDER BY total_esg_risk_score ASC, symbol
            LIMIT %s
        """
        return self.execute_query(query, (limit,))
    
    def get_sector_averages(self) -> List[Dict[str, Any]]:
        query = """
            SELECT 
                sector,
                AVG(total_esg_risk_score) as avg_esg_score,
                COUNT(*) as company_count
            FROM esg_companies
            WHERE sector IS NOT NULL 
              AND total_esg_risk_score IS NOT NULL
            GROUP BY sector
            ORDER BY avg_esg_score ASC
        """
        return self.execute_query(query)
    
    def get_high_controversy_companies(self, min_score: float = 50.0) -> List[Dict[str, Any]]:
        query = """
            SELECT 
                symbol,
                name,
                controversy_score,
                controversy_level
            FROM esg_companies
            WHERE controversy_score >= %s
            ORDER BY controversy_score DESC, symbol
        """
        return self.execute_query(query, (min_score,))
    
    def get_company_by_symbol(self, symbol: str) -> Optional[Dict[str, Any]]:
        query = """
            SELECT 
                symbol,
                name,
                sector,
                industry,
                total_esg_risk_score,
                environment_risk_score,
                social_risk_score,
                governance_risk_score,
                controversy_score,
                controversy_level,
                esg_risk_level
            FROM esg_companies
            WHERE UPPER(symbol) = UPPER(%s)
            LIMIT 1
        """
        return self.execute_query(query, (symbol,), fetch_one=True)
    
    def search_companies(
        self,
        query_text: str,
        sector: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT 
                symbol,
                name,
                sector,
                total_esg_risk_score
            FROM esg_companies
            WHERE (name ILIKE %s OR symbol ILIKE %s)
        """
        literal = query_text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params = [f"%{literal}%", f"%{literal}%"]
        
        if sector:
            query += " AND UPPER(sector) = UPPER(%s)"
            params.append(sector)
        
        query += " ORDER BY UPPER(symbol) = UPPER(%s) DESC, total_esg_risk_score ASC NULLS LAST, symbol LIMIT %s"
        params.extend((query_text, limit))
        
        return self.execute_query(query, tuple(params))
    
    def close_pool(self):
        with self._pool_lock:
            if self._connection_pool is not None:
                self._connection_pool.closeall()
                self._connection_pool = None


db_service = DatabaseService()

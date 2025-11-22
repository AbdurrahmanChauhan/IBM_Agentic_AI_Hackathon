#!/usr/bin/env python3
"""
Session Manager for DB2 Migration Tools
Handles server-side storage of migration objects and session state
"""
import uuid
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import threading

class MigrationSession:
    """Single migration session data"""
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at = datetime.now()
        self.last_accessed = datetime.now()
        self.data = {}
        self.metadata = {
            "source_schema": None,
            "target_schema": None,
            "table_names": [],
            "status": "initialized"
        }
    
    def update_access_time(self):
        """Update last accessed timestamp"""
        self.last_accessed = datetime.now()
    
    def set_data(self, key: str, value: Any, metadata: Dict = None):
        """Store data with optional metadata"""
        self.data[key] = value
        if metadata:
            self.metadata.update(metadata)
        self.update_access_time()
    
    def get_data(self, key: str) -> Any:
        """Retrieve data by key"""
        self.update_access_time()
        return self.data.get(key)
    
    def has_data(self, key: str) -> bool:
        """Check if data exists"""
        return key in self.data
    
    def get_summary(self) -> Dict:
        """Get session summary"""
        return {
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat(),
            "last_accessed": self.last_accessed.isoformat(),
            "metadata": self.metadata,
            "available_data": list(self.data.keys())
        }

class SessionManager:
    """Manages migration sessions and server-side data storage"""
    
    def __init__(self, session_timeout_hours: int = 24):
        self.sessions: Dict[str, MigrationSession] = {}
        self.session_timeout = timedelta(hours=session_timeout_hours)
        self._lock = threading.RLock()
    
    def create_session(self, source_schema: str = None, target_schema: str = None, table_names: list = None) -> str:
        """Create a new migration session"""
        with self._lock:
            session_id = str(uuid.uuid4())
            session = MigrationSession(session_id)
            
            # Set initial metadata
            if source_schema:
                session.metadata["source_schema"] = source_schema
            if target_schema:
                session.metadata["target_schema"] = target_schema
            if table_names:
                session.metadata["table_names"] = table_names
            
            self.sessions[session_id] = session
            return session_id
    
    def get_session(self, session_id: str) -> Optional[MigrationSession]:
        """Get session by ID"""
        with self._lock:
            session = self.sessions.get(session_id)
            if session:
                session.update_access_time()
            return session
    
    def store_discovery_result(self, session_id: str, discovery_result: Dict) -> bool:
        """Store discovery result in session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.set_data("discovery_result", discovery_result, {
            "status": "discovered",
            "total_tables_found": discovery_result.get("total_tables_found", 0),
            "total_columns_discovered": discovery_result.get("total_columns_discovered", 0)
        })
        return True
    
    def store_ddl_result(self, session_id: str, ddl_result: Dict) -> bool:
        """Store DDL generation result in session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.set_data("ddl_result", ddl_result, {
            "status": "ddl_generated",
            "total_ddl_statements": len(ddl_result.get("generated_ddl", {}))
        })
        return True
    
    def store_execution_result(self, session_id: str, execution_result: Dict) -> bool:
        """Store DDL execution result in session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.set_data("execution_result", execution_result, {
            "status": "tables_created",
            "tables_created_count": len(execution_result.get("created_tables", {}))
        })
        return True
    
    def store_mapping_result(self, session_id: str, mapping_result: Dict) -> bool:
        """Store mapping rules result in session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.set_data("mapping_result", mapping_result, {
            "status": "mapping_generated",
            "total_mappings": len(mapping_result.get("mapping_rules", {}))
        })
        return True
    
    def store_pyspark_result(self, session_id: str, pyspark_result: Dict) -> bool:
        """Store PySpark code generation result in session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.set_data("pyspark_result", pyspark_result, {
            "status": "code_generated",
            "ai_enhanced": pyspark_result.get("ai_enhanced", False)
        })
        return True
    
    def get_discovery_result(self, session_id: str) -> Optional[Dict]:
        """Get stored discovery result"""
        session = self.get_session(session_id)
        return session.get_data("discovery_result") if session else None
    
    def get_ddl_result(self, session_id: str) -> Optional[Dict]:
        """Get stored DDL result"""
        session = self.get_session(session_id)
        return session.get_data("ddl_result") if session else None
    
    def get_execution_result(self, session_id: str) -> Optional[Dict]:
        """Get stored execution result"""
        session = self.get_session(session_id)
        return session.get_data("execution_result") if session else None
    
    def get_mapping_result(self, session_id: str) -> Optional[Dict]:
        """Get stored mapping result"""
        session = self.get_session(session_id)
        return session.get_data("mapping_result") if session else None
    
    def get_pyspark_result(self, session_id: str) -> Optional[Dict]:
        """Get stored PySpark result"""
        session = self.get_session(session_id)
        return session.get_data("pyspark_result") if session else None
    
    def list_sessions(self) -> Dict[str, Dict]:
        """List all active sessions"""
        with self._lock:
            return {sid: session.get_summary() for sid, session in self.sessions.items()}
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        with self._lock:
            current_time = datetime.now()
            expired_sessions = []
            
            for session_id, session in self.sessions.items():
                if current_time - session.last_accessed > self.session_timeout:
                    expired_sessions.append(session_id)
            
            for session_id in expired_sessions:
                del self.sessions[session_id]
            
            return len(expired_sessions)
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a specific session"""
        with self._lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
                return True
            return False
    
    def get_session_summary(self, session_id: str) -> Optional[Dict]:
        """Get session summary"""
        session = self.get_session(session_id)
        return session.get_summary() if session else None

# Global session manager instance
session_manager = SessionManager()

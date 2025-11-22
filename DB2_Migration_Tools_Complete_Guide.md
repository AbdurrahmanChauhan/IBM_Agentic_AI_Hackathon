# DB2 Migration Tools - Complete Deployment and Usage Guide

## Table of Contents
1. [Prerequisites and Environment Setup](#prerequisites-and-environment-setup)
2. [WatsonX Orchestrate Integration](#watsonx-orchestrate-integration)
3. [Backend Architecture Overview](#backend-architecture-overview)
4. [Tool Definition Generation](#tool-definition-generation)
5. [Session Management System](#session-management-system)
6. [API Server Implementation](#api-server-implementation)
7. [Migration Tools Core Logic](#migration-tools-core-logic)
8. [Deployment Process](#deployment-process)
9. [Usage Examples](#usage-examples)
10. [Troubleshooting](#troubleshooting)

---

## 1. Prerequisites and Environment Setup

### Python 3.11.9 Installation
The DB2 Migration Tools require Python 3.11.9 for optimal compatibility with IBM libraries and WatsonX components.

#### Download and Install Python 3.11.9:
1. Visit [Python.org](https://www.python.org/downloads/release/python-3119/)
2. Download the Windows installer for Python 3.11.9
3. During installation, ensure you:
   - Check "Add Python to PATH"
   - Select "Install for all users" (recommended)
   - Choose custom installation and verify pip is included

#### Verify Installation:
```powershell
python --version
# Should output: Python 3.11.9

pip --version
# Should show pip version associated with Python 3.11.9
```

### Dependency Installation
Install all required dependencies using the provided requirements.txt file:

```powershell
pip install -r requirements.txt
```

### Key Dependencies Explained:
- **fastapi**: Web framework for the REST API server
- **uvicorn**: ASGI server for running FastAPI applications
- **ibm-db**: IBM DB2 database connectivity
- **ibm-watsonx-ai**: IBM WatsonX AI model integration
- **ibm-watsonx-orchestrate**: WatsonX Orchestrate CLI and SDK
- **langchain-ibm**: LangChain integration for IBM services
- **pydantic**: Data validation and serialization
- **pandas**: Data manipulation and analysis
- **python-dotenv**: Environment variable management

---

## 2. WatsonX Orchestrate Integration

### IBM Environment Activation
WatsonX Orchestrate requires proper environment activation before deployment:

#### Step 1: Activate IBM Environment
```powershell
orchestrate env activate ibm-watsonx-orchestrate
```

#### Step 2: Provide API Key
When prompted for API key, enter:
```
UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc
```

**Important Notes:**
- The API key will not be visible while typing (security feature)
- Press Enter after entering the complete key
- You should see a confirmation message indicating successful authentication

#### Step 3: Verify Authentication
```powershell
orchestrate auth status
# Should show: Authenticated successfully
```

### Environment Variables Configuration
The system uses the following environment variables for WatsonX integration:

```
ORCHESTRATE_APIKEY=UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc
ORCHESTRATE_IAM_APIKEY=UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc
ORCHESTRATE_URL=https://api.us-south.watson-orchestrate.cloud.ibm.com/instances/f62c7e86-bfc2-4c3d-aefe-80f94473de05
ORCHESTRATE_AUTH_TYPE=iam
```

---

## 3. Backend Architecture Overview

### System Architecture
The DB2 Migration Tools use a session-based architecture designed for optimal performance with WatsonX Orchestrate:

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   WatsonX       │    │   FastAPI        │    │   Session       │
│   Orchestrate   │◄──►│   REST API       │◄──►│   Manager       │
│                 │    │   Server         │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │  Migration       │    │   Server-Side   │
                       │  Tools Core      │    │   Data Storage  │
                       │  Logic           │    │                 │
                       └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │   IBM DB2        │
                       │   Database       │
                       └──────────────────┘
```

### Key Architectural Benefits:
1. **Lightweight API Calls**: No large object passing through WatsonX
2. **Server-Side Storage**: Results cached and managed on backend
3. **Session Persistence**: Track progress across multiple interactions
4. **Automatic Cleanup**: Sessions auto-expire to manage resources
5. **Enhanced Performance**: Optimized for WatsonX Orchestrate environment

---

## 4. Tool Definition Generation

### deploy_tools_session.py Overview
This script is responsible for generating and deploying lightweight tool definitions to WatsonX Orchestrate.

#### Key Components:

##### SessionBasedOrchestrateDeployer Class
```python
class SessionBasedOrchestrateDeployer:
    def __init__(self):
        self.orchestrate_config = {
            "ORCHESTRATE_APIKEY": "UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc",
            "ORCHESTRATE_IAM_APIKEY": "UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc",
            "ORCHESTRATE_URL": "https://api.us-south.watson-orchestrate.cloud.ibm.com/instances/f62c7e86-bfc2-4c3d-aefe-80f94473de05",
            "ORCHESTRATE_AUTH_TYPE": "iam"
        }
```

##### Tool Definition Generation Process
The script generates OpenAPI 3.0 specifications for each migration tool:

1. **Extract Schema Tables**: Discovers all tables in a DB2 schema
2. **Create Migration Session**: Initializes a new migration workflow
3. **Discover Source Metadata**: Extracts detailed table metadata
4. **Execute Target DDL**: Creates target tables with automatic DDL generation
5. **Generate Mapping Rules**: Creates intelligent column mappings
6. **Generate PySpark Code**: Produces optimized migration code
7. **Automated Pipeline**: Complete end-to-end migration workflow

#### Tool Definitions Directory Structure
```
tool_definitions_session/
├── automated_migration_pipeline_tool.json
├── create_migration_session_tool.json
├── delete_migration_session_tool.json
├── discover_source_metadata_tool.json
├── execute_target_ddl_tool.json
├── extract_schema_tables_tool.json
├── generate_mapping_rules_tool.json
├── generate_pyspark_code_tool.json
├── get_migration_session_details_tool.json
└── list_migration_sessions_tool.json
```

#### Example Tool Definition Structure
Each tool definition follows OpenAPI 3.0 specification:

```json
{
  "openapi": "3.0.0",
  "info": {
    "title": "Tool Name",
    "description": "Tool description",
    "version": "2.0.0"
  },
  "servers": [{"url": "http://150.239.167.77:8000"}],
  "paths": {
    "/endpoint": {
      "post": {
        "operationId": "tool_operation_id",
        "summary": "Brief summary",
        "description": "Detailed description",
        "requestBody": { /* Request schema */ },
        "responses": { /* Response schema */ }
      }
    }
  }
}
```

### Deployment Process
```powershell
python deploy_tools_session.py
```

This script:
1. Creates tool definition JSON files
2. Deploys each tool to WatsonX Orchestrate
3. Verifies successful deployment
4. Provides deployment status and next steps

---

## 5. Session Management System

### session_manager.py Architecture
The Session Manager implements server-side data storage for migration workflows.

#### Core Components:

##### MigrationSession Class
```python
class MigrationSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at = datetime.now()
        self.last_accessed = datetime.now()
        self.data = {}  # Stores migration results
        self.metadata = {
            "source_schema": None,
            "target_schema": None,
            "table_names": [],
            "status": "initialized"
        }
```

##### SessionManager Class
```python
class SessionManager:
    def __init__(self, session_timeout_hours: int = 24):
        self.sessions: Dict[str, MigrationSession] = {}
        self.session_timeout = timedelta(hours=session_timeout_hours)
        self._lock = threading.RLock()
```

#### Key Features:

##### Session Lifecycle Management
1. **Creation**: Generate unique session ID using UUID4
2. **Storage**: Thread-safe data storage with automatic timestamping
3. **Retrieval**: Efficient data access with automatic cleanup
4. **Expiration**: Automatic cleanup after 24 hours of inactivity

##### Data Storage Methods
- `store_discovery_result()`: Stores metadata discovery results
- `store_ddl_result()`: Stores DDL generation results
- `store_execution_result()`: Stores table creation results
- `store_mapping_result()`: Stores mapping rules
- `store_pyspark_result()`: Stores generated PySpark code

##### Session Operations
- `create_session()`: Initialize new migration session
- `get_session()`: Retrieve session by ID
- `list_sessions()`: List all active sessions
- `delete_session()`: Remove specific session
- `cleanup_expired_sessions()`: Remove expired sessions

#### Session Data Flow
```
Session Creation
       ↓
Discovery Storage
       ↓
DDL Generation Storage
       ↓
Execution Results Storage
       ↓
Mapping Rules Storage
       ↓
PySpark Code Storage
```

---

## 6. API Server Implementation

### fastapi_server_session.py Overview
The FastAPI server provides REST endpoints for all migration tools with session-based architecture.

#### Key Features:

##### Server Configuration
```python
app = FastAPI(
    title="DB2 Migration Tools API - Session Based",
    description="Session-based DB2 migration tools for IBM WatsonX Orchestrate",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)
```

##### CORS Configuration
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

#### Default Connection String
```python
DEFAULT_CONNECTION_STRING = "DATABASE=bludb;HOSTNAME=26e9b519-6fea-4013-addb-8f232cbc3e92-ussouth.bt1ibm.db2.ibmappdomain.cloud;PORT=30350;SECURITY=SSL;UID=197b3158;PWD=vd1f93wGUIHi80qL"
```

#### Request/Response Models
The server uses Pydantic models for data validation:

##### CreateSessionRequest
```python
class CreateSessionRequest(BaseModel):
    source_schema: Optional[str] = Field(None, example="DATAPIPESRC")
    target_schema: Optional[str] = Field(None, example="DATAPIPETGT")
    table_names: Optional[Union[List[str], str]] = Field(None, example=["CREDIT_SCORE"])
    description: Optional[str] = Field(None, description="Session description")
```

##### DiscoverMetadataRequest
```python
class DiscoverMetadataRequest(BaseModel):
    session_id: Optional[str] = Field(None)
    source_schema: str = Field(..., example="DATAPIPESRC")
    table_names: Union[List[str], str] = Field(..., example=["CREDIT_SCORE"])
    connection_string: Optional[str] = Field(default=None)
```

#### API Endpoints Structure

##### Session Management Endpoints
- `POST /create-session`: Create new migration session
- `GET /sessions`: List all active sessions
- `GET /sessions/{session_id}`: Get session details
- `DELETE /sessions/{session_id}`: Delete session

##### Migration Pipeline Endpoints
- `POST /extract-schema-tables`: Extract all tables from schema
- `POST /discover-metadata`: Discover source table metadata
- `POST /generate-ddl`: Generate target DDL (removed from WatsonX flow)
- `POST /execute-ddl`: Execute DDL and create target tables
- `POST /generate-mapping-rules`: Generate column mappings
- `POST /generate-pyspark-code`: Generate migration code
- `POST /automated-pipeline`: Complete automated migration

#### Helper Functions

##### Data Validation and Parsing
```python
def safe_json_parse(value, field_name: str = "field"):
    """Safely parse JSON string to object"""

def ensure_list(value, field_name: str = "field"):
    """Ensure a value is a list"""

def ensure_boolean(value, field_name: str = "field"):
    """Ensure a value is a boolean"""

def get_connection_string(provided_conn_str: Optional[str]) -> str:
    """Get connection string with validation"""
```

#### Error Handling
The server implements comprehensive error handling:

```python
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )
```

---

## 7. Migration Tools Core Logic

### comprehensive_migration_tools.py Overview
This module contains the core migration logic and tool implementations.

#### Key Components:

##### Database Configuration
```python
# Default connection strings
DB2_SRC_CONN = "DATABASE=bludb;HOSTNAME=26e9b519-6fea-4013-addb-8f232cbc3e92-ussouth.bt1ibm.db2.ibmappdomain.cloud;PORT=30350;SECURITY=SSL;UID=197b3158;PWD=vd1f93wGUIHi80qL"
DB2_TGT_CONN = DB2_SRC_CONN

# Snowflake configuration
SNOWFLAKE_USER = "dbmigproj"
SNOWFLAKE_PASSWORD = "Dbmigproj!@7890"
SNOWFLAKE_ACCOUNT = "SLFXMVN-VO76791"
```

##### Type Mapping Systems
```python
DB2_TO_DB2_TYPE_MAP = {
    "SMALLINT": "SMALLINT", "INTEGER": "INTEGER", "BIGINT": "BIGINT",
    "DECIMAL": "DECIMAL", "NUMERIC": "NUMERIC",
    "REAL": "REAL", "DOUBLE": "DOUBLE", "FLOAT": "FLOAT",
    "CHARACTER": "CHAR", "VARCHAR": "VARCHAR", "CLOB": "CLOB",
    # ... additional mappings
}
```

#### Core Migration Tools:

##### 1. extract_schema_tables
**Purpose**: Discover all available tables in a DB2 schema
**Input**: Schema name, optional connection string, include_views flag
**Output**: List of tables with metadata (name, type, remarks, creation date, row count)

**Key Features**:
- Comprehensive table discovery
- View inclusion option
- Row count estimation
- Error handling for access issues

##### 2. discover_source_metadata
**Purpose**: Extract detailed metadata for specific tables
**Input**: Schema name, table names list, connection string
**Output**: Complete table structures including columns, data types, constraints

**Process Flow**:
1. Validate connection to source database
2. Query SYSCAT.COLUMNS for detailed column information
3. Extract data types, lengths, scale, nullable status
4. Compile comprehensive metadata structure

##### 3. generate_target_ddl (Removed from WatsonX Flow)
**Note**: This tool has been removed from the WatsonX Orchestrate workflow but remains available for direct API access.

##### 4. execute_target_ddl
**Purpose**: Create target tables with automatic server-side DDL generation
**Input**: Session ID, target schema, force_recreate flag, connection string
**Output**: Table creation results and status

**Enhanced Features**:
- Automatic DDL generation from session metadata
- Fallback mechanisms for robust operation
- Table existence checking
- Force recreation options
- Comprehensive error reporting

##### 5. generate_mapping_rules
**Purpose**: Create intelligent column mappings between source and target
**Input**: Session ID, mapping strategy
**Output**: Detailed mapping rules with transformation logic

**Mapping Strategies**:
- **Direct**: One-to-one column mapping
- **Intelligent**: Name similarity and type compatibility
- **Custom**: User-defined mapping rules

##### 6. generate_ai_enhanced_pyspark_code
**Purpose**: Generate optimized PySpark migration code
**Input**: Session ID, AI enhancement flag, optimization level
**Output**: Complete PySpark migration script

**AI Enhancement Features**:
- WatsonX AI integration for code optimization
- Performance tuning suggestions
- Error handling patterns
- Monitoring and logging integration

##### 7. automated_db2_migration_pipeline
**Purpose**: Complete end-to-end migration in single workflow
**Input**: Source/target schemas, table names, configuration options
**Output**: Comprehensive migration results

**Pipeline Stages**:
1. Source metadata discovery
2. Target DDL generation and execution
3. Mapping rules creation
4. PySpark code generation
5. Optional data migration execution

#### Utility Functions:

##### Database Connection Management
```python
def setup_db2_cli_driver():
    """Setup IBM DB2 CLI driver path for Windows"""

def build_db2_column_ddl(db2_type: str, length: int, scale: int) -> str:
    """Build DB2 column DDL with proper data types"""

def build_snowflake_column_ddl(db2_type: str, length: int, scale: int) -> str:
    """Build Snowflake column DDL from DB2 type"""
```

##### WatsonX AI Integration
```python
async def watsonx_generate_text(prompt: str, temperature: float = 0.2, max_tokens: int = 4096) -> Optional[str]:
    """Generate text using WatsonX AI model"""
```

---

## 8. Deployment Process

### Complete Deployment Workflow

#### Step 1: Environment Preparation
```powershell
# Ensure Python 3.11.9 is installed
python --version

# Install dependencies
pip install -r requirements.txt

# Activate IBM environment
orchestrate env activate ibm-watsonx-orchestrate
```

#### Step 2: Backend Server Startup
```powershell
# Start the FastAPI server
python fastapi_server_session.py
```

**Expected Output**:
```
🚀 Starting DB2 Migration Tools API Server - Session Based
======================================================================
🌐 Host: 0.0.0.0
🔌 Port: 8000
📖 API Documentation: http://0.0.0.0:8000/docs
INFO:     Started server process [XXXX]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

#### Step 3: Tool Deployment to WatsonX
```powershell
# Deploy tools to WatsonX Orchestrate
python deploy_tools_session.py
```

**Expected Output**:
```
WatsonX Orchestrate Session-Based Tool Deployment
======================================================================
Step 1: Creating session-based tool definitions...
✅ Tool definition created: extract_schema_tables
✅ Tool definition created: create_migration_session
✅ Tool definition created: discover_source_metadata
... (additional tools)

Step 2: Deploying tools to Orchestrate...
✅ Successfully deployed: extract_schema_tables
✅ Successfully deployed: create_migration_session
... (deployment confirmations)

Step 3: Verifying deployments...
📋 Currently deployed tools:
- extract_schema_tables (Status: Active)
- create_migration_session (Status: Active)
... (verification results)
```

#### Step 4: Verification
1. **Check API Documentation**: Visit `http://localhost:8000/docs`
2. **Test Health Endpoint**: `curl http://localhost:8000/health`
3. **Verify WatsonX Integration**: Check tools in WatsonX Orchestrate interface

---

## 9. Usage Examples

### Session-Based Migration Workflow

#### Example 1: Complete Migration Workflow
```python
# 1. Create migration session
session_response = requests.post("http://localhost:8000/create-session", json={
    "source_schema": "DATAPIPESRC",
    "target_schema": "DATAPIPETGT",
    "description": "Credit score table migration"
})
session_id = session_response.json()["session_id"]

# 2. Extract available tables
tables_response = requests.post("http://localhost:8000/extract-schema-tables", json={
    "source_schema": "DATAPIPESRC"
})

# 3. Discover metadata for specific tables
discover_response = requests.post("http://localhost:8000/discover-metadata", json={
    "session_id": session_id,
    "source_schema": "DATAPIPESRC",
    "table_names": ["CREDIT_SCORE"]
})

# 4. Execute DDL (with automatic generation)
execute_response = requests.post("http://localhost:8000/execute-ddl", json={
    "session_id": session_id,
    "force_recreate": True
})

# 5. Generate mapping rules
mapping_response = requests.post("http://localhost:8000/generate-mapping-rules", json={
    "session_id": session_id,
    "mapping_strategy": "intelligent"
})

# 6. Generate PySpark code
code_response = requests.post("http://localhost:8000/generate-pyspark-code", json={
    "session_id": session_id,
    "use_ai_enhancement": True
})
```

#### Example 2: Automated Pipeline
```python
# Single call for complete migration
pipeline_response = requests.post("http://localhost:8000/automated-pipeline", json={
    "source_schema": "DATAPIPESRC",
    "target_schema": "DATAPIPETGT",
    "table_names": ["CREDIT_SCORE", "CUSTOMER_DATA"],
    "mapping_strategy": "intelligent",
    "force_recreate_targets": True,
    "execute_migration": False
})
```

### WatsonX Orchestrate Usage

#### Tool Invocation Pattern
1. **Extract Schema Tables**: `extract_schema_tables(source_schema="DATAPIPESRC")`
2. **Create Session**: `create_migration_session(source_schema="DATAPIPESRC", target_schema="DATAPIPETGT")`
3. **Discover Metadata**: `discover_source_metadata(session_id="uuid", table_names=["CREDIT_SCORE"])`
4. **Execute DDL**: `execute_target_ddl(session_id="uuid", force_recreate=True)`
5. **Generate Mappings**: `generate_mapping_rules(session_id="uuid")`
6. **Generate Code**: `generate_pyspark_code(session_id="uuid")`

---

## 10. Troubleshooting

### Common Issues and Solutions

#### 1. Python Version Issues
**Problem**: ImportError or compatibility issues
**Solution**: Ensure Python 3.11.9 is installed and active
```powershell
python --version  # Should show 3.11.9
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

#### 2. IBM DB2 Connection Issues
**Problem**: "ibm_db" module not found or connection failures
**Solution**: 
```powershell
# Reinstall IBM DB2 driver
pip uninstall ibm_db
pip install ibm_db

# Check connection string format
# Ensure: DATABASE=X;HOSTNAME=X;PORT=X;SECURITY=SSL;UID=X;PWD=X
```

#### 3. WatsonX Orchestrate Authentication
**Problem**: Authentication failures
**Solution**:
```powershell
# Re-activate environment
orchestrate env activate ibm-watsonx-orchestrate

# Check authentication status
orchestrate auth status

# If failed, re-enter API key
# UeoDLyQoRklpGktoKMNhkM0fc2UNBI-5bpDPnxpDlDIc
```

#### 4. Server Startup Issues
**Problem**: FastAPI server fails to start
**Solution**:
```powershell
# Check port availability
netstat -ano | findstr :8000

# Kill existing processes if needed
taskkill /PID <process_id> /F

# Restart server
python fastapi_server_session.py
```

#### 5. Tool Deployment Failures
**Problem**: Tools not deploying to WatsonX
**Solution**:
1. Verify server is running on correct port (8000)
2. Check network connectivity to WatsonX Orchestrate
3. Validate API key authentication
4. Review tool definition JSON structure

#### 6. Session Management Issues
**Problem**: Session not found or expired
**Solution**:
```python
# Check active sessions
response = requests.get("http://localhost:8000/sessions")

# Create new session if needed
session_response = requests.post("http://localhost:8000/create-session", json={
    "source_schema": "DATAPIPESRC",
    "target_schema": "DATAPIPETGT"
})
```

### Debug Endpoints
The API provides debug endpoints for troubleshooting:

- `GET /health`: Server health check
- `GET /sessions`: List all active sessions
- `GET /sessions/{session_id}`: Detailed session information
- `POST /debug-ddl-request`: Debug DDL generation requests

### Log Analysis
Monitor server logs for detailed error information:
```
INFO:     Started server process [XXXX]
🔍 Discovering metadata for session XXXX
✅ Discovery results stored in session XXXX
❌ Error processing table: [detailed error message]
```

---

## Summary

This comprehensive guide covers the complete setup, deployment, and usage of the DB2 Migration Tools with WatsonX Orchestrate integration. The session-based architecture provides optimal performance and user experience while maintaining robust error handling and scalability.

### Key Benefits:
- **Lightweight Integration**: Minimal data passing through WatsonX
- **Server-Side Storage**: Efficient caching and session management
- **Comprehensive Toolset**: Complete migration workflow coverage
- **AI Enhancement**: WatsonX AI integration for code optimization
- **Robust Architecture**: Error handling and fallback mechanisms
- **Easy Deployment**: Automated tool definition generation and deployment

### Next Steps:
1. Follow the deployment process step by step
2. Test individual tools using the API documentation
3. Integrate with WatsonX Orchestrate workflows
4. Monitor performance and logs
5. Scale as needed for production workloads

For additional support or questions, refer to the troubleshooting section or contact the development team.

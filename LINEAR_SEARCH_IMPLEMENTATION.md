# Linear Search Implementation

## Overview
All agents (TIBCO, Workato, Spotfire) now implement a **linear search approach** that follows a sequential search pattern:

```
File Operations → Excel Vector DB → PDF Vector DB → LLM Fallback
```

## Search Sequence

### 1. File Operations Check
- Verify accessibility of Excel files and PDF documents
- Log file status (✅ available / ❌ not found)
- Ensure required files exist before proceeding

### 2. Excel Vector DB Search
- Search structured data stored in Excel files
- Create vector database from Excel content if not exists
- Use similarity search to find relevant matches
- Return immediately if relevant context found

### 3. PDF Vector DB Search
- Search documentation stored in PDF files
- Create vector database from PDF content if not exists
- Use similarity search to find relevant matches
- Return immediately if relevant context found

### 4. LLM Fallback
- Generate AI response using Gemini model
- Used only when vector databases don't provide relevant results
- Provides general technical assistance

## Agent Implementation

### TIBCO Agent
```python
# Linear search in tibco_agent.py
def ask(self, query, project='jsw'):
    # Step 1: File Operations Check
    # Step 2: Excel Vector DB Search
    # Step 3: PDF Vector DB Search  
    # Step 4: LLM Fallback
```

### Workato Agent
```python
# Linear search in workato_agent.py
def ask(self, query):
    # Step 1: File Operations Check
    # Step 2: Excel Vector DB Search (with creation)
    # Step 3: PDF Vector DB Search
    # Step 4: LLM Fallback
```

### Spotfire Agent
```python
# Linear search in spotfire_agent.py
def ask(self, query):
    # Step 1: File Operations Check
    # Step 2: Excel Vector DB Search (existing knowledge base)
    # Step 3: PDF Vector DB Search (with creation)
    # Step 4: LLM Fallback
```

## Key Features

### Sequential Processing
- Each step is executed in order
- Process stops and returns result when relevant data is found
- No parallel processing - pure linear approach

### Vector Database Management
- Automatic creation of vector databases if they don't exist
- Persistent storage for future queries
- Efficient similarity search using embeddings

### Context Relevance Check
- AI-powered relevance validation
- Returns "CONTEXT_NOT_RELEVANT" if data doesn't match query
- Ensures high-quality responses

### Comprehensive Logging
- Detailed logging at each step
- Clear indication of which source provided the response
- Error handling and fallback mechanisms

## API Integration

### Enhanced Web Search Endpoint
```python
POST /api/websearch
{
    "query": "your question",
    "search_type": "linear",  // or "web"
    "project": "jsw"         // for TIBCO projects
}
```

### Direct Linear Search Endpoint
```python
POST /api/linear-search
{
    "query": "your question",
    "project": "jsw"
}
```

### Chat Integration
```python
POST /api/chat
{
    "query": "your question",
    "tool": "tibco",           // tibco, workato, spotfire
    "use_linear_search": true,
    "project": "jsw"
}
```

## Benefits

1. **Structured Approach**: Clear, predictable search sequence
2. **Efficient Processing**: Stops at first relevant result
3. **Comprehensive Coverage**: Searches all available data sources
4. **Fallback Safety**: Always provides a response via LLM
5. **Consistent Implementation**: Same approach across all agents

## Testing

Run the comprehensive test:
```bash
python test_all_agents_linear.py
```

This will test the linear search implementation across all three agents with sample queries.

## Files Modified

1. `src/agents/tibco_agent.py` - Updated ask() method
2. `src/agents/workato_agent.py` - Updated ask() method  
3. `src/agents/spotfire_agent.py` - Updated ask() method
4. `src/utils/linear_search.py` - New linear search engine
5. `src/utils/simple_web_search.py` - Enhanced with linear search
6. `main.py` - Added linear search API endpoints

## Usage Example

```python
from src.agents.tibco_agent import Intelligent_TIBCO_Agent

agent = Intelligent_TIBCO_Agent()
response = agent.ask("How to fix connection timeout?", project='jsw')

# The agent will:
# 1. Check file accessibility
# 2. Search Excel vector DB
# 3. Search PDF vector DB  
# 4. Use LLM fallback if needed
```

The linear search approach ensures consistent, reliable, and comprehensive query processing across all agents.
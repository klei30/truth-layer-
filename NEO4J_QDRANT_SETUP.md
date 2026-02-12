# Neo4j and Qdrant Setup Guide

## Quick Start with Docker

Start both Neo4j and Qdrant with one command:

```bash
docker-compose -f docker-compose.neo4j-qdrant.yml up -d
```

### Access Points

**Neo4j:**
- Browser UI: http://localhost:7474
- Bolt Protocol: bolt://localhost:7687
- Username: `neo4j`
- Password: `truthlayer_neo4j_2024`

**Qdrant:**
- REST API: http://localhost:6333
- gRPC API: localhost:6334
- Dashboard: http://localhost:6333/dashboard

### Verify Services

Check if services are running:
```bash
docker ps
```

Test Neo4j connection:
```bash
python scripts/test_neo4j_connection.py
```

### Stop Services

```bash
docker-compose -f docker-compose.neo4j-qdrant.yml down
```

### Remove Data (Fresh Start)

```bash
docker-compose -f docker-compose.neo4j-qdrant.yml down -v
```

## Manual Installation (Alternative)

### Neo4j Desktop
1. Download from: https://neo4j.com/download/
2. Create new database
3. Set password to: `truthlayer_neo4j_2024`
4. Start database

### Qdrant Local
```bash
docker run -p 6333:6333 -p 6334:6334 \
    -v $(pwd)/qdrant_storage:/qdrant/storage \
    qdrant/qdrant
```

## Troubleshooting

### Port Already in Use
If ports 7687 or 6333 are in use:
```bash
# Find process using port
netstat -ano | findstr :7687
netstat -ano | findstr :6333

# Kill process (Windows)
taskkill /PID <PID> /F
```

### Connection Refused
- Ensure Docker is running
- Check if services are healthy: `docker-compose -f docker-compose.neo4j-qdrant.yml ps`
- View logs: `docker-compose -f docker-compose.neo4j-qdrant.yml logs`

### Memory Issues
Neo4j is configured with 2GB heap, 1GB page cache. Adjust in docker-compose.neo4j-qdrant.yml if needed.

# API Reference

## Base URL

| Environment | URL |
|-------------|-----|
| Local | `http://localhost:8000` |
| Azure | `https://<your-app>.azurecontainerapps.io` |

All endpoints return JSON. Request bodies must be sent as `application/json`.

---

## Endpoints

### Health Check

```
GET /health
```

Returns the service health status.

**Response** `200 OK`

```json
{
  "status": "healthy"
}
```

---

### Create Assessment

```
POST /api/assessments
```

Creates a new impact assessment and runs the EstimationAgent to produce a cost estimate.

**Request Body**

```json
{
  "title": "New warehouse build",
  "description": "Construct a 50,000 sq ft distribution warehouse in Melbourne",
  "category": "construction",
  "complexity": "high",
  "metadata": {
    "region": "AU",
    "square_footage": 50000
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | Yes | Short title of the assessment. |
| `description` | string | Yes | Detailed description of the project. |
| `category` | string | Yes | Category for historical matching (e.g. `construction`, `it`, `environmental`). |
| `complexity` | string | Yes | One of `low`, `medium`, `high`. |
| `metadata` | object | No | Arbitrary key-value pairs for additional context. |

**Response** `201 Created`

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "title": "New warehouse build",
  "description": "Construct a 50,000 sq ft distribution warehouse in Melbourne",
  "category": "construction",
  "complexity": "high",
  "metadata": {
    "region": "AU",
    "square_footage": 50000
  },
  "estimate": {
    "estimated_cost": 4500000.00,
    "confidence": 0.82,
    "based_on_records": 15,
    "complexity_multiplier": 1.5
  },
  "status": "estimated",
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:01Z"
}
```

---

### List Assessments

```
GET /api/assessments
```

Returns all assessments, ordered by most recent first.

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `category` | string | — | Filter by category. |
| `status` | string | — | Filter by status (`pending`, `estimated`, `error`). |
| `limit` | integer | 50 | Maximum number of results. |
| `offset` | integer | 0 | Number of results to skip. |

**Response** `200 OK`

```json
{
  "items": [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "title": "New warehouse build",
      "category": "construction",
      "complexity": "high",
      "estimate": {
        "estimated_cost": 4500000.00,
        "confidence": 0.82
      },
      "status": "estimated",
      "created_at": "2026-01-15T10:30:00Z"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

---

### Get Assessment

```
GET /api/assessments/{id}
```

Returns a single assessment by ID.

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `id` | string (UUID) | The assessment ID. |

**Response** `200 OK`

```json
{
  "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "title": "New warehouse build",
  "description": "Construct a 50,000 sq ft distribution warehouse in Melbourne",
  "category": "construction",
  "complexity": "high",
  "metadata": {
    "region": "AU",
    "square_footage": 50000
  },
  "estimate": {
    "estimated_cost": 4500000.00,
    "confidence": 0.82,
    "based_on_records": 15,
    "complexity_multiplier": 1.5
  },
  "status": "estimated",
  "created_at": "2026-01-15T10:30:00Z",
  "updated_at": "2026-01-15T10:30:01Z"
}
```

---

### Re-run Estimation

```
POST /api/assessments/{id}/estimate
```

Re-runs the EstimationAgent on an existing assessment. Useful when historical data has been updated.

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `id` | string (UUID) | The assessment ID. |

**Response** `200 OK`

Returns the updated assessment (same schema as [Get Assessment](#get-assessment)).

---

## Model Schemas

### AssessmentRequest

```json
{
  "title": "string",
  "description": "string",
  "category": "string",
  "complexity": "low | medium | high",
  "metadata": {}
}
```

### AssessmentResponse

```json
{
  "id": "string (UUID)",
  "title": "string",
  "description": "string",
  "category": "string",
  "complexity": "string",
  "metadata": {},
  "estimate": "Estimate | null",
  "status": "pending | estimated | error",
  "created_at": "string (ISO 8601)",
  "updated_at": "string (ISO 8601)"
}
```

### Estimate

```json
{
  "estimated_cost": "number",
  "confidence": "number (0-1)",
  "based_on_records": "integer",
  "complexity_multiplier": "number"
}
```

---

## Error Responses

### 422 Unprocessable Entity

Returned when the request body fails validation.

```json
{
  "detail": [
    {
      "loc": ["body", "category"],
      "msg": "Field required",
      "type": "missing"
    }
  ]
}
```

### 404 Not Found

Returned when the requested assessment does not exist.

```json
{
  "detail": "Assessment not found"
}
```

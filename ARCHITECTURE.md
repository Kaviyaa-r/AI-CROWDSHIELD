# CrowdShield Architecture

## System Overview

CrowdShield is a full-stack crowd monitoring system with:
1. **Streamlit Frontend** — Real-time dashboard and admin panel
2. **FastAPI Backend** — REST API for detection and analysis
3. **Detection Engine** — HOG/Haar (local) + YOLO-ready (external)
4. **Analytics Pipeline** — Anomaly, flow, and behavior analysis
5. **Data Layer** — SQLite (dev) or PostgreSQL (production)

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      USER CLIENTS                            │
│  (Web Browser: Streamlit @ localhost:8501)                   │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP
                               ▼
┌─────────────────────────────────────────────────────────────┐
│              STREAMLIT FRONTEND (app.py)                     │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ • Real-time video display                             │ │
│  │ • Risk metrics (count, level, confidence)             │ │
│  │ • Time-series crowd density chart                     │ │
│  │ • Audio alerts (warning/critical/siren)              │ │
│  │ • Admin Panel (config, logs, SOS control)            │ │
│  │ • CSV export                                          │ │
│  └────────────────────────────────────────────────────────┘ │
│                           │ HTTP                            │
│                           ▼                                  │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ API Client (requests library)                         │ │
│  │  • Sends frame to /detect (every Nth frame)          │ │
│  │  • Handles fallback to local detection if API down   │ │
│  │  • Renders boxes and risk classification             │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────┬──────────────────────────────┘
                              │ REST
                              ▼
┌──────────────────────────────────────────────────────────────┐
│           FASTAPI BACKEND (api/main.py)                      │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │ HTTP Routes                                            │ │
│  │  • POST /detect — Image → Detection result            │ │
│  │  • POST /analyze — Image → Full DL analysis           │ │
│  │  • GET  /logs — Recent incidents                      │ │
│  │  • POST /alert — Trigger alerts                       │ │
│  │  • POST /auth/login — Authenticate users             │ │
│  │  • GET  /config — Event configuration                │ │
│  │  • POST /config — Update settings                    │ │
│  └─────────────────────────────────────────────────────────┘ │
│                           │                                   │
│         ┌─────────────────┼─────────────────┐               │
│         ▼                 ▼                 ▼               │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  Detection  │  │  Analytics   │  │  Data Layer    │  │
│  │   Engine    │  │   Pipeline   │  │  (Database)    │  │
│  └─────────────┘  └──────────────┘  └────────────────┘  │
│         │                 │                 │              │
│         ▼                 ▼                 ▼              │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ DETECTION (modules/detector.py)                    │ │
│  │  • HOG person detector (cv2)                       │ │
│  │  • Haar cascade faces (fallback)                   │ │
│  │  • Configurable resize & frame skip               │ │
│  │  • Returns: count, boxes, risk level              │ │
│  │  • YOLO-compatible API for upgrade                │ │
│  └─────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ ANALYTICS (modules/dl_analysis.py)                 │ │
│  │  • AnomalyDetector (Z-score based)                 │ │
│  │  • CrowdFlowAnalyzer (centroid tracking)           │ │
│  │  • BehaviorAnalyzer (risk scoring)                 │ │
│  │  • Returns: anomaly score, flow vectors,           │ │
│  │    behavior classification, recommendations        │ │
│  └─────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────┐ │
│  │ DATABASE (modules/database.py)                     │ │
│  │  • SQLite (WAL mode, check_same_thread=False)     │ │
│  │  • Tables: incidents, users, event_config        │ │
│  │  • get_conn() — Connection helper                │ │
│  │  • log_incident() — Insert detection              │ │
│  │  • get_logs() — Query pandas DataFrame            │ │
│  │  • PostgreSQL option for production              │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────┐
│              PERSISTENT STORAGE                              │
│  ┌──────────────────┐              ┌─────────────────────┐ │
│  │  SQLite (Dev)    │              │ PostgreSQL (Prod)   │ │
│  │  crowd_shield_   │              │ (Optional)          │ │
│  │  logs.db         │              │                     │ │
│  │  ✓ Single file   │              │ ✓ Multi-client      │ │
│  │  ✓ Easy backup   │              │ ✓ Concurrent        │ │
│  │  ✗ Slow under    │              │ ✓ Advanced queries  │ │
│  │    concurrent    │              │ ✓ Replication       │ │
│  │    load          │              │ ✓ Encryption        │ │
│  └──────────────────┘              └─────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Streamlit Frontend (`app.py`, `pages/Admin_Panel.py`)

**Responsibilities:**
- Render real-time video stream with detection boxes
- Display KPIs (count, risk, incidents)
- Generate time-series crowd density chart
- Trigger audio alerts based on risk level
- Manage user session and authentication
- Control monitoring start/stop
- Configure thresholds and settings

**Data Flow:**
```
Webcam/Video File
       │
       ▼
get_frame() → resize → send_frame_to_api() → {count, risk, boxes}
       │                                            │
       ├─ Display frame with boxes in Streamlit    │
       └─ If API unavailable: fallback to          │
         local detector.detect_crowd()             │
```

**Key Functions:**
- `send_frame_to_api(frame)` — HTTP POST to /detect, handles failures gracefully
- `render_stats()` — Update KPI metrics and alerts
- `play_audio(risk_level)` — Generate and play alert tone via st.audio()

### 2. FastAPI Backend (`api/main.py`)

**Responsibilities:**
- Expose HTTP REST endpoints for detection, analysis, and config
- Manage authentication (local DB + OAuth)
- Orchestrate detection + analytics pipeline
- Log all incidents to database
- Handle concurrent requests from Streamlit

**Endpoints:**

| Method | Path | Input | Output |
|--------|------|-------|--------|
| GET | /health | — | `{status: "ok", timestamp}` |
| POST | /detect | image (multipart) | `{count, risk, boxes}` |
| POST | /analyze | image (multipart) | `{analysis: {anomaly, flow, behavior, risk}}` |
| GET | /logs | limit=50 | `{logs: [{...}]}` |
| DELETE | /logs | — | `{success}` |
| POST | /alert | AlertEvent | `{success}` |
| GET | /config | — | `{config: {...}}` |
| POST | /config | ConfigUpdate | `{success}` |
| POST | /auth/login | LoginRequest | `{success, role}` |
| POST | /auth/register | LoginRequest | `{success}` |
| POST | /analyze/reset | — | `{success}` |

### 3. Detection Engine (`modules/detector.py`)

**Responsibilities:**
- Detect persons in images using HOG
- Fallback to Haar cascades for faces if HOG returns 0
- Classify risk level based on count
- Return bounding boxes for visualization

**Algorithm:**
```
Input: Frame (BGR image)
  1. Resize to configured width (faster processing)
  2. Convert to grayscale
  3. Run HOG person detector
  4. If count > 0: return boxes
  5. Else: try Haar face detector (webcam close-ups)
  6. Classify risk: count → Low/Medium/High
Output: (frame_with_boxes, count, boxes)
```

**Configuration:**
- `resize_width` — Image width (0 = auto, lower = faster)
- `threshold_high` — Count for "High" risk
- `threshold_medium` — Count for "Medium" risk

### 4. Analytics Pipeline (`modules/dl_analysis.py`)

**Responsibilities:**
- Detect anomalies in crowd density over time
- Analyze crowd flow direction and magnitude
- Predict behavior types (stampede risk, normal, etc.)
- Generate recommendations for operators

**Components:**

#### A. AnomalyDetector
```
Input: Crowd counts over 30-frame window
Algorithm:
  1. Compute mean and std of crowd counts
  2. Calculate Z-score of recent frames
  3. anomaly_score = normalized Z-score
Output: (score [0-1], details)
```

#### B. CrowdFlowAnalyzer
```
Input: Bounding boxes from two consecutive frames
Algorithm:
  1. Compute centroid of current boxes
  2. Compare with previous frame centroid
  3. Compute displacement (dx, dy)
  4. flow_magnitude = sqrt(dx² + dy²)
  5. flow_direction = direction with larger displacement
Output: {magnitude, direction, movement_type}
```

#### C. BehaviorAnalyzer
```
Input: crowd_count, flow_magnitude, anomaly_score
Algorithm:
  1. Score risk factors:
     - High anomaly → +0.4
     - High flow → +0.3
     - High count + high flow → +0.2
  2. behavior_type = classify(risk_score)
  3. Generate mitigation recommendations
Output: {behavior_type, risk_score, recommendations}
```

### 5. Database Layer (`modules/database.py`)

**Tables:**

```sql
incidents (
  id INTEGER PRIMARY KEY,
  timestamp TEXT,
  risk_level TEXT,
  crowd_count INTEGER,
  description TEXT,
  image_path TEXT
)

users (
  username TEXT PRIMARY KEY,
  password TEXT,
  role TEXT
)

event_config (
  key TEXT PRIMARY KEY,
  value TEXT
)
```

**Key Functions:**
- `get_conn()` — Create connection with WAL mode and defensive settings
- `init_db()` — Create tables, seed default admin
- `log_incident(risk, count, description)` — Insert detection
- `get_logs(limit)` — Return pandas DataFrame of incidents
- `get_user(username)` — Fetch user credentials
- `get_config()` / `update_config()` — Event settings

### 6. Audio Alerts (`modules/audio_alerts.py`)

**Responsibilities:**
- Generate synthetic alert tones (not pre-recorded)
- Create warning/critical/siren tones on-the-fly
- Convert to WAV bytes for Streamlit playback

**Tone Types:**
- **Warning** (600 Hz, 1.5s) — Medium risk
- **Critical** (1200 Hz, 1.5s) — High risk
- **Siren** (swept 800-1200 Hz, 2s) — Emergency

## Data Flow Examples

### Example 1: Real-time Monitoring (Frame → API → Display)

```
1. User clicks "Start Monitoring"
   → st.session_state.monitoring_active = True

2. Main loop (every 33ms @ 30fps):
   frame = stream.get_frame()
   
3. Every frame_skip-th frame:
   result = send_frame_to_api(frame)
   
4. API receives POST /detect:
   detector.detect_crowd(img)
   → count, boxes, risk
   → log_incident(risk, count, "API detection")
   
5. Streamlit displays:
   - Video with boxes
   - KPIs: count, risk
   - Chart: crowd density over time
   - Audio: if risk > threshold
   
6. Every log_interval seconds:
   → Incident saved to DB
```

### Example 2: Advanced Analysis (Per-API-Request)

```
1. Streamlit sends frame to POST /analyze

2. API execution:
   frame → detector.detect_crowd() → count, boxes
   
   anomaly_score = anomaly_detector.detect_anomaly()
   flow_info = flow_analyzer.analyze_flow(boxes)
   behavior = behavior_analyzer.analyze(count, flow_magnitude, anomaly_score)
   
3. Return comprehensive analysis:
   {
     "crowd_count": 25,
     "anomaly_analysis": {
       "score": 0.65,
       "details": {"reason": "spike_detected"}
     },
     "flow_analysis": {
       "flow_magnitude": 3.2,
       "flow_direction": "right"
     },
     "behavior_analysis": {
       "behavior_type": "elevated_risk",
       "risk_score": 0.45,
       "recommendations": [...]
     }
   }

4. Streamlit displays all metrics and suggestions
```

## Deployment Options

### Option 1: Local Development
```
Streamlit: localhost:8501
FastAPI:  localhost:8000
Database: SQLite (crowd_shield_logs.db)
```

### Option 2: Docker Compose
```
services:
  api:        port 8000 (FastAPI)
  streamlit:  port 8501 (Streamlit)
  postgres:   port 5432 (optional)
```

### Option 3: Kubernetes (Future)
```
Deployment: FastAPI replicas
Service: API (port 8000)
StatefulSet: PostgreSQL (persistent volume)
Ingress: Streamlit + API gateway
```

## Scalability Considerations

### Bottlenecks
1. **Detection** — HOG is slow on high-res; YOLO is ~10x faster
2. **Database** — SQLite OK for single machine; PostgreSQL for multi-instance
3. **Memory** — Frame buffering; 30fps @ 1080p ≈ 10 MB/s

### Optimization Strategies
1. **Frame Skip** — Process 1/N frames (in-app slider)
2. **Resolution** — Lower resize_width (configurable)
3. **Async Processing** — Queue detection jobs (future)
4. **GPU Acceleration** — YOLO on GPU; TensorRT for inference
5. **Caching** — Cache model weights, preprocess frames
6. **Horizontal Scaling** — Multiple API instances behind load balancer

## Security Architecture

### Current (Development)
- SQLite file database
- Plaintext passwords (for demo)
- CORS wide open
- No HTTPS

### Production Requirements
1. **Authentication**
   - JWT or OAuth2 tokens
   - Rate limiting per user
   - Session management

2. **Transport**
   - HTTPS/TLS only
   - API gateway (nginx/Kong)

3. **Data**
   - PostgreSQL with encryption
   - Encrypted password hashing (bcrypt, argon2)
   - Audit logging

4. **Infrastructure**
   - Kubernetes with RBAC
   - Network policies
   - Secret management (Vault, K8s Secrets)
   - Regular patching

## Testing Strategy

### Unit Tests
- `test_detector.py` — HOG detection accuracy
- `test_analyzer.py` — Anomaly/flow/behavior logic
- `test_database.py` — CRUD operations

### Integration Tests
- `test_api.py` — Endpoint contracts
- `test_streamlit_api_client.py` — API client behavior

### Load Tests
- `locust` — Concurrent frame submissions
- Measure: latency, throughput, CPU/memory usage

## Future Enhancements

### Short Term
- [ ] YOLO detection endpoint
- [ ] PostgreSQL migration scripts
- [ ] Unit tests (>80% coverage)
- [ ] GitHub Actions CI/CD

### Medium Term
- [ ] WebSocket for real-time updates
- [ ] Person tracking across frames
- [ ] Heat map visualization
- [ ] Mobile app (React Native)
- [ ] SMS/email alerts

### Long Term
- [ ] Edge deployment (Jetson, Coral)
- [ ] Federated learning for privacy
- [ ] Multi-camera calibration
- [ ] 3D crowd density estimation
- [ ] Kubernetes Helm charts
- [ ] Commercial SaaS offering

# CrowdShield — Quick Reference Card

## 🚀 Start Services (2 Terminals)

```bash
# Terminal 1 — API Backend
cd crowd_shield
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 — Streamlit Frontend
cd crowd_shield
streamlit run app.py
```

**URLs:**
- Dashboard: http://localhost:8501
- API Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

**Default Login:** `admin` / `admin123`

---

## 📊 API Quick Test

```bash
# Health check
curl http://localhost:8000/health

# Detect in image
curl -X POST http://localhost:8000/detect \
  -F "file=@image.jpg"

# Get incident logs
curl http://localhost:8000/logs?limit=10

# Get configuration
curl http://localhost:8000/config
```

---

## 🎮 Dashboard Controls

| Control | Purpose | Default |
|---------|---------|---------|
| Video Source | Webcam or Video File | Webcam |
| Start/Stop | Begin/end monitoring | Off |
| Frame Skip | Every Nth frame | 2 |
| Resize Width | Input resolution (px) | 640 |
| High Risk | Count threshold | 15 |
| Medium Risk | Count threshold | 8 |
| Log Interval | Save every N seconds | 5 |

---

## 📁 Key Files & Locations

| File | Purpose |
|------|---------|
| `app.py` | Streamlit main app |
| `api/main.py` | FastAPI backend |
| `modules/detector.py` | HOG detection |
| `modules/dl_analysis.py` | Analytics (anomaly/flow/behavior) |
| `modules/database.py` | SQLite operations |
| `crowd_shield_logs.db` | Database (auto-created) |
| `logs/app.log` | Application log |

---

## 🔧 Configuration

### Environment Variables
```bash
export CROWD_SHIELD_DB="crowd_shield_logs.db"
export CROWD_SHIELD_LOG="logs/app.log"
export API_BASE_URL="http://localhost:8000"
```

### Admin Settings (Dashboard → Admin Panel)
- Event Name
- Max Capacity
- Auto-SOS Timeout (seconds)

---

## 🐳 Docker Commands

```bash
# Build & run all services
docker-compose up --build

# View logs
docker-compose logs -f api
docker-compose logs -f streamlit

# Stop services
docker-compose down

# Clean up
docker-compose down -v
docker system prune
```

---

## 📋 System Health Check

```bash
python health_check.py

# Should show: ✅ PASS on all 5 checks
# ✅ Python Version
# ✅ Dependencies
# ✅ Project Files
# ✅ Python Syntax
# ✅ Module Imports
```

---

## 🎯 Features at a Glance

### Detection
- HOG person detector (fast, CPU-friendly)
- Haar cascade face fallback (for close-ups)
- Configurable thresholds

### Analytics
- Anomaly detection (Z-score)
- Flow analysis (direction + velocity)
- Behavior classification

### Alerts
- Visual: Color-coded risk level
- Audio: Warning/Critical/Siren tones
- Auto-SOS: Automatic evacuation trigger

### Admin
- Real-time configuration
- Incident history browser
- CSV export
- Manual SOS control

---

## 🚨 If Things Break

### API won't start
```bash
# Check port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # macOS/Linux
taskkill /PID <PID> /F  # Windows
```

### Streamlit won't start
```bash
# Clear cache
rm -rf ~/.streamlit/  # macOS/Linux
rmdir %USERPROFILE%\.streamlit  # Windows

# Restart
streamlit run app.py --logger.level=debug
```

### Database corrupted
```bash
# Backup and reset
cp crowd_shield_logs.db crowd_shield_logs.db.bak
rm crowd_shield_logs.db
# Restart services (DB recreated automatically)
```

---

## 📖 Documentation

| Document | Content |
|----------|---------|
| `README.md` | Installation, usage, API reference |
| `ARCHITECTURE.md` | System design, components, scalability |
| `PROJECT_STATUS.md` | Detailed status, next steps |
| `COMPLETION_SUMMARY.md` | What's included, what's next |
| `api/README_API.md` | API endpoint details |

---

## 🎓 Common Tasks

### Add a new user (Admin)
1. Dashboard → Admin Panel
2. User Management tab
3. Enter username/password (currently shows "coming soon")
4. Or use API: `POST /auth/register`

### Export incident logs
1. Dashboard → Incident History
2. Click "Download CSV"

### Change detection sensitivity
1. Dashboard sidebar → High Risk Threshold
2. Move slider (5-50)
3. Takes effect immediately

### View API documentation
- Visit: http://localhost:8000/docs
- Interactive Swagger UI

### Check system performance
1. Run: `python health_check.py`
2. Should show 5 checkmarks

---

## 🔐 Security Reminders

⚠️ **Before production:**
- [ ] Change default password
- [ ] Enable HTTPS/TLS
- [ ] Switch to PostgreSQL
- [ ] Implement JWT auth
- [ ] Restrict CORS to known origins
- [ ] Enable rate limiting
- [ ] Set up audit logging

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for full checklist.

---

## 📞 Quick Help

**Q: Where are the logs?**  
A: `logs/app.log` (real-time: `tail -f logs/app.log`)

**Q: How to change admin password?**  
A: Edit database or use form (not yet implemented)

**Q: Can I use GPU?**  
A: Yes, upgrade to YOLO (Phase 2)

**Q: How many cameras?**  
A: Currently 1, multi-camera support coming (Phase 2)

**Q: Is it production-ready?**  
A: MVP complete, needs hardening (security checklist in PROJECT_STATUS.md)

---

**Version**: 1.0.0  
**Status**: Beta (Ready for demo & testing)  
**Last Updated**: January 2024

🛡️ **Happy monitoring!**

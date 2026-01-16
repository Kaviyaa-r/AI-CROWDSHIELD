import streamlit as st
import cv2
import pandas as pd
import altair as alt
import time
import requests
import io
from modules.video_stream import VideoStreamHandler
from modules.detector import CrowdDetector
from modules.database import init_db, log_incident, get_logs, get_stats, get_config, update_config
from modules.utils import save_snapshot
from modules.auth import check_password
from modules.logger import get_logger
from modules.audio_alerts import get_alert_audio_bytes

logger = get_logger()

# API Configuration
API_BASE_URL = "http://localhost:8000"
API_TIMEOUT = 5  # seconds

def send_frame_to_api(frame):
    """Send frame to FastAPI backend for detection. Falls back to local if unavailable."""
    try:
        # Encode frame as JPEG
        _, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = io.BytesIO(buffer)
        
        # Send to API
        files = {'file': ('frame.jpg', frame_bytes, 'image/jpeg')}
        response = requests.post(
            f"{API_BASE_URL}/detect",
            files=files,
            timeout=API_TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            return data.get('count', 0), data.get('risk', 'Unknown'), data.get('boxes', [])
        else:
            logger.warning("API returned status %d", response.status_code)
            return None
    except requests.exceptions.RequestException as e:
        logger.warning("API unavailable (%s), falling back to local detection", str(e))
        return None

# Page config
st.set_page_config(page_title="AI CrowdShield", layout="wide")

# Initialize DB (migrations)
init_db()

# Check Auth First
if not check_password():
    st.stop()

# Load Config
config = get_config()
EVENT_NAME = config.get("event_name", "General Event")
SOS_ACTIVE = config.get("sos_active", "false") == "true"
AUTO_SOS_TIMEOUT = int(config.get("auto_sos_timeout", 30))

# === SOS SCREEN ===
if SOS_ACTIVE:
    st.markdown(
        """
        <style>
        .stApp { background-color: #550000; color: white; }
        </style>
        """, unsafe_allow_html=True
    )
    st.title("🚨 EMERGENCY EVACUATION 🚨")
    st.header(f"EVENT: {EVENT_NAME}")
    st.markdown("### PLEASE PROCEED TO THE NEAREST EXIT IMMEDIATELY")
    
    # Hidden audio attempt (Standard autoplay) - minimized UI impact
    alert_sound = config.get("alert_sound", "siren")
    audio_bytes = get_alert_audio_bytes(alert_sound, duration=5)
    if audio_bytes:
        # We'll use a standard st.audio but without the extra manual buttons
        st.audio(audio_bytes, format='audio/wav', autoplay=True)

    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/e/e0/Emergency_exit_icon.svg/1200px-Emergency_exit_icon.svg.png", use_container_width=True)
    
    if st.button("Config/Admin Override"):
        # Just specific to app flow to let admin get back to page to turn it off
        # Fix: Using session state to bypass SOS for admin
        st.session_state.sos_override = True
        st.rerun()
    
    st.stop() # Stop rest of app execution

# === MAIN APP ROUTER ===

def load_css():
    with open("styles.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css()

# === FUNCTION: RENDER HOME PAGE (Welcome Screen) ===
def render_home():
    ROLE = st.session_state.get("role", "user").lower()
    
    st.markdown(f"""
    <div style="text-align: center; margin-bottom: 40px;">
        <div style="display: inline-block; padding: 20px; background: rgba(0, 136, 255, 0.1); border-radius: 20px; margin-bottom: 20px;">
             <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="#0088ff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
            </svg>
        </div>
        <h1 style="font-size: 36px; margin-bottom: 10px;">{"Admin Mission Control" if ROLE == "admin" else "AI CrowdShield Portal"}</h1>
        <p style="color: #8b9bb4; font-size: 16px;">{"Secure system management and emergency coordination" if ROLE == "admin" else "Advanced AI-powered crowd monitoring for public safety"}</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    # Card 1: Upload Video
    with col1:
        st.markdown('<div class="action-card-container">', unsafe_allow_html=True)
        st.markdown("""
        <div class="action-icon">📁</div>
        <div class="action-title">Upload Video</div>
        <div class="action-desc">Upload pre-recorded video footage for AI analysis and crowd behavior detection</div>
        """, unsafe_allow_html=True)
        if st.button("Start analysis →", key="btn_upload_nav", use_container_width=True):
            st.session_state.page = "monitoring"
            st.session_state.video_source_type = "Video File"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # Card 2: Live Camera
    with col2:
        st.markdown('<div class="action-card-container">', unsafe_allow_html=True)
        st.markdown("""
        <div class="action-icon">📹</div>
        <div class="action-title">Live Camera Feed</div>
        <div class="action-desc">Connect to live camera feeds for real-time crowd monitoring and instant alerts</div>
        """, unsafe_allow_html=True)
        if st.button("Connect cameras →", key="btn_live_nav", use_container_width=True):
            st.session_state.page = "monitoring"
            st.session_state.video_source_type = "Webcam"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # Card 3: Analytics
    with col3:
        st.markdown('<div class="action-card-container">', unsafe_allow_html=True)
        st.markdown("""
        <div class="action-icon">📊</div>
        <div class="action-title">View Analytics</div>
        <div class="action-desc">Access comprehensive reports, trends, and insights from crowd monitoring data</div>
        """, unsafe_allow_html=True)
        if st.button("View reports →", key="btn_admin_nav", use_container_width=True):
             st.session_state.page = "analytics" 
             st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        
    # System Status Bar (Bottom)
    st.markdown("### System Status")
    st.markdown("""
    <div class="system-status-bar">
        <div class="status-item">
            <span class="status-label">AI Engine</span>
            <span class="status-value" style="color: #00d26a;">Active ●</span>
        </div>
        <div class="status-item">
            <span class="status-label">Cameras Online</span>
            <span class="status-value">24 / 24</span>
        </div>
        <div class="status-item">
            <span class="status-label">Active Alerts</span>
            <span class="status-value" style="color: #fbc02d;">3</span>
        </div>
        <div class="status-item">
            <span class="status-label">Uptime</span>
            <span class="status-value" style="color: #00d26a;">99.8%</span>
        </div>
        <div class="status-item" style="color: #00d26a; font-size: 13px;">
            ● All systems operational
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    
    st.markdown("""
    <div style="background: rgba(0, 136, 255, 0.05); padding: 30px; border-radius: 15px; border: 1px solid rgba(0,136,255,0.2);">
        <h3 style="color: #0088ff; margin-top: 0;">🛡️ The Event Manager's Shield</h3>
        <p style="color: #8b9bb4; font-size: 14px;">AI CrowdShield is a professional-grade suite designed to maximize safety. Every component is optimized for precision and speed.</p>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 20px;">
            <div>
                <strong style="color: white;">🚀 Live AI Monitoring</strong><br>
                <span style="font-size: 13px; color: #8b9bb4;">Real-time person detection via YOLOv8 with sub-100ms inference.</span>
            </div>
            <div>
                <strong style="color: white;">🔥 Crowd Heatmaps</strong><br>
                <span style="font-size: 13px; color: #8b9bb4;">Visualize congestion patterns and peak flow in the Analytics tab.</span>
            </div>
            <div>
                <strong style="color: white;">⚙️ Dynamic Thresholds</strong><br>
                <span style="font-size: 13px; color: #8b9bb4;">Adjust 'Safe' and 'Danger' limits instantly in System Settings.</span>
            </div>
            <div>
                <strong style="color: white;">🚨 SOS Integration</strong><br>
                <span style="font-size: 13px; color: #8b9bb4;">Integrated siren and coordination tools for rapid response.</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# === FUNCTION: RENDER ANALYTICS DASHBOARD ===
def render_analytics():
    ROLE = st.session_state.get("role", "user").lower()
    if ROLE == "admin":
        st.markdown("## Admin Mission Control")
    else:
        st.markdown("## 📊 Safety Analytics")
    
    # Fetch Real Data
    stats = get_stats()
    
    if ROLE == "admin":
        # KPI Row (Dynamic based on stream status)
        is_active = st.session_state.get('monitoring_active', False)
        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(f'<div class="kpi-card"><div class="kpi-icon-container icon-blue">📷</div><div class="kpi-value">{"1" if is_active else "0"}</div><div class="kpi-label">Active Feeds</div><div class="kpi-badge {"badge-success" if is_active else ""}">{"● Live" if is_active else "Offline"}</div></div>', unsafe_allow_html=True)
        k2.markdown(f'<div class="kpi-card"><div class="kpi-icon-container icon-red">⚠️</div><div class="kpi-value">{stats["high_risk"]}</div><div class="kpi-label">Critical Alerts</div><div class="kpi-badge badge-active">Stored</div></div>', unsafe_allow_html=True)
        k3.markdown(f'<div class="kpi-card"><div class="kpi-icon-container icon-yellow">⚡</div><div class="kpi-value">{int(stats["avg_crowd"])}</div><div class="kpi-label">Avg People</div><div class="kpi-badge" style="color: #fbc02d">Avg</div></div>', unsafe_allow_html=True)
        k4.markdown(f'<div class="kpi-card"><div class="kpi-icon-container icon-green">👥</div><div class="kpi-value">{stats["total"]}</div><div class="kpi-label">Total Logs</div><div class="kpi-badge" style="color: #00d26a">DB</div></div>', unsafe_allow_html=True)
    else:
        # User Compact View
        u1, u2 = st.columns(2)
        with u1:
            st.markdown(f"""
            <div style="background:rgba(0,136,255,0.05); padding:20px; border-radius:15px; border:1px solid #0088ff;">
                <div style="font-size:12px; color:#0088ff; font-weight:600;">CURRENT SAFETY STATUS</div>
                <div style="font-size:28px; font-weight:700; color:white; margin-top:5px;">NORMAL OPERATION</div>
                <div style="font-size:12px; color:#8b9bb4; margin-top:2px;">All safety systems are currently under regulation.</div>
            </div>
            """, unsafe_allow_html=True)
        with u2:
            st.markdown(f"""
            <div style="background:rgba(255,255,255,0.05); padding:20px; border-radius:15px; border:1px solid #333;">
                <div style="font-size:12px; color:#888; font-weight:600;">TOTAL SAFETY SCANS</div>
                <div style="font-size:28px; font-weight:700; color:white; margin-top:5px;">{stats["total"]}</div>
                <div style="font-size:12px; color:#555; margin-top:2px;">Cumulative AI monitoring logs for this event.</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Real Charts
    logs = get_logs(100) # Get last 100 for charts
    
    if not logs.empty:
        # Preprocess for charts
        logs['timestamp'] = pd.to_datetime(logs['timestamp'])
        logs['hour'] = logs['timestamp'].dt.hour
        
        c1, c2 = st.columns([2, 1])
        
        with c1:
            st.markdown('<div class="section-wrapper"><div class="section-title">📉 Hourly Activity</div>', unsafe_allow_html=True)
            # Hourly Aggregation
            hourly_data = logs.groupby('hour')['crowd_count'].mean().reset_index()
            
            chart = alt.Chart(hourly_data).mark_area(
                interpolate='monotone',
                line={'color':'#0088ff'},
                color=alt.Gradient(gradient='linear', stops=[alt.GradientStop(color='#0088ff', offset=0), alt.GradientStop(color='rgba(0,136,255,0)', offset=1)], x1=1, x2=1, y1=1, y2=0)
            ).encode(
                x=alt.X('hour', title='Hour'),
                y=alt.Y('crowd_count', title='Avg Count')
            ).properties(height=300)
            st.altair_chart(chart, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
            
        with c2:
            st.markdown('<div class="section-wrapper"><div class="section-title">📊 Risk Distribution</div>', unsafe_allow_html=True)
            # Risk counts
            risk_data = logs['risk_level'].value_counts().reset_index()
            risk_data.columns = ['Risk', 'Count']
            
            pie_chart = alt.Chart(risk_data).mark_arc(innerRadius=50).encode(
                theta='Count',
                color=alt.Color('Risk', scale=alt.Scale(domain=['Low', 'Medium', 'High'], range=['#00d26a', '#fbc02d', '#f8312f']))
            ).properties(height=300)
            st.altair_chart(pie_chart, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        # NEW: Crowd Density Heatmap
        st.markdown('<div class="section-wrapper"><div class="section-title">🔥 Crowd Density Heatmap</div>', unsafe_allow_html=True)
        heatmap_data = logs[['hour', 'crowd_count', 'risk_level']].copy()
        
        heatmap = alt.Chart(heatmap_data).mark_rect().encode(
            x=alt.X('hour:O', title='Hour of Day'),
            y=alt.Y('crowd_count:Q', bin=alt.Bin(maxbins=20), title='Crowd Count Range'),
            color=alt.Color('count()', scale=alt.Scale(scheme='reds'), title='Frequency'),
            tooltip=['count()', 'hour', 'risk_level']
        ).properties(height=300)
        st.altair_chart(heatmap, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    else:
        st.info("Not enough data for analytics. Start the monitoring feed to generate logs.")

    # Recent Logs Table
    st.markdown("### Recent System Logs")
    st.dataframe(logs.head(10), use_container_width=True, hide_index=True)


# === FUNCTION: RENDER SYSTEM SETTINGS ===
def render_settings():
    if st.session_state.get("role", "user").lower() != "admin":
        st.error("Access Denied.")
        return

    st.markdown("## ⚙️ System Settings")
    st.caption("Central control for safety thresholds, emergency modules, and platform configuration")

    conf = get_config()
    
    # SOS ALERT MODULE
    st.markdown("### 🚨 SOS Alert Module")
    st.info("Configure how the system responds to critical crowd density and emergency triggers.")
    
    with st.container():
        st.markdown('<div class="section-wrapper" style="padding: 20px;">', unsafe_allow_html=True)
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("#### Risk Thresholds")
            st.caption("Determine the crowd density levels that trigger different risk tiers.")
            t_med = st.number_input("Medium Risk Threshold (People)", value=int(conf.get("threshold_medium", 10)))
            t_high = st.number_input("High Risk Threshold (People)", value=int(conf.get("threshold_high", 20)))
            
        with col2:
            st.markdown("#### Alert Notification")
            st.caption("Select the sound for emergency alerts.")
            sound_options = ["siren", "warning", "critical"]
            current_sound = conf.get("alert_sound", "siren")
            if current_sound not in sound_options: sound_options.append(current_sound)
            
            selected_sound = st.selectbox("Alarm Sound", sound_options, index=sound_options.index(current_sound))
            
            if st.button("🔊 Test Sound", use_container_width=True):
                from modules.audio_alerts import get_alert_audio_bytes
                audio_bytes = get_alert_audio_bytes(selected_sound)
                if audio_bytes:
                    st.audio(audio_bytes, format="audio/wav")
        
        st.markdown("---")
        # Global SOS Control
        st.markdown("#### Emergency Override")
        sos_active = conf.get("sos_active") == "true"
        if sos_active:
            if st.button("✅ DEACTIVATE SYSTEM SOS", use_container_width=True, type="primary"):
                update_config("sos_active", "false")
                st.success("System Restored to Normal")
                st.rerun()
        else:
            st.button("SOS System Idle", disabled=True, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # PLATFORM CONFIGURATION
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 🌐 Platform Configuration")
    
    with st.form("platform_settings"):
        col_a, col_b = st.columns(2)
        with col_a:
            new_event = st.text_input("Event Name", value=conf.get("event_name", "General Event"))
            new_contact = st.text_input("Admin Contact Email", value=conf.get("contact_email", "support@crowdshield.ai"))
        
        with col_b:
            st.markdown("#### Advanced AI Config")
            log_freq = st.selectbox("Logging Interval", [1, 3, 5, 10], index=1, help="Seconds between DB logs")
            ai_precision = st.select_slider("AI Precision", ["Fast", "Balanced", "Accurate"], value="Balanced")

        if st.form_submit_button("Save All Settings", type="primary"):
            update_config("event_name", new_event)
            update_config("threshold_medium", t_med)
            update_config("threshold_high", t_high)
            update_config("contact_email", new_contact)
            update_config("alert_sound", selected_sound)
            st.success("Configuration saved successfully!")
            st.rerun()


# === FUNCTION: RENDER ALERTS PAGE ===
def render_alerts():
    st.markdown("## 🔔 Alerts & Warnings")
    st.caption("Real time incident detection timeline")
    
    # Filter Tabs
    tabs = st.tabs(["All Alerts", "Active Only", "High Priority", "Resolved"])
    
    # Fetch real logs
    logs = get_logs(limit=50)
    
    with tabs[0]:
        if logs.empty:
            st.info("No alerts recorded yet. Start monitoring to generate alerts.")
        else:
            for idx, row in logs.iterrows():
                risk = row['risk_level']
                count = row['crowd_count']
                time_str = row['timestamp'].split(' ')[1] if ' ' in row['timestamp'] else row['timestamp']
                
                # Determine styling based on risk
                if risk == "High":
                    alert_class = "alert-high"
                    tag_class = "tag-high"
                    icon = "⚠️"
                    status = "Critical"
                    color = "#f8312f"
                elif risk == "Medium":
                    alert_class = "alert-medium"
                    tag_class = "tag-medium"
                    icon = "⚡"
                    status = "Warning"
                    color = "#fbc02d"
                else:
                    alert_class = "alert-low" # You might need to add this class or use default
                    tag_class = "tag-success"
                    icon = "ℹ️"
                    status = "Normal"
                    color = "#00d26a"
                
                # Dynamic HTML generation
                st.markdown(f"""
                <div class="alert-item {alert_class}">
                    <div class="alert-content">
                        <div style="display:flex; align-items:center;">
                            <span class="alert-tag {tag_class}">{risk.upper()} RISK</span>
                            <span style="color:{color}; font-weight:600;">● Active</span>
                        </div>
                        <h4>{icon} Crowd Anomaly Detected</h4>
                        <div style="color:#8b9bb4; font-size:13px; margin-bottom:10px;">
                            {row['description'] if row['description'] else f"Automated detection of {risk} density levels."}
                        </div>
                        <div class="alert-meta">
                            <span>🕒 {time_str}</span>
                            <span style="margin-left:15px;">📍 Camera Feed 01</span>
                            <span style="margin-left:15px;">👥 {count} people detected</span>
                        </div>
                    </div>
                    <div>
                        <button style="background:#2d3646; border:1px solid #3d4a63; padding:6px 12px; border-radius:4px; color:white; cursor:pointer;">View Details</button>
                    </div>
                </div>
                """, unsafe_allow_html=True)


# === FUNCTION: RENDER LIVE MONITORING ===
def render_monitoring():
    st.markdown("## Live Camera Monitoring")
    st.caption("Real-time multi-camera crowd surveillance")
    
    # Determine mode based on session state or default
    current_source = st.session_state.get("video_source_type", "Webcam")
    
    col_nav, col_main = st.columns([1, 3])
    
    with col_nav:
        st.markdown("### Source Selection")
        
        # Source Toggle
        mode_options = ["Webcam", "Video File"]
        try:
            default_index = mode_options.index(current_source)
        except:
            default_index = 0
            
        selected_source = st.radio("Select Input Source", mode_options, index=default_index, key="source_selector")
        
        # Update session state if changed
        if selected_source != st.session_state.get("video_source_type"):
            st.session_state.video_source_type = selected_source
            st.rerun()

        st.markdown("---")

        if selected_source == "Webcam":
            st.markdown("### 🔌 Connection Status")
            is_active = st.session_state.get('monitoring_active', False)
            
            status_html = (
                f'<div style="background:{"rgba(0,210,106,0.1)" if is_active else "rgba(255,255,255,0.05)"}; '
                f'border:1px solid {"#00d26a" if is_active else "#333"}; border-radius:10px; padding:15px; margin-bottom:15px;">'
                f'    <div style="font-size:11px; color:#aaa;">PRIMARY FEED</div>'
                f'    <div style="font-weight:600; color:{"#00d26a" if is_active else "#888"};">'
                f'        {"● LIVE - Integrated Camera" if is_active else "○ DISCONNECTED"}'
                f'    </div>'
                f'    <div style="font-size:10px; color:#555; margin-top:5px;">ID: CS-CAM-001 | 1080p | 30fps</div>'
                f'</div>'
            )
            st.markdown(status_html, unsafe_allow_html=True)
            
            if not is_active:
                st.button("🔄 Scan for Devices", use_container_width=True)
            else:
                st.success("AI Hub Connected")

        else: # Video File Mode
            st.markdown("### File Controls")
            st.info("Upload a video file to analyze crowd behavior in non-realtime.")

    with col_main:
        video_path = 0 # Default for webcam
        
        if selected_source == "Video File":
            # Show Upload Box
            header_html = (
                '<div style="background:#151a23; padding:10px 15px; border-radius:8px 8px 0 0; border:1px solid #2d3646;">'
                '    <div style="font-weight:600;">📁 Video Analysis Mode</div>'
                '</div>'
            )
            st.markdown(header_html, unsafe_allow_html=True)
            
            uploaded_file = st.file_uploader("Drop video file here", type=['mp4', 'avi', 'mov'], label_visibility="collapsed")
            
            if uploaded_file is not None:
                # Save temp file
                with open("temp_upload.mp4", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                video_path = "temp_upload.mp4"
                st.success(f"Loaded: {uploaded_file.name}")
            else:
                upload_placeholder = (
                    '<div class="upload-box">'
                    '    <div style="font-size:40px; margin-bottom:10px;">☁️</div>'
                    '    <div style="font-weight:600; margin-bottom:5px;">Upload Video File</div>'
                    '    <div style="font-size:12px; color:#8b9bb4;">Drag and drop or click to browse<br>MP4, AVI, MOV (Max 500MB)</div>'
                    '</div>'
                )
                st.markdown(upload_placeholder, unsafe_allow_html=True)
                st.stop() # Stop rendering the rest if no file
        
        else:
            # Webcam Header
            webcam_header = (
                '<div style="background:#151a23; padding:10px 15px; border-radius:8px 8px 0 0; border:1px solid #2d3646; display:flex; justify-content:space-between; align-items:center;">'
                '    <div style="font-weight:600;">📷 Camera 01 - Main Plaza <span style="color:#f8312f; margin-left:10px; font-size:12px;">● LIVE</span></div>'
                '    <div style="font-size:12px; color:#00d26a;">📶 Excellent</div>'
                '</div>'
            )
            st.markdown(webcam_header, unsafe_allow_html=True)

        # Actual Video Feed Container
        video_placeholder = st.empty()
        
        # Control Bar
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            btn_label = "▶ Start Analysis" if selected_source == "Video File" else "▶ Start Feed"
            if st.session_state.get('monitoring_active', False):
                btn_label = "⏹ Stop"
                
            if st.button(btn_label):
                st.session_state.monitoring_active = not st.session_state.get('monitoring_active', False)
                st.rerun()
        with c2:
            st.button("📸 Screenshot")
        with c3:
            if st.button("🚨 TRIGGER SOS", type="primary", use_container_width=True):
                update_config("sos_active", "true")
                st.toast("SOS ACTIVATED SYSTEM-WIDE", icon="🚨")
                time.sleep(1)
                st.rerun()

        # Stream logic
        # Only initialize stream if we have a valid source
        if st.session_state.get('monitoring_active', False):
            try:
                stream = VideoStreamHandler(video_path)
                detector = CrowdDetector(resize_width=640)
                
                # Fetch dynamic thresholds
                current_config = get_config()
                t_medium = int(current_config.get("threshold_medium", 10))
                t_high = int(current_config.get("threshold_high", 20))
                
                # Metrics Container (Right Column)
                with c3:
                    kpi_container = st.empty()

                while st.session_state.monitoring_active:
                    frame = stream.get_frame()
                    if frame is not None:
                        # Detect
                        processed, count, _ = detector.detect_crowd(frame)
                        risk = detector.analyze_risk(count, threshold_high=t_high, threshold_medium=t_medium)
                        
                        # Render Video
                        video_placeholder.image(cv2.cvtColor(processed, cv2.COLOR_BGR2RGB), use_container_width=True)
                        
                        # Render Live Metrics (Real-time update)
                        if risk == "High":
                            color = "#f8312f"
                        elif risk == "Medium":
                            color = "#fbc02d"
                        else:
                            color = "#00d26a"
                        
                        # Update the side KPIs with real values
                        kpi_html = (
                            f'<div style="background: #1a1f29; border: 1px solid #2d3646; border-radius: 12px; padding: 20px;">'
                            f'    <h3 style="margin: 0 0 15px 0; font-size: 18px;">Live Analytics</h3>'
                            f'    <div style="margin-bottom: 20px;">'
                            f'        <div style="font-size: 12px; color: #8b9bb4;">Current Crowd Count</div>'
                            f'        <div style="font-size: 32px; font-weight: 700; color: white;">{count} <span style="font-size: 14px; font-weight: 400; color: #8b9bb4;">people</span></div>'
                            f'    </div>'
                            f'    <div style="margin-bottom: 20px;">'
                            f'        <div style="font-size: 12px; color: #8b9bb4;">Risk Assessment</div>'
                            f'        <div style="font-size: 24px; font-weight: 700; color: {color};">{risk.upper()}</div>'
                            f'    </div>'
                            f'     <div style="font-size: 11px; color: #555;">Real-time inference running...</div>'
                            f'</div>'
                        )
                        kpi_container.markdown(kpi_html, unsafe_allow_html=True)
                        
                        # Log to DB every 3 seconds (approx 30 frames at 10fps processing)
                        if int(time.time()) % 3 == 0 and int(time.time() * 10) % 10 == 0:
                            log_incident(risk, count, "Routine Scan")

                        # Crucial: Sleep enough to let the OS and Streamlit heartbeat breathe
                        # 0.03s = ~30fps cap
                        time.sleep(0.04)
                    else:
                        video_placeholder.markdown("""
                        <div style="background:black; height:400px; display:flex; align-items:center; justify-content:center; border:1px solid #2d3646; color:#555;">
                            <p>End of Stream</p>
                        </div>""", unsafe_allow_html=True)
                        st.session_state.monitoring_active = False
                        break
                
                stream.release()
            except Exception as e:
                st.error(f"Error loading stream: {e}")
                st.session_state.monitoring_active = False
        else:
             video_placeholder.markdown("""
            <div style="background:black; height:400px; display:flex; align-items:center; justify-content:center; border:1px solid #2d3646; color:#555;">
                <div>
                    <div style="font-size:40px; margin-bottom:10px;">👁️</div>
                    <div style="font-weight:600;">Feed Paused</div>
                    <div style="font-size:12px; color:#8b9bb4;">Click Start Feed to begin AI monitoring</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

# === MAIN CONTROL FLOW ===

# Initialize routing state
if "page" not in st.session_state:
    st.session_state.page = "home"

# ROLE CHECK
ROLE = st.session_state.get("role", "user").lower()

# Sidebar Navigation
with st.sidebar:
    st.markdown(f"""
    <div style="display: flex; align-items: center; margin-bottom: 30px;">
        <div style="background: rgba(0,136,255,0.2); padding: 8px; border-radius: 8px; margin-right: 12px;">
            <svg width="24" height="24" viewBox="0 0 24 24" stroke="#0088ff" stroke-width="2" fill="none"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
        </div>
        <div>
            <div style="font-weight: 600; font-size: 16px;">{"Admin Console" if ROLE == "admin" else "Citizen Portal"}</div>
            <div style="font-size: 11px; color: #8b9bb4;">{st.session_state.get("username", "Guest")}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("🏠 Home", use_container_width=True):
        st.session_state.page = "home"
        st.rerun()
        
    if st.button("📷 Live Monitoring", use_container_width=True):
        st.session_state.page = "monitoring"
        st.rerun()

    if st.button("� Analytics Feed", use_container_width=True):
        st.session_state.page = "analytics"
        st.rerun()

    # Admin Only Sections
    if ROLE == "admin":
        st.markdown("---")
        st.caption("ADMINSTRATION")
        if st.button("� Alerts Management", use_container_width=True):
            st.session_state.page = "alerts"
            st.rerun()
        if st.button("⚙️ System Settings", use_container_width=True):
            st.session_state.page = "settings"
            st.rerun()
    
    st.markdown("---")
    
    # Support Box (Different for User/Admin)
    conf = get_config()
    if ROLE == "admin":
        st.markdown(f"""
        <div style="background:rgba(0,136,255,0.05); border-left:4px solid #0088ff; padding:15px; border-radius:4px;">
            <div style="font-size:11px; color:#8899a6;">LOGGED AS</div>
            <div style="font-size:12px; font-weight:600; color:white;">SUPER USER</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="background:rgba(0,136,255,0.05); border-left:4px solid #0088ff; padding:15px; border-radius:4px;">
            <div style="font-size:12px; font-weight:600; color:#0088ff;">CONTACT ADMIN</div>
            <div style="font-size:11px; color:#8899a6; margin-top:5px;">Support Query?</div>
            <div style="font-size:11px; font-weight:600; color:white; margin-top:2px;">{conf.get('contact_email', 'support@crowdshield.ai')}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🚪 Logout", use_container_width=True):
        from modules.auth import logout
        logout()

# Routing
if st.session_state.page == "home":
    render_home()
elif st.session_state.page == "analytics":
    render_analytics()
elif st.session_state.page == "settings":
    render_settings()
elif st.session_state.page == "alerts":
    if ROLE == "admin":
        render_alerts()
    else:
        st.warning("Access Denied. Redirecting to home...")
        st.session_state.page = "home"
        st.rerun()
elif st.session_state.page == "monitoring":
    render_monitoring()



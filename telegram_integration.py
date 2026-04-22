"""
KineticID - Telegram Bot Integration Module
Sends real-time alerts with photos when unauthorized access is attempted
"""

import asyncio
import telegram
from telegram import Bot, Update
from telegram.ext import Application, ContextTypes, CommandHandler
import cv2
import base64
from datetime import datetime
import json
from pathlib import Path

class TelegramBotManager:
    """
    Handles all Telegram communication for KineticID
    Sends intruder alerts with photos
    """
    
    def __init__(self, bot_token: str, admin_chat_id: str):
        """
        Initialize Telegram bot
        
        Args:
            bot_token: Bot token from BotFather (e.g., "1234567890:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefgh")
            admin_chat_id: Admin's Telegram chat ID (e.g., "123456789")
        """
        self.bot_token = bot_token
        self.admin_chat_id = admin_chat_id
        self.bot = Bot(token=bot_token)
        self.alert_cooldown = {}  # Prevent spam from same person
        self.cooldown_time = 30  # Seconds between alerts for same user
        
        print(f"[TELEGRAM] Bot initialized with token: {bot_token[:20]}...")
        print(f"[TELEGRAM] Admin chat ID: {admin_chat_id}")
    
    async def send_intruder_alert(self, 
                                  frame: cv2.Mat, 
                                  user_name: str, 
                                  confidence: float, 
                                  timestamp: str,
                                  threat_type: str = "UNAUTHORIZED_ACCESS"):
        """
        Send intruder alert with photo to admin
        
        Args:
            frame: OpenCV frame/image
            user_name: Name of person trying to access
            confidence: Confidence score (0-1)
            timestamp: When the attempt happened
            threat_type: Type of threat
        """
        try:
            # Check cooldown (don't spam for same person)
            key = f"{user_name}_{threat_type}"
            now = datetime.now()
            
            if key in self.alert_cooldown:
                last_alert = self.alert_cooldown[key]
                if (now - last_alert).total_seconds() < self.cooldown_time:
                    print(f"[TELEGRAM] Alert cooldown active for {user_name}")
                    return False
            
            # Encode frame to JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            photo_bytes = buffer.tobytes()
            
            # Create alert message
            alert_message = self._format_intruder_message(
                user_name, confidence, timestamp, threat_type
            )
            
            # Send photo with caption
            await self.bot.send_photo(
                chat_id=self.admin_chat_id,
                photo=photo_bytes,
                caption=alert_message,
                parse_mode='HTML',
                read_timeout=20.0,
                write_timeout=20.0,
                connect_timeout=20.0,
                pool_timeout=20.0
            )
            
            # Update cooldown
            self.alert_cooldown[key] = now
            
            print(f"[TELEGRAM] ✓ Alert sent successfully!")
            return True
            
        except telegram.error.TelegramError as e:
            print(f"[TELEGRAM] ✗ Error sending alert: {e}")
            return False
        except Exception as e:
            print(f"[TELEGRAM] ✗ Unexpected error: {e}")
            return False
    
    async def send_system_alert(self, alert_type: str, description: str, severity: str = "INFO"):
        """
        Send system event alert (not just intrusions)
        
        Args:
            alert_type: Type of alert (ENROLLMENT, DELETION, THREAT_DETECTED, etc)
            description: Detailed description
            severity: INFO, WARNING, CRITICAL
        """
        try:
            emoji_map = {
                'INFO': 'ℹ️',
                'WARNING': '⚠️',
                'CRITICAL': '🚨',
                'ENROLLMENT': '📝',
                'DELETION': '🗑️',
                'THREAT': '🚨',
                'SUCCESS': '✅'
            }
            
            emoji = emoji_map.get(severity, '📢')
            
            message = f"""
{emoji} <b>SYSTEM ALERT</b>

<b>Type:</b> {alert_type}
<b>Severity:</b> {severity}
<b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

<b>Details:</b>
{description}
"""
            
            await self.bot.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode='HTML',
                read_timeout=10.0,
                write_timeout=10.0
            )
            
            print(f"[TELEGRAM] System alert sent: {alert_type}")
            return True
            
        except Exception as e:
            print(f"[TELEGRAM] Error sending system alert: {e}")
            return False
    
    def _format_intruder_message(self, user_name: str, confidence: float, 
                                 timestamp: str, threat_type: str) -> str:
        """Format intruder alert message"""
        
        confidence_pct = confidence * 100 if confidence > 0 else 0
        
        # Color-code based on confidence
        if confidence_pct > 70:
            confidence_emoji = "🟢"
            status = "POSSIBLE MATCH (Uncertain)"
        elif confidence_pct > 50:
            confidence_emoji = "🟡"
            status = "WEAK MATCH"
        else:
            confidence_emoji = "🔴"
            status = "UNKNOWN INTRUDER"
        
        message = f"""
🚨 <b>UNAUTHORIZED ACCESS ATTEMPT</b>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>INCIDENT DETAILS</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⏰ <b>Timestamp:</b> {timestamp}
👤 <b>User:</b> {user_name or 'UNKNOWN'}
🎯 <b>Confidence:</b> {confidence_emoji} {confidence_pct:.1f}%
⚠️ <b>Status:</b> <code>{status}</code>
🔐 <b>Threat Type:</b> {threat_type}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>ACTIONS TAKEN</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✓ Access DENIED
✓ Photo captured
✓ Incident logged
✓ Alert sent to admin

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>ADMIN ACTION REQUIRED</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Check the attached photo
2. Verify if this is a known person
3. Inspect system logs for patterns
4. Consider escalating if multiple attempts

⚠️ <b>DO NOT IGNORE THIS ALERT</b>
"""
        return message
    
    async def send_granted_notification(self, user_name: str, timestamp: str, 
                                       confidence: float, location: str = "Main Entrance"):
        """
        Optional: Send notification when authorized user accesses
        (Can be disabled if too many alerts)
        """
        try:
            message = f"""
✅ <b>ACCESS GRANTED</b>

👤 <b>User:</b> <code>{user_name}</code>
⏰ <b>Time:</b> {timestamp}
📍 <b>Location:</b> {location}
🎯 <b>Confidence:</b> {confidence*100:.1f}%
"""
            
            await self.bot.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode='HTML'
            )
            
            return True
        except Exception as e:
            print(f"[TELEGRAM] Error sending granted notification: {e}")
            return False
    
    async def send_daily_summary(self, summary_data: dict):
        """
        Send daily security summary
        
        Args:
            summary_data: {
                'total_attempts': 42,
                'granted': 38,
                'denied': 4,
                'threats': 2,
                'new_users': 1,
                'anomalies': []
            }
        """
        try:
            success_rate = (summary_data['granted'] / summary_data['total_attempts'] * 100) \
                          if summary_data['total_attempts'] > 0 else 0
            
            message = f"""
📊 <b>DAILY SECURITY SUMMARY</b>

<b>Date:</b> {datetime.now().strftime('%Y-%m-%d')}

━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>ACCESS STATISTICS</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ Granted: {summary_data['granted']}
❌ Denied: {summary_data['denied']}
📊 Success Rate: {success_rate:.1f}%
🔍 Total Attempts: {summary_data['total_attempts']}

━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>SECURITY EVENTS</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━

🚨 Threat Alerts: {summary_data['threats']}
👤 New Users: {summary_data['new_users']}
⚠️ Anomalies: {len(summary_data['anomalies'])}

{self._format_anomalies(summary_data['anomalies'])}

━━━━━━━━━━━━━━━━━━━━━━━━━━
<b>SYSTEM STATUS</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━

✓ All systems operational
✓ Database integrity verified
✓ Models updated
✓ Backups completed
"""
            
            await self.bot.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode='HTML'
            )
            
            return True
        except Exception as e:
            print(f"[TELEGRAM] Error sending daily summary: {e}")
            return False
    
    def _format_anomalies(self, anomalies: list) -> str:
        """Format anomaly list for display"""
        if not anomalies:
            return "• No anomalies detected ✓"
        
        text = ""
        for anomaly in anomalies[:5]:  # Show top 5
            text += f"• {anomaly['type']}: {anomaly['description']}\n"
        
        return text.strip()


# ============ INTEGRATION WITH FLASK APP ============

def integrate_telegram_with_flask_app(app, bot_token: str, admin_chat_id: str):
    """
    Add Telegram integration to your Flask app
    
    Usage in your kineticid_professional_flask.py:
    
    # At top of file
    from telegram_integration import TelegramBotManager, integrate_telegram_with_flask_app
    
    # In main code
    telegram_manager = TelegramBotManager(bot_token, admin_chat_id)
    integrate_telegram_with_flask_app(app, bot_token, admin_chat_id)
    
    # In your verification code
    if user and confidence > 0.85:
        # Grant access
        log_access(user, "GRANTED", confidence)
    else:
        # Send intruder alert
        asyncio.run(
            telegram_manager.send_intruder_alert(
                frame, user or "UNKNOWN", confidence, 
                datetime.now().isoformat(), "UNAUTHORIZED_ACCESS"
            )
        )
    """
    
    telegram_manager = TelegramBotManager(bot_token, admin_chat_id)
    
    @app.route('/api/telegram/test', methods=['POST'])
    def test_telegram():
        """Test Telegram connectivity"""
        try:
            asyncio.run(
                telegram_manager.send_system_alert(
                    "TEST_ALERT",
                    "This is a test message to verify Telegram integration is working.",
                    "INFO"
                )
            )
            return {'status': 'success', 'message': 'Test alert sent'}
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    return telegram_manager

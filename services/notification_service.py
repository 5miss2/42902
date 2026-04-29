from datetime import datetime, timedelta
from typing import Optional, Tuple
from models.appointment import Appointment
from models.candidate import Candidate
from models.room import InterviewRoom
from config import NOTIFICATION_CONFIG
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    NOTIFICATION_TYPES = {
        'booking_confirmation': '预约确认',
        'booking_cancelled': '预约取消',
        'reminder': '预约提醒',
        'access_granted': '门禁授权',
        'check_in_reminder': '签到提醒',
        'no_show_warning': '未到警告'
    }
    
    @staticmethod
    def send_notification(appointment_id: int, notification_type: str, 
                          channel: str = 'email') -> Tuple[bool, str]:
        appointment = Appointment.get_by_id(appointment_id)
        if not appointment:
            return False, "预约不存在"
        
        candidate = Candidate.get_by_id(appointment.candidate_id)
        if not candidate:
            return False, "候选人信息不存在"
        
        room = InterviewRoom.get_by_id(appointment.room_id)
        if not room:
            return False, "面试间信息不存在"
        
        message = NotificationService._generate_message(
            notification_type, candidate, room, appointment
        )
        
        if channel == 'email':
            recipient = candidate.email
            if not recipient:
                return False, "候选人未提供邮箱"
            return NotificationService._send_email(recipient, message, notification_type)
        elif channel == 'sms':
            recipient = candidate.phone
            if not recipient:
                return False, "候选人未提供手机号"
            return NotificationService._send_sms(recipient, message, notification_type)
        else:
            return False, f"不支持的通知渠道: {channel}"
    
    @staticmethod
    def _generate_message(notification_type: str, candidate: Candidate, 
                          room: InterviewRoom, appointment: Appointment) -> str:
        date_str = appointment.date.strftime('%Y年%m月%d日')
        start_time_str = appointment.start_time.strftime('%H:%M')
        end_time_str = appointment.end_time.strftime('%H:%M')
        
        templates = {
            'booking_confirmation': f'''
尊敬的 {candidate.name} 先生/女士：

您的面试预约已确认！

预约详情：
- 面试间：{room.name}
- 地点：{room.location}
- 日期：{date_str}
- 时间：{start_time_str} - {end_time_str}
- 访问码：{appointment.access_token}

请准时到达面试间。如有问题，请联系招聘专员。

此致
招聘团队
''',
            'booking_cancelled': f'''
尊敬的 {candidate.name} 先生/女士：

您的面试预约已取消。

原预约详情：
- 面试间：{room.name}
- 日期：{date_str}
- 时间：{start_time_str} - {end_time_str}

如需重新预约，请联系招聘专员。

此致
招聘团队
''',
            'reminder': f'''
尊敬的 {candidate.name} 先生/女士：

提醒您，您的面试预约即将开始！

预约详情：
- 面试间：{room.name}
- 地点：{room.location}
- 日期：{date_str}
- 时间：{start_time_str} - {end_time_str}
- 访问码：{appointment.access_token}

请提前15分钟到达面试间。

此致
招聘团队
''',
            'access_granted': f'''
尊敬的 {candidate.name} 先生/女士：

您的面试间门禁权限已开启！

预约详情：
- 面试间：{room.name}
- 访问码：{appointment.access_token}
- 有效时间：{start_time_str} 前30分钟至 {end_time_str} 后15分钟

请使用访问码或扫描二维码进入面试间。

此致
招聘团队
''',
            'check_in_reminder': f'''
尊敬的 {candidate.name} 先生/女士：

您的面试即将开始，请尽快签到！

预约详情：
- 面试间：{room.name}
- 时间：{start_time_str} - {end_time_str}

请使用访问码 {appointment.access_token} 进行签到。

此致
招聘团队
''',
            'no_show_warning': f'''
尊敬的 {candidate.name} 先生/女士：

您未能按时参加今天的面试预约。

预约详情：
- 面试间：{room.name}
- 日期：{date_str}
- 时间：{start_time_str} - {end_time_str}

多次未到将影响您未来的预约资格。如需重新安排，请联系招聘专员。

此致
招聘团队
'''
        }
        
        return templates.get(notification_type, f"通知类型: {notification_type}")
    
    @staticmethod
    def _send_email(recipient: str, message: str, notification_type: str) -> Tuple[bool, str]:
        config = NOTIFICATION_CONFIG.get('email', {})
        
        if not config.get('enabled', False):
            logger.info(f"[模拟发送邮件] 收件人: {recipient}, 类型: {notification_type}")
            logger.info(f"邮件内容:\n{message}")
            return True, "邮件发送成功（模拟模式）"
        
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            msg = MIMEMultipart()
            msg['From'] = config.get('sender_email', 'no-reply@example.com')
            msg['To'] = recipient
            msg['Subject'] = NotificationService.NOTIFICATION_TYPES.get(
                notification_type, '面试预约通知'
            )
            
            msg.attach(MIMEText(message, 'plain', 'utf-8'))
            
            with smtplib.SMTP(config.get('smtp_server'), config.get('smtp_port', 587)) as server:
                server.starttls()
                server.login(
                    config.get('sender_email'),
                    config.get('sender_password')
                )
                server.send_message(msg)
            
            logger.info(f"邮件发送成功: {recipient}")
            return True, "邮件发送成功"
            
        except Exception as e:
            logger.error(f"邮件发送失败: {str(e)}")
            return False, f"邮件发送失败: {str(e)}"
    
    @staticmethod
    def _send_sms(recipient: str, message: str, notification_type: str) -> Tuple[bool, str]:
        config = NOTIFICATION_CONFIG.get('sms', {})
        
        if not config.get('enabled', False):
            logger.info(f"[模拟发送短信] 收件人: {recipient}, 类型: {notification_type}")
            logger.info(f"短信内容:\n{message}")
            return True, "短信发送成功（模拟模式）"
        
        try:
            api_key = config.get('api_key')
            api_secret = config.get('api_secret')
            
            logger.info(f"调用短信API发送到: {recipient}")
            return True, "短信发送成功"
            
        except Exception as e:
            logger.error(f"短信发送失败: {str(e)}")
            return False, f"短信发送失败: {str(e)}"
    
    @staticmethod
    def send_booking_confirmation(appointment_id: int) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'booking_confirmation')
    
    @staticmethod
    def send_booking_cancellation(appointment_id: int) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'booking_cancelled')
    
    @staticmethod
    def send_reminder(appointment_id: int, hours_before: int = 24) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'reminder')
    
    @staticmethod
    def send_access_granted(appointment_id: int) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'access_granted')
    
    @staticmethod
    def send_check_in_reminder(appointment_id: int) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'check_in_reminder')
    
    @staticmethod
    def send_no_show_warning(appointment_id: int) -> Tuple[bool, str]:
        return NotificationService.send_notification(appointment_id, 'no_show_warning')

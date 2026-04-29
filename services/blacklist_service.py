from datetime import date, datetime, timedelta
from typing import Optional, List, Dict, Tuple
from models.blacklist import Blacklist
from models.candidate import Candidate
from models.appointment import Appointment
from config import BLACKLIST_CONFIG
import logging

logger = logging.getLogger(__name__)


class BlacklistService:
    @staticmethod
    def add_to_blacklist(candidate_id: int, reason: str, 
                          ban_days: int = 30, 
                          is_permanent: bool = False) -> Tuple[bool, str, Optional[Blacklist]]:
        candidate = Candidate.get_by_id(candidate_id)
        if not candidate:
            return False, "候选人不存在", None
        
        if Blacklist.is_blacklisted(candidate_id):
            return False, "候选人已在黑名单中", None
        
        blacklist = Blacklist.add(candidate_id, reason, ban_days, is_permanent)
        
        if blacklist:
            logger.warning(f"候选人 {candidate_id} 已加入黑名单: {reason}")
            return True, "已加入黑名单", blacklist
        
        return False, "加入黑名单失败", None
    
    @staticmethod
    def remove_from_blacklist(candidate_id: int) -> Tuple[bool, str]:
        blacklists = Blacklist.get_by_candidate(candidate_id, active_only=True)
        
        if not blacklists:
            return False, "候选人不在黑名单中"
        
        removed_count = 0
        for bl in blacklists:
            success = bl.release()
            if success:
                removed_count += 1
        
        if removed_count > 0:
            logger.info(f"候选人 {candidate_id} 已从黑名单移除")
            return True, f"已移除 {removed_count} 条黑名单记录"
        
        return False, "移除失败"
    
    @staticmethod
    def is_blacklisted(candidate_id: int) -> bool:
        return Blacklist.is_blacklisted(candidate_id)
    
    @staticmethod
    def get_blacklist_info(candidate_id: int) -> Dict:
        candidate = Candidate.get_by_id(candidate_id)
        
        if not candidate:
            return {'error': '候选人不存在'}
        
        blacklists = Blacklist.get_by_candidate(candidate_id, active_only=False)
        
        active_blacklists = [b for b in blacklists if b.status == 'active']
        is_blacklisted = len(active_blacklists) > 0
        
        return {
            'candidate_id': candidate_id,
            'candidate_name': candidate.name,
            'is_blacklisted': is_blacklisted,
            'active_records': [bl.to_dict() for bl in active_blacklists],
            'all_records': [bl.to_dict() for bl in blacklists]
        }
    
    @staticmethod
    def get_all_blacklisted() -> List[Dict]:
        blacklists = Blacklist.get_all(status='active')
        
        result = []
        for bl in blacklists:
            candidate = Candidate.get_by_id(bl.candidate_id)
            info = bl.to_dict()
            if candidate:
                info['candidate_name'] = candidate.name
                info['candidate_phone'] = candidate.phone
            result.append(info)
        
        return result
    
    @staticmethod
    def check_and_add_no_show(candidate_id: int) -> Tuple[bool, str]:
        appointments = Appointment.get_by_candidate(candidate_id)
        
        no_show_count = sum(1 for a in appointments if a.status == 'no_show')
        
        threshold = BLACKLIST_CONFIG.get('no_show_threshold', 2)
        
        if no_show_count >= threshold:
            reason = f"累计 {no_show_count} 次未到面试"
            ban_days = BLACKLIST_CONFIG.get('default_ban_days', 30)
            
            success, message, _ = BlacklistService.add_to_blacklist(
                candidate_id, reason, ban_days
            )
            
            return success, message
        
        return False, f"未到次数 {no_show_count} 次，未达到阈值 {threshold} 次"
    
    @staticmethod
    def check_and_add_late(candidate_id: int) -> Tuple[bool, str]:
        threshold = BLACKLIST_CONFIG.get('late_threshold', 3)
        return False, f"迟到检查需要额外逻辑未实现（需要签到时间记录）"
    
    @staticmethod
    def get_blacklist_stats() -> Dict:
        blacklists = Blacklist.get_all(status='active')
        
        permanent_count = sum(1 for b in blacklists if b.is_permanent)
        temporary_count = len(blacklists) - permanent_count
        
        return {
            'total_blacklisted': len(blacklists),
            'permanent_ban': permanent_count,
            'temporary_ban': temporary_count
        }
    
    @staticmethod
    def update_blacklist(blacklist_id: int, reason: Optional[str] = None,
                           end_date: Optional[date] = None,
                           is_permanent: Optional[bool] = None) -> Tuple[bool, str]:
        blacklist = Blacklist.get_by_id(blacklist_id)
        
        if not blacklist:
            return False, "黑名单记录不存在"
        
        if reason:
            blacklist.reason = reason
        
        if end_date:
            blacklist.end_date = end_date
        
        if is_permanent is not None:
            blacklist.is_permanent = is_permanent
        
        success = blacklist.update()
        
        if success:
            return True, "黑名单记录已更新"
        
        return False, "更新失败"
    
    @staticmethod
    def release_blacklist(blacklist_id: int) -> Tuple[bool, str]:
        blacklist = Blacklist.get_by_id(blacklist_id)
        
        if not blacklist:
            return False, "黑名单记录不存在"
        
        success = blacklist.release()
        
        if success:
            return True, "已解除黑名单"
        
        return False, "解除失败"
    
    @staticmethod
    def auto_release_expired() -> int:
        from database import db
        
        conn = db.connect()
        cursor = conn.cursor()
        
        today = date.today()
        
        cursor.execute('''
            SELECT id FROM blacklist 
            WHERE status = 'active' 
            AND is_permanent = 0
            AND end_date IS NOT NULL
            AND date(end_date) < date(?)
        ''', (today.isoformat(),))
        
        rows = cursor.fetchall()
        
        released_count = 0
        for row in rows:
            success = BlacklistService.release_blacklist(row['id'])
            if success:
                released_count += 1
                logger.info(f"已自动解除过期黑名单: ID={row['id']}")
        
        return released_count

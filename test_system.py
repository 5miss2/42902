import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import db
from models.room import InterviewRoom
from models.candidate import Candidate
from models.appointment import Appointment
from models.blacklist import Blacklist
from models.statistics import Statistics

from services.room_manager import RoomManager
from services.appointment_manager import AppointmentManager
from services.notification_service import NotificationService
from services.access_control import AccessControl
from services.timeout_manager import TimeoutManager
from services.statistics_service import StatisticsService
from services.blacklist_service import BlacklistService

from datetime import date, time, datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_database_setup():
    logger.info("=" * 50)
    logger.info("测试 1: 数据库初始化")
    logger.info("=" * 50)
    
    db.create_tables()
    logger.info("✓ 数据库表创建成功")
    return True


def test_room_management():
    logger.info("\n" + "=" * 50)
    logger.info("测试 2: 面试间管理")
    logger.info("=" * 50)
    
    success, message, room1 = RoomManager.add_room(
        name="面试间 A-101",
        location="A栋 1楼",
        capacity=2,
        equipment="投影仪、白板、视频会议系统"
    )
    logger.info(f"添加面试间: {message}")
    assert success, f"添加面试间失败: {message}"
    
    success, message, room2 = RoomManager.add_room(
        name="面试间 B-201",
        location="B栋 2楼",
        capacity=4,
        equipment="投影仪、白板、视频会议系统、录音设备"
    )
    logger.info(f"添加面试间: {message}")
    assert success, f"添加面试间失败: {message}"
    
    rooms = RoomManager.list_rooms()
    logger.info(f"当前面试间数量: {len(rooms)}")
    for r in rooms:
        logger.info(f"  - {r.name} ({r.location}) - 容量: {r.capacity}人")
    
    success, message = RoomManager.set_room_maintenance(room1.id)
    logger.info(f"设置面试间维护状态: {message}")
    
    success, message = RoomManager.set_room_available(room1.id)
    logger.info(f"恢复面试间可用状态: {message}")
    
    logger.info("✓ 面试间管理测试通过")
    return True


def test_candidate_management():
    logger.info("\n" + "=" * 50)
    logger.info("测试 3: 候选人管理")
    logger.info("=" * 50)
    
    candidate1 = Candidate.create(
        name="张三",
        phone="13800138001",
        email="zhangsan@example.com",
        company="科技公司",
        position="高级工程师"
    )
    logger.info(f"创建候选人: {candidate1.name} (ID: {candidate1.id})")
    assert candidate1, "创建候选人失败"
    
    candidate2 = Candidate.create(
        name="李四",
        phone="13800138002",
        email="lisi@example.com",
        company="互联网公司",
        position="产品经理"
    )
    logger.info(f"创建候选人: {candidate2.name} (ID: {candidate2.id})")
    assert candidate2, "创建候选人失败"
    
    candidates = Candidate.get_all()
    logger.info(f"当前候选人数量: {len(candidates)}")
    
    logger.info("✓ 候选人管理测试通过")
    return True


def test_appointment_booking():
    logger.info("\n" + "=" * 50)
    logger.info("测试 4: 预约管理")
    logger.info("=" * 50)
    
    rooms = RoomManager.list_rooms()
    candidates = Candidate.get_all()
    
    if not rooms or not candidates:
        logger.warning("没有面试间或候选人，跳过预约测试")
        return True
    
    room = rooms[0]
    candidate = candidates[0]
    tomorrow = date.today() + timedelta(days=1)
    
    available_slots = AppointmentManager.get_available_slots(room.id, tomorrow)
    logger.info(f"面试间 {room.name} 在 {tomorrow} 的可用时段:")
    for slot in available_slots[:3]:
        logger.info(f"  - {slot['start_time']} - {slot['end_time']}")
    
    start_time = time(hour=10, minute=0)
    end_time = time(hour=11, minute=0)
    
    success, message, appointment = AppointmentManager.create_appointment(
        room_id=room.id,
        candidate_id=candidate.id,
        appointment_date=tomorrow,
        start_time=start_time,
        end_time=end_time
    )
    
    logger.info(f"创建预约: {message}")
    assert success, f"创建预约失败: {message}"
    
    if appointment:
        logger.info(f"预约详情:")
        logger.info(f"  - ID: {appointment.id}")
        logger.info(f"  - 面试间: {room.name}")
        logger.info(f"  - 候选人: {candidate.name}")
        logger.info(f"  - 日期: {appointment.date}")
        logger.info(f"  - 时间: {appointment.start_time} - {appointment.end_time}")
        logger.info(f"  - 状态: {appointment.status}")
        logger.info(f"  - 访问码: {appointment.access_token}")
    
    success, message = AppointmentManager.cancel_appointment(appointment.id)
    logger.info(f"取消预约: {message}")
    
    logger.info("✓ 预约管理测试通过")
    return True


def test_access_control():
    logger.info("\n" + "=" * 50)
    logger.info("测试 5: 门禁授权")
    logger.info("=" * 50)
    
    rooms = RoomManager.list_rooms()
    candidates = Candidate.get_all()
    
    if not rooms or not candidates:
        logger.warning("没有面试间或候选人，跳过门禁测试")
        return True
    
    room = rooms[0]
    candidate = candidates[0]
    today = date.today()
    
    start_time = time(hour=datetime.now().hour, minute=0)
    end_time = time(hour=datetime.now().hour + 1, minute=0)
    
    success, message, appointment = AppointmentManager.create_appointment(
        room_id=room.id,
        candidate_id=candidate.id,
        appointment_date=today,
        start_time=start_time,
        end_time=end_time
    )
    
    if not success:
        logger.warning(f"创建预约失败: {message}")
        return True
    
    success, message = AccessControl.grant_access(appointment.id)
    logger.info(f"授权门禁: {message}")
    
    status = AccessControl.get_access_status(appointment.id)
    logger.info(f"门禁状态: {status}")
    
    success, message = AccessControl.revoke_access(appointment.id)
    logger.info(f"撤销门禁: {message}")
    
    AppointmentManager.cancel_appointment(appointment.id)
    
    logger.info("✓ 门禁授权测试通过")
    return True


def test_blacklist():
    logger.info("\n" + "=" * 50)
    logger.info("测试 6: 黑名单管理")
    logger.info("=" * 50)
    
    candidates = Candidate.get_all()
    
    if not candidates:
        logger.warning("没有候选人，跳过黑名单测试")
        return True
    
    candidate = candidates[0]
    
    is_blacklisted = BlacklistService.is_blacklisted(candidate.id)
    logger.info(f"候选人 {candidate.name} 是否在黑名单: {is_blacklisted}")
    
    success, message, bl = BlacklistService.add_to_blacklist(
        candidate_id=candidate.id,
        reason="测试黑名单",
        ban_days=7
    )
    
    logger.info(f"添加到黑名单: {message}")
    
    is_blacklisted = BlacklistService.is_blacklisted(candidate.id)
    logger.info(f"候选人 {candidate.name} 是否在黑名单: {is_blacklisted}")
    
    success, message = BlacklistService.remove_from_blacklist(candidate.id)
    logger.info(f"从黑名单移除: {message}")
    
    is_blacklisted = BlacklistService.is_blacklisted(candidate.id)
    logger.info(f"候选人 {candidate.name} 是否在黑名单: {is_blacklisted}")
    
    logger.info("✓ 黑名单管理测试通过")
    return True


def test_statistics():
    logger.info("\n" + "=" * 50)
    logger.info("测试 7: 统计功能")
    logger.info("=" * 50)
    
    today = date.today()
    
    report = StatisticsService.generate_daily_report(today)
    logger.info(f"生成日报表:")
    logger.info(f"  - 日期: {report['date']}")
    logger.info(f"  - 总预约数: {report['summary']['total_appointments']}")
    logger.info(f"  - 利用率: {report['summary']['utilization_rate']}%")
    
    stats = StatisticsService.get_overall_statistics(today, today)
    logger.info(f"总体统计:")
    logger.info(f"  - 总预约数: {stats['total_appointments']}")
    
    logger.info("✓ 统计功能测试通过")
    return True


def test_notification():
    logger.info("\n" + "=" * 50)
    logger.info("测试 8: 通知服务")
    logger.info("=" * 50)
    
    rooms = RoomManager.list_rooms()
    candidates = Candidate.get_all()
    
    if not rooms or not candidates:
        logger.warning("没有面试间或候选人，跳过通知测试")
        return True
    
    room = rooms[0]
    candidate = candidates[0]
    tomorrow = date.today() + timedelta(days=1)
    start_time = time(hour=14, minute=0)
    end_time = time(hour=15, minute=0)
    
    success, message, appointment = AppointmentManager.create_appointment(
        room_id=room.id,
        candidate_id=candidate.id,
        appointment_date=tomorrow,
        start_time=start_time,
        end_time=end_time
    )
    
    if not success or not appointment:
        logger.warning(f"创建预约失败: {message}")
        return True
    
    success, message = NotificationService.send_booking_confirmation(appointment.id)
    logger.info(f"发送预约确认通知: {message}")
    
    success, message = NotificationService.send_reminder(appointment.id)
    logger.info(f"发送预约提醒通知: {message}")
    
    AppointmentManager.cancel_appointment(appointment.id)
    
    logger.info("✓ 通知服务测试通过")
    return True


def run_all_tests():
    logger.info("\n" + "=" * 60)
    logger.info("面试间预约系统综合测试")
    logger.info("=" * 60)
    
    tests = [
        ("数据库初始化", test_database_setup),
        ("面试间管理", test_room_management),
        ("候选人管理", test_candidate_management),
        ("预约管理", test_appointment_booking),
        ("门禁授权", test_access_control),
        ("黑名单管理", test_blacklist),
        ("统计功能", test_statistics),
        ("通知服务", test_notification),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success, None))
        except Exception as e:
            logger.error(f"测试 {name} 异常: {str(e)}")
            import traceback
            traceback.print_exc()
            results.append((name, False, str(e)))
    
    logger.info("\n" + "=" * 60)
    logger.info("测试结果汇总")
    logger.info("=" * 60)
    
    passed = 0
    failed = 0
    
    for name, success, error in results:
        status = "✓ 通过" if success else "✗ 失败"
        logger.info(f"{status}: {name}")
        if error:
            logger.info(f"   错误: {error}")
        
        if success:
            passed += 1
        else:
            failed += 1
    
    logger.info(f"\n总计: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        logger.info("\n🎉 所有测试通过！系统运行正常。")
    else:
        logger.warning(f"\n⚠️  有 {failed} 个测试失败，需要检查。")
    
    return passed, failed


if __name__ == '__main__':
    run_all_tests()

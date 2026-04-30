#!/usr/bin/env python3
"""
EV-Trip-Planner - 多Agent智能电车自驾行程规划系统
主入口文件

使用方法:
    python main.py                    # 交互式输入
    python main.py 北京 青岛          # 直接指定起点终点
    python main.py --demo             # 运行演示模式
"""
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import settings
from agents.coordinator import CoordinatorAgent
from utils.logger import setup_logger, default_logger


def print_banner():
    """打印欢迎横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   🚗 EV-Trip-Planner 🚗                                      ║
    ║   多Agent智能电车自驾行程规划系统                             ║
    ║   Multi-Agent Intelligent EV Trip Planning System           ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def interactive_mode():
    """交互式输入模式"""
    print("\n📝 请输入行程信息:")
    print("-" * 50)
    
    origin = input("🚗 出发城市: ").strip()
    if not origin:
        print("❌ 出发城市不能为空")
        return
    
    destination = input("🏁 目的城市: ").strip()
    if not destination:
        print("❌ 目的城市不能为空")
        return
    
    # 可选参数
    print("\n📋 可选参数（直接回车跳过）:")
    
    start_soc = input("🔋 出发电量(默认100%): ").strip()
    start_soc = int(start_soc) if start_soc else 100
    
    max_budget = input("💰 最大预算(元): ").strip()
    max_budget = int(max_budget) if max_budget else None
    
    hotel_level = input("🏨 住宿档次(经济/舒适/豪华,默认舒适): ").strip()
    hotel_level = hotel_level if hotel_level else "舒适"
    
    return {
        "origin": origin,
        "destination": destination,
        "preferences": {
            "start_soc": start_soc,
            "max_budget": max_budget,
            "hotel_level": hotel_level
        }
    }


def direct_mode(origin: str, destination: str, **kwargs):
    """直接指定起点终点模式"""
    return {
        "origin": origin,
        "destination": destination,
        "preferences": kwargs
    }


def demo_mode():
    """演示模式 - 使用预设案例"""
    # 北京到青岛的五一自驾经历
    print("\n" + "="*60)
    print("📺 演示模式: 北京 → 青岛 五一自驾游")
    print("="*60)
    
    return {
        "origin": "北京",
        "destination": "青岛",
        "preferences": {
            "start_soc": 95,
            "max_budget": 1500,
            "hotel_level": "舒适",
            "trip_type": "tourism",
            "trip_days": 3
        }
    }


def run_planning(context: dict):
    """执行行程规划"""
    coordinator = CoordinatorAgent()
    
    # 获取车辆配置
    vehicle_config = settings.get_vehicle_config()
    
    # 添加车辆配置到上下文
    context["vehicle_config"] = vehicle_config
    
    # 执行规划
    result = coordinator.process(context)
    
    # 打印报告
    if result.get("success"):
        print(result.get("report", ""))
    else:
        print(f"\n❌ 规划失败: {result.get('error', '未知错误')}")
    
    return result


def main():
    """主函数"""
    print_banner()
    
    # 确保必要的目录存在
    settings.ensure_directories()
    
    # 解析命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == "--demo" or sys.argv[1] == "-d":
            # 演示模式
            context = demo_mode()
        elif len(sys.argv) >= 3:
            # 直接指定起点终点
            context = direct_mode(sys.argv[1], sys.argv[2])
        else:
            print("用法:")
            print("  python main.py                    # 交互式输入")
            print("  python main.py 北京 青岛          # 直接指定起点终点")
            print("  python main.py --demo            # 演示模式")
            return
    else:
        # 交互式模式
        context = interactive_mode()
        if not context:
            return
    
    # 执行规划
    run_planning(context)
    
    print("\n✨ 规划完成！")


if __name__ == "__main__":
    main()

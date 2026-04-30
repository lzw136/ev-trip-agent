#!/usr/bin/env python3
"""
EV-Trip-Planner 示例脚本
演示如何使用多Agent系统进行行程规划
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import (
    RouteAgent, ChargingAgent, BudgetAgent, 
    WeatherAgent, CoordinatorAgent
)
from config.settings import settings


def example_individual_agents():
    """示例：单独使用各Agent"""
    print("\n" + "="*60)
    print("示例1: 单独使用各Agent")
    print("="*60)
    
    # 初始化各Agent
    route_agent = RouteAgent()
    charging_agent = ChargingAgent()
    budget_agent = BudgetAgent()
    weather_agent = WeatherAgent()
    
    # 路线规划
    print("\n[1] RouteAgent - 路线规划")
    route_result = route_agent.process({
        "origin": "北京",
        "destination": "青岛"
    })
    print(f"找到 {len(route_result.get('routes', []))} 条备选路线")
    
    if route_result.get("recommended_route"):
        route = route_result["recommended_route"]
        print(route_agent.get_route_summary(route))
    
    # 充电规划
    print("\n[2] ChargingAgent - 充电规划")
    charging_result = charging_agent.process({
        "route": route_result.get("recommended_route", {}),
        "vehicle_config": settings.get_vehicle_config(),
        "start_soc": 95
    })
    print(charging_agent.get_charging_plan_text(charging_result))
    
    # 预算计算
    print("\n[3] BudgetAgent - 预算计算")
    budget_result = budget_agent.process({
        "origin": "北京",
        "destination": "青岛",
        "route": route_result.get("recommended_route", {}),
        "charging_plans": charging_result.get("charging_plans", []),
        "preferences": {"hotel_level": "舒适"}
    })
    print(budget_agent.generate_budget_report(budget_result))
    
    # 天气查询
    print("\n[4] WeatherAgent - 天气查询")
    weather_result = weather_agent.process({
        "route": route_result.get("recommended_route", {})
    })
    print(weather_agent.get_weather_report(weather_result))


def example_coordinator():
    """示例：使用Coordinator Agent"""
    print("\n" + "="*60)
    print("示例2: 使用Coordinator Agent（完整规划流程）")
    print("="*60)
    
    coordinator = CoordinatorAgent()
    
    context = {
        "origin": "上海",
        "destination": "厦门",
        "preferences": {
            "start_soc": 100,
            "max_budget": 2000,
            "hotel_level": "舒适"
        },
        "vehicle_config": settings.get_vehicle_config()
    }
    
    result = coordinator.process(context)
    
    if result.get("success"):
        print(result.get("report", ""))


def example_multiple_routes():
    """示例：多条路线对比"""
    print("\n" + "="*60)
    print("示例3: 多条路线对比分析")
    print("="*60)
    
    route_agent = RouteAgent()
    
    # 北京到青岛的多条路线
    result = route_agent.process({
        "origin": "北京",
        "destination": "青岛"
    })
    
    routes = result.get("routes", [])
    
    print(f"\n共找到 {len(routes)} 条备选路线:\n")
    
    for i, route in enumerate(routes, 1):
        print(f"[路线{i}] {route.get('route_name')}")
        print(f"  距离: {route.get('distance')}km")
        print(f"  时长: {route.get('duration_formatted')}")
        print(f"  过路费: ¥{route.get('tolls'):.0f}")
        print(f"  评分: {route.get('scores', {}).get('total', 0):.1f}/100")
        if route.get('features'):
            print(f"  特色: {', '.join(route['features'])}")
        print()


def example_long_trip():
    """示例：长途旅行规划"""
    print("\n" + "="*60)
    print("示例4: 长途旅行规划（北京→成都）")
    print("="*60)
    
    coordinator = CoordinatorAgent()
    
    context = {
        "origin": "北京",
        "destination": "成都",
        "preferences": {
            "start_soc": 100,
            "max_budget": 3000,
            "hotel_level": "舒适",
            "trip_days": 4
        },
        "vehicle_config": settings.get_vehicle_config()
    }
    
    result = coordinator.process(context)
    
    if result.get("success"):
        print(result.get("report", ""))


def main():
    """运行所有示例"""
    print("\n" + "#"*60)
    print("# EV-Trip-Planner 示例演示")
    print("#"*60)
    
    # 示例1: 单独使用各Agent
    try:
        example_individual_agents()
    except Exception as e:
        print(f"示例1执行出错: {e}")
    
    # 示例2: 使用Coordinator
    try:
        example_coordinator()
    except Exception as e:
        print(f"示例2执行出错: {e}")
    
    # 示例3: 多路线对比
    try:
        example_multiple_routes()
    except Exception as e:
        print(f"示例3执行出错: {e}")
    
    # 示例4: 长途旅行
    try:
        example_long_trip()
    except Exception as e:
        print(f"示例4执行出错: {e}")
    
    print("\n" + "#"*60)
    print("# 示例演示完成！")
    print("#"*60)


if __name__ == "__main__":
    main()

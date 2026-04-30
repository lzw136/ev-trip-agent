"""
Budget Agent - 预算优化Agent
负责计算和优化行程费用
"""
from typing import List, Dict, Any, Optional
from agents.base import Agent
from tools.budget_tool import budget_tool, BudgetSummary
from config.settings import settings


class BudgetAgent(Agent):
    """
    预算优化Agent
    
    职责：
    1. 计算过路费、充电费等交通费用
    2. 估算住宿、餐饮费用
    3. 计算景点门票费用
    4. 提供预算优化建议
    """
    
    def __init__(self):
        super().__init__(
            name="BudgetAgent",
            description="负责行程预算计算和费用优化"
        )
        self.budget_tool = budget_tool
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理预算计算任务
        
        Args:
            context: 包含以下键的上下文:
                - route: 路线数据
                - charging_plans: 充电计划
                - preferences: 用户偏好
        
        Returns:
            Dict: 预算计算结果
        """
        route = context.get("route", {})
        charging_plans = context.get("charging_plans", [])
        preferences = context.get("preferences", {})
        
        origin = context.get("origin", route.get("waypoints", ["出发"])[0])
        destination = context.get("destination", route.get("waypoints", ["目的地"])[-1])
        
        self.logger.info(f"开始计算预算: {origin} -> {destination}")
        
        # 1. 提取基本信息
        distance = route.get("distance", 0)
        duration = route.get("duration", 0)
        tolls = route.get("tolls", 0)
        
        # 2. 处理充电计划
        charging_cost_data = self._process_charging_plans(charging_plans)
        
        # 3. 计算住宿（如果有长途）
        overnight_stops = self._calculate_overnight_stops(duration, distance)
        
        # 4. 处理景点门票
        attractions = route.get("attractions", preferences.get("attractions", []))
        
        # 5. 计算完整预算
        budget = self.budget_tool.calculate_full_budget(
            origin=origin,
            destination=destination,
            distance=distance,
            duration_minutes=duration,
            route_tolls=tolls,
            charging_plans=charging_cost_data,
            overnight_stops=overnight_stops,
            attractions=attractions,
            hotel_level=preferences.get("hotel_level", "舒适")
        )
        
        # 6. 尝试优化预算
        max_budget = preferences.get("max_budget")
        optimization = None
        if max_budget:
            optimization = self.budget_tool.optimize_budget(budget, max_budget, preferences)
        
        # 7. 生成费用分析
        cost_breakdown = self._analyze_cost_breakdown(budget, route)
        
        self.logger.info(f"预算计算完成: 总计¥{budget.total_cost:.0f}")
        
        return {
            "success": True,
            "budget_summary": budget.get_summary(),
            "cost_breakdown": budget.get_breakdown(),
            "total_cost": budget.total_cost,
            "overnight_stops": overnight_stops,
            "charging_count": budget.charging_count,
            "charging_amount": budget.charging_amount,
            "cost_per_km": budget.total_cost / distance if distance > 0 else 0,
            "cost_per_hour": budget.total_cost / (duration / 60) if duration > 0 else 0,
            "optimization": optimization,
            "cost_breakdown_analysis": cost_breakdown
        }
    
    def _process_charging_plans(self, charging_plans: List[Dict]) -> List[Dict]:
        """处理充电计划，提取费用信息"""
        processed = []
        for plan in charging_plans:
            processed.append({
                "station_name": plan.get("station_name", "充电站"),
                "charge_amount": plan.get("charge_amount", 0),
                "price": plan.get("charge_cost", 0) / plan.get("charge_amount", 1) if plan.get("charge_amount", 0) > 0 else 1.2,
                "arrival_soc": plan.get("arrival_soc", 30),
                "target_soc": plan.get("target_soc", 80)
            })
        return processed
    
    def _calculate_overnight_stops(self, duration_minutes: int, distance: float) -> int:
        """计算需要过夜的次数"""
        hours = duration_minutes / 60
        
        # 根据时长判断是否需要过夜
        # 一般超过8小时驾驶需要休息
        if hours > 10:
            return max(1, int(hours / 8))
        return 0
    
    def _analyze_cost_breakdown(self, budget: BudgetSummary, route: Dict) -> Dict[str, Any]:
        """分析费用构成"""
        total = budget.total_cost
        if total == 0:
            return {"error": "预算为0，无法分析"}
        
        breakdown = {
            "toll_ratio": budget.toll_cost / total * 100,
            "charging_ratio": budget.fuel_cost / total * 100,
            "parking_ratio": budget.parking_cost / total * 100,
            "accommodation_ratio": budget.accommodation_cost / total * 100,
            "food_ratio": budget.food_cost / total * 100,
            "attraction_ratio": budget.attraction_cost / total * 100
        }
        
        # 找出最大的费用项
        ratios = {k: v for k, v in breakdown.items() if v > 0}
        if ratios:
            largest = max(ratios.items(), key=lambda x: x[1])
            breakdown["largest_expense"] = {
                "category": largest[0].replace("_ratio", ""),
                "percentage": largest[1]
            }
        
        # 费用评估
        if breakdown["toll_ratio"] > 50:
            breakdown["assessment"] = "过路费占比较高，建议考虑国道替代方案"
        elif breakdown["charging_ratio"] > 30:
            breakdown["assessment"] = "充电费用占比较高，可关注电价优惠时段"
        else:
            breakdown["assessment"] = "费用构成较为均衡"
        
        return breakdown
    
    def generate_budget_report(self, budget_result: Dict) -> str:
        """生成预算报告"""
        if not budget_result.get("success"):
            return f"❌ 预算计算失败"
        
        lines = [
            f"\n{'='*50}",
            f"💰 行程预算报告",
            f"{'='*50}"
        ]
        
        breakdown = budget_result.get("cost_breakdown", {})
        lines.append(f"\n📊 费用明细:")
        for category, amount in breakdown.items():
            if category != "总计":
                lines.append(f"   {category}: ¥{amount:.0f}")
        
        lines.append(f"\n💵 总计: ¥{budget_result.get('total_cost', 0):.0f}")
        
        # 每公里成本
        cost_per_km = budget_result.get("cost_per_km", 0)
        lines.append(f"\n📈 成本分析:")
        lines.append(f"   每公里成本: ¥{cost_per_km:.2f}")
        
        # 费用构成分析
        analysis = budget_result.get("cost_breakdown_analysis", {})
        if "assessment" in analysis:
            lines.append(f"\n💡 评估: {analysis['assessment']}")
        
        # 优化建议
        optimization = budget_result.get("optimization")
        if optimization:
            lines.append(f"\n🔧 优化建议:")
            for suggestion in optimization.get("suggestions", []):
                lines.append(f"   • {suggestion}")
            if optimization.get("potential_savings", 0) > 0:
                lines.append(f"\n   💵 可节省: ¥{optimization.get('potential_savings', 0):.0f}")
        
        lines.append(f"\n{'='*50}")
        
        return "\n".join(lines)

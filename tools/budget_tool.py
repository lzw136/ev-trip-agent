"""
Budget Calculation Tool
预算计算工具 - 计算行程的各项费用
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from config.settings import settings
from utils.logger import default_logger


@dataclass
class CostItem:
    """费用项目类"""
    category: str        # 费用类别
    item: str             # 费用项目
    amount: float         # 金额（元）
    quantity: int = 1     # 数量
    unit: str = ""        # 单位
    note: str = ""         # 备注
    
    @property
    def subtotal(self) -> float:
        return self.amount * self.quantity


@dataclass
class BudgetSummary:
    """预算汇总类"""
    origin: str
    destination: str
    distance: float
    duration: int  # 分钟
    cost_items: List[CostItem] = field(default_factory=list)
    
    # 各类费用汇总
    toll_cost: float = 0
    fuel_cost: float = 0  # 充电费用
    parking_cost: float = 0
    accommodation_cost: float = 0
    food_cost: float = 0
    attraction_cost: float = 0
    other_cost: float = 0
    
    # 统计数据
    charging_count: int = 0
    charging_amount: float = 0  # 总充电量 kWh
    overnight_stops: int = 0
    
    def add_cost(self, cost_item: CostItem):
        """添加费用项目"""
        self.cost_items.append(cost_item)
        self._update_totals(cost_item)
    
    def _update_totals(self, item: CostItem):
        """更新费用汇总"""
        category_map = {
            "过路费": "toll_cost",
            "充电费": "fuel_cost",
            "停车费": "parking_cost",
            "住宿": "accommodation_cost",
            "餐饮": "food_cost",
            "门票": "attraction_cost",
        }
        
        field_name = category_map.get(item.category, "other_cost")
        current_value = getattr(self, field_name)
        setattr(self, field_name, current_value + item.subtotal)
    
    @property
    def total_cost(self) -> float:
        """总费用"""
        return (self.toll_cost + self.fuel_cost + self.parking_cost + 
                self.accommodation_cost + self.food_cost + 
                self.attraction_cost + self.other_cost)
    
    def get_breakdown(self) -> Dict[str, float]:
        """获取费用明细"""
        return {
            "过路费": self.toll_cost,
            "充电费": self.fuel_cost,
            "停车费": self.parking_cost,
            "住宿费": self.accommodation_cost,
            "餐饮费": self.food_cost,
            "门票费": self.attraction_cost,
            "其他费用": self.other_cost,
            "总计": self.total_cost
        }
    
    def get_summary(self) -> str:
        """获取预算摘要"""
        lines = [
            "=" * 50,
            f"📊 行程预算明细",
            f"{'=' * 50}",
            f"路线: {self.origin} → {self.destination}",
            f"总里程: {self.distance:.0f}km",
            f"预计时长: {self.duration // 60}小时{self.duration % 60}分钟",
            "-" * 50,
            "费用明细:",
            f"  🚗 过路费: ¥{self.toll_cost:.0f}",
            f"  🔌 充电费: ¥{self.fuel_cost:.0f} (充{self.charging_amount:.1f}kWh)",
            f"  🅿️ 停车费: ¥{self.parking_cost:.0f}",
            f"  🏨 住宿费: ¥{self.accommodation_cost:.0f}",
            f"  🍜 餐饮费: ¥{self.food_cost:.0f}",
            f"  🎫 门票费: ¥{self.attraction_cost:.0f}",
            f"  📦 其他费用: ¥{self.other_cost:.0f}",
            "-" * 50,
            f"💰 预算总计: ¥{self.total_cost:.0f}",
            f"  (充电{self.charging_count}次, {'需过夜' if self.overnight_stops > 0 else '当天到达'})",
            "=" * 50
        ]
        return "\n".join(lines)


class BudgetTool:
    """
    预算工具类
    
    提供行程费用计算功能，包括：
    - 过路费计算
    - 充电费用计算
    - 停车费用计算
    - 住宿费用计算
    - 餐饮费用估算
    - 门票费用计算
    """
    
    def __init__(self):
        self.logger = default_logger
    
    def calculate_toll_cost(self, distance: float, route_type: str = "高速") -> float:
        """
        计算过路费
        
        Args:
            distance: 行驶距离（公里）
            route_type: 路线类型
        
        Returns:
            float: 过路费（元）
        """
        # 高速费率（元/公里）
        toll_rates = {
            "高速": settings.TOLL_RATE,
            "一级": 0.4,
            "二级": 0.3
        }
        
        rate = toll_rates.get(route_type, settings.TOLL_RATE)
        return distance * rate
    
    def calculate_charging_cost(
        self,
        charging_amount: float,
        price_per_kwh: float = 1.2,
        service_fee: float = 0
    ) -> float:
        """
        计算充电费用
        
        Args:
            charging_amount: 充电量（kWh）
            price_per_kwh: 电价（元/kWh）
            service_fee: 服务费（元）
        
        Returns:
            float: 充电费用
        """
        return charging_amount * price_per_kwh + service_fee
    
    def calculate_parking_cost(
        self,
        duration_hours: float,
        hourly_rate: float = None,
        daily_rate: float = 50,
        max_daily: bool = True
    ) -> float:
        """
        计算停车费用
        
        Args:
            duration_hours: 停车时长（小时）
            hourly_rate: 小时费率
            daily_rate: 每日封顶费率
            max_daily: 是否启用每日封顶
        
        Returns:
            float: 停车费用
        """
        if hourly_rate is None:
            hourly_rate = settings.PARKING_RATE
        
        if max_daily and duration_hours >= 8:
            # 超过8小时按天计算
            days = int(duration_hours / 8)
            remainder = duration_hours % 8
            return days * daily_rate + min(remainder * hourly_rate, daily_rate)
        
        return duration_hours * hourly_rate
    
    def estimate_accommodation(
        self,
        nights: int,
        hotel_level: str = "经济"
    ) -> float:
        """
        估算住宿费用
        
        Args:
            nights: 住宿晚数
            hotel_level: 酒店档次 (经济/舒适/豪华)
        
        Returns:
            float: 住宿费用
        """
        rates = {
            "经济": 150,
            "舒适": 300,
            "豪华": 600
        }
        return nights * rates.get(hotel_level, 200)
    
    def estimate_food_cost(
        self,
        days: int,
        meals_per_day: int = 3,
        cost_per_meal: float = 50
    ) -> float:
        """
        估算餐饮费用
        
        Args:
            days: 天数
            meals_per_day: 每日餐数
            cost_per_meal: 每餐费用
        
        Returns:
            float: 餐饮费用
        """
        return days * meals_per_day * cost_per_meal
    
    def calculate_full_budget(
        self,
        origin: str,
        destination: str,
        distance: float,
        duration_minutes: int,
        route_tolls: float,
        charging_plans: List[Dict] = None,
        overnight_stops: int = 0,
        attractions: List[Dict] = None,
        hotel_level: str = "舒适"
    ) -> BudgetSummary:
        """
        计算完整行程预算
        
        Args:
            origin: 出发城市
            destination: 目的城市
            distance: 总里程
            duration_minutes: 预计时长
            route_tolls: 路线过路费
            charging_plans: 充电计划列表
            overnight_stops: 过夜次数
            attractions: 景点列表
            hotel_level: 住宿档次
        
        Returns:
            BudgetSummary: 预算汇总
        """
        budget = BudgetSummary(
            origin=origin,
            destination=destination,
            distance=distance,
            duration=duration_minutes
        )
        
        # 过路费
        budget.add_cost(CostItem(
            category="过路费",
            item="高速公路费",
            amount=route_tolls,
            note="按距离计算"
        ))
        
        # 充电费用
        total_charging = 0
        total_charge_cost = 0
        if charging_plans:
            for plan in charging_plans:
                charge_amount = plan.get("charge_amount", 0)
                price = plan.get("price", 1.2)
                cost = charge_amount * price
                
                total_charging += charge_amount
                total_charge_cost += cost
                
                budget.add_cost(CostItem(
                    category="充电费",
                    item=f"{plan.get('station_name', '充电站')}充电",
                    amount=cost,
                    note=f"充{charge_amount:.1f}kWh @{price:.2f}元/kWh"
                ))
        
        budget.charging_count = len(charging_plans) if charging_plans else 0
        budget.charging_amount = total_charging
        
        # 停车费用
        # 粗略估算：高速服务区免费，市区景点停车
        if attractions:
            parking_hours = len(attractions) * 3  # 每个景点约3小时
            parking_cost = self.calculate_parking_cost(parking_hours)
            budget.add_cost(CostItem(
                category="停车费",
                item="景区停车费",
                amount=parking_cost,
                note=f"{len(attractions)}个景点"
            ))
        
        # 住宿费用
        if overnight_stops > 0:
            accommodation_cost = self.estimate_accommodation(overnight_stops, hotel_level)
            budget.add_cost(CostItem(
                category="住宿",
                item=f"{hotel_level}型酒店",
                amount=accommodation_cost,
                note=f"{overnight_stops}晚"
            ))
            budget.overnight_stops = overnight_stops
        
        # 餐饮费用
        hours = duration_minutes / 60
        days = max(1, hours / 10)  # 约每10小时一天
        food_cost = self.estimate_food_cost(int(days) + 1)
        budget.add_cost(CostItem(
            category="餐饮",
            item="沿途餐饮",
            amount=food_cost,
            note=f"约{int(days) + 1}天"
        ))
        
        # 门票费用
        if attractions:
            for attr in attractions:
                budget.add_cost(CostItem(
                    category="门票",
                    item=attr.get("name", "景点"),
                    amount=attr.get("price", 50),
                    quantity=attr.get("people", 1),
                    note=f"¥{attr.get('price', 50)}/人"
                ))
        
        return budget
    
    def optimize_budget(
        self,
        budget: BudgetSummary,
        max_budget: float = None,
        preferences: Dict = None
    ) -> Dict[str, Any]:
        """
        优化预算方案
        
        Args:
            budget: 原始预算
            max_budget: 最大预算限制
            preferences: 用户偏好设置
        
        Returns:
            Dict: 优化建议
        """
        suggestions = []
        potential_savings = 0
        
        # 检查是否超预算
        if max_budget and budget.total_cost > max_budget:
            diff = budget.total_cost - max_budget
            suggestions.append(f"当前预算超出{max_budget:.0f}元限制，建议节省{diff:.0f}元")
        
        # 过路费优化
        if budget.toll_cost > 300:
            suggestions.append("过路费较高，可考虑国道替代方案（会增加时间但节省费用）")
            potential_savings += budget.toll_cost * 0.3
        
        # 住宿优化
        if budget.accommodation_cost > 500:
            suggestions.append("住宿费用偏高，可考虑选择经济型酒店或民宿")
            potential_savings += budget.accommodation_cost * 0.3
        
        # 充电优化
        if budget.charging_count > 3:
            suggestions.append("充电次数较多，可考虑选择更大电池或更高功率快充")
        
        # 餐饮优化
        if budget.food_cost > 300:
            suggestions.append("餐饮费用较高，沿途服务区性价比一般，可自带食物")
            potential_savings += budget.food_cost * 0.2
        
        return {
            "original_budget": budget.total_cost,
            "suggestions": suggestions,
            "potential_savings": potential_savings,
            "optimized_budget": budget.total_cost - potential_savings,
            "can_meet_budget": max_budget is None or (budget.total_cost - potential_savings) <= max_budget
        }


# 创建全局工具实例
budget_tool = BudgetTool()

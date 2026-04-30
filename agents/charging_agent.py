"""
Charging Agent - 充电规划Agent
负责电车充电站点规划和充电策略制定
"""
from typing import List, Dict, Any, Optional
from agents.base import Agent
from tools.charging_tool import charging_tool, ChargingStation, ChargingPlan
from config.settings import settings


class ChargingAgent(Agent):
    """
    充电规划Agent
    
    职责：
    1. 根据路线规划充电站点
    2. 计算每次充电的时间和费用
    3. 识别续航焦虑点
    4. 提供充电优化建议
    """
    
    def __init__(self):
        super().__init__(
            name="ChargingAgent",
            description="负责电车充电站点规划和策略"
        )
        self.charging_tool = charging_tool
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理充电规划任务
        
        Args:
            context: 包含以下键的上下文:
                - route: 选定的路线数据
                - vehicle_config: 车辆配置
                - start_soc: 出发时电量（默认100%）
        
        Returns:
            Dict: 充电规划结果
        """
        route = context.get("route", {})
        vehicle_config = context.get("vehicle_config", settings.get_vehicle_config())
        start_soc = context.get("start_soc", 100)
        
        self.logger.info(f"开始规划充电: 路线{route.get('route_id')}, 出发电量{start_soc}%")
        
        # 1. 提取路线信息
        route_distance = route.get("distance", 0)
        waypoints = route.get("waypoints", [])
        segments = route.get("segments", [])
        
        if not waypoints:
            return {
                "success": False,
                "error": "路线数据不完整，缺少途经点信息",
                "charging_plans": []
            }
        
        # 2. 计算总续航和所需充电次数
        vehicle_analysis = self._analyze_vehicle_range(vehicle_config, start_soc, route_distance)
        
        # 3. 规划沿途充电站
        charging_plans = self._plan_charging_stops(
            waypoints, segments, vehicle_config, start_soc
        )
        
        # 4. 分析续航焦虑点
        anxiety_points = self._identify_anxiety_points(
            waypoints, segments, vehicle_config, start_soc, charging_plans
        )
        
        # 5. 生成充电摘要
        summary = self._generate_charging_summary(
            charging_plans, vehicle_analysis
        )
        
        self.logger.info(f"充电规划完成: 共{len(charging_plans)}个充电站点")
        
        return {
            "success": True,
            "charging_plans": [self._plan_to_dict(plan) for plan in charging_plans],
            "vehicle_analysis": vehicle_analysis,
            "anxiety_points": anxiety_points,
            "summary": summary,
            "total_charging_time": sum(p.charge_duration for p in charging_plans),
            "total_charging_cost": sum(p.total_cost for p in charging_plans),
            "total_charge_amount": sum(p.charge_amount for p in charging_plans)
        }
    
    def _analyze_vehicle_range(
        self,
        vehicle_config: Dict,
        start_soc: float,
        route_distance: float
    ) -> Dict[str, Any]:
        """分析车辆续航能力"""
        battery_capacity = vehicle_config["battery_capacity"]
        consumption_rate = vehicle_config["consumption_rate"]
        min_soc = vehicle_config["min_soc"]
        
        # 可用电量
        usable_capacity = battery_capacity * (start_soc - min_soc) / 100
        
        # 单次充电最大续航
        max_range = battery_capacity / consumption_rate * 100
        safe_range = usable_capacity / consumption_rate * 100  # 安全续航（留有余量）
        
        return {
            "battery_capacity": battery_capacity,
            "consumption_rate": consumption_rate,
            "max_range": max_range,
            "safe_range": safe_range,
            "start_soc": start_soc,
            "can_complete_trip": safe_range >= route_distance,
            "requires_charging": safe_range < route_distance,
            "estimated_stops_needed": max(0, int(route_distance / safe_range))
        }
    
    def _plan_charging_stops(
        self,
        waypoints: List[str],
        segments: List[Dict],
        vehicle_config: Dict,
        start_soc: float
    ) -> List[ChargingPlan]:
        """规划充电站点"""
        # 使用工具类进行规划
        charging_plans = self.charging_tool.plan_charging_stops(
            route_distance=sum(seg.get("distance", 0) for seg in segments),
            route_segments=segments,
            vehicle_config=vehicle_config,
            start_soc=start_soc,
            prefer_fast=True
        )
        
        # 如果工具没有规划出充电站但续航不够，手动规划
        if not charging_plans:
            battery_capacity = vehicle_config["battery_capacity"]
            consumption_rate = vehicle_config["consumption_rate"]
            max_soc = vehicle_config["max_soc"]
            
            current_distance = 0
            current_soc = start_soc
            
            for i, segment in enumerate(segments):
                segment_distance = segment.get("distance", 0)
                current_distance += segment_distance
                
                # 消耗的电量
                energy_used = segment_distance / 100 * consumption_rate
                soc_used = energy_used / battery_capacity * 100
                arrival_soc = current_soc - soc_used
                
                # 如果到达下一个城市时电量不足
                if arrival_soc < 25 and i < len(segments) - 1:
                    city = segment.get("to", waypoints[i + 1] if i + 1 < len(waypoints) else "服务区")
                    stations = self.charging_tool.search_stations(city)
                    
                    if stations:
                        best_station = stations[0]  # 选择第一个可用站
                        target_soc = min(max_soc, 80)
                        
                        plan = self.charging_tool.calculate_charging_plan(
                            best_station,
                            max(arrival_soc, 20),
                            target_soc,
                            vehicle_config
                        )
                        plan.recommended = True
                        charging_plans.append(plan)
                        current_soc = target_soc
        
        return charging_plans
    
    def _identify_anxiety_points(
        self,
        waypoints: List[str],
        segments: List[Dict],
        vehicle_config: Dict,
        start_soc: float,
        charging_plans: List[ChargingPlan]
    ) -> List[Dict[str, Any]]:
        """识别续航焦虑点"""
        anxiety_points = []
        
        battery_capacity = vehicle_config["battery_capacity"]
        consumption_rate = vehicle_config["consumption_rate"]
        min_soc = vehicle_config["min_soc"]
        
        # 已规划的充电站城市
        charged_cities = set()
        for plan in charging_plans:
            charged_cities.add(plan.station.city)
        
        current_soc = start_soc
        current_distance = 0
        
        for i, segment in enumerate(segments):
            segment_distance = segment.get("distance", 0)
            current_distance += segment_distance
            
            # 到达时的电量
            energy_used = segment_distance / 100 * consumption_rate
            soc_used = energy_used / battery_capacity * 100
            arrival_soc = current_soc - soc_used
            
            # 检查是否有焦虑
            if arrival_soc <= min_soc + 10:
                anxiety_level = "high" if arrival_soc <= min_soc else "medium"
                anxiety_points.append({
                    "location": segment.get("to", f"第{i+1}段终点"),
                    "arrival_soc": round(arrival_soc, 1),
                    "anxiety_level": anxiety_level,
                    "reason": "电量低于安全阈值" if arrival_soc <= min_soc else "电量偏低，建议充电",
                    "segment_index": i
                })
            
            # 检查超长路段
            if segment_distance > 300:
                anxiety_points.append({
                    "location": f"{segment.get('from', '')}-{segment.get('to', '')}",
                    "segment_distance": segment_distance,
                    "anxiety_level": "medium",
                    "reason": f"路段长达{segment_distance}km，需注意电量",
                    "segment_index": i
                })
            
            current_soc = arrival_soc
        
        return anxiety_points
    
    def _plan_to_dict(self, plan: ChargingPlan) -> Dict[str, Any]:
        """将充电计划转换为字典"""
        return {
            "station_name": plan.station.name,
            "station_city": plan.station.city,
            "station_address": plan.station.address,
            "arrival_soc": plan.arrival_soc,
            "target_soc": plan.target_soc,
            "charge_amount": plan.charge_amount,
            "charge_duration": plan.charge_duration,
            "charge_cost": plan.charge_cost,
            "parking_cost": plan.parking_cost,
            "total_cost": plan.total_cost,
            "wait_time": plan.station.wait_time,
            "operator": plan.station.operator,
            "facilities": plan.station.facilities,
            "recommended": plan.recommended,
            "fast_chargers": plan.station.fast_chargers
        }
    
    def _generate_charging_summary(
        self,
        charging_plans: List[ChargingPlan],
        vehicle_analysis: Dict
    ) -> str:
        """生成充电摘要"""
        if not charging_plans:
            return "✅ 电量充足，无需途中充电，可直达目的地"
        
        lines = [
            f"\n{'='*50}",
            f"🔌 充电规划摘要",
            f"{'='*50}"
        ]
        
        total_time = 0
        total_cost = 0
        
        for i, plan in enumerate(charging_plans, 1):
            lines.append(f"\n📍 充电点{i}: {plan.station.city}")
            lines.append(f"   充电站: {plan.station.name}")
            lines.append(f"   电量: {plan.arrival_soc:.0f}% → {plan.target_soc:.0f}%")
            lines.append(f"   充电量: {plan.charge_amount:.1f}kWh")
            lines.append(f"   时长: 约{plan.charge_duration}分钟")
            lines.append(f"   费用: ¥{plan.total_cost:.0f}")
            if plan.station.wait_time > 0:
                lines.append(f"   ⚠️ 预计等待: {plan.station.wait_time}分钟")
            
            total_time += plan.charge_duration + plan.station.wait_time
            total_cost += plan.total_cost
        
        lines.append(f"\n{'-'*50}")
        lines.append(f"📊 总计:")
        lines.append(f"   充电次数: {len(charging_plans)}次")
        lines.append(f"   总充电量: {sum(p.charge_amount for p in charging_plans):.1f}kWh")
        lines.append(f"   充电时长: 约{total_time}分钟")
        lines.append(f"   充电费用: ¥{total_cost:.0f}")
        
        # 焦虑点提醒
        lines.append(f"\n⚠️ 注意事项:")
        lines.append(f"   车辆续航: {vehicle_analysis['max_range']:.0f}km")
        lines.append(f"   安全续航: {vehicle_analysis['safe_range']:.0f}km")
        
        return "\n".join(lines)
    
    def get_charging_plan_text(self, charging_result: Dict) -> str:
        """生成充电计划的详细文本"""
        if not charging_result.get("success"):
            return f"❌ 充电规划失败: {charging_result.get('error', '未知错误')}"
        
        return charging_result.get("summary", "")

"""
Coordinator Agent - 协调Agent
负责汇总各Agent结果，进行多轮推理优化，生成最终行程方案
"""
from typing import List, Dict, Any, Optional
from agents.base import Agent, Message
from config.settings import settings
from utils.logger import default_logger


class CoordinatorAgent(Agent):
    """
    协调Agent（主控Agent）
    
    职责：
    1. 接收用户的行程规划请求
    2. 协调各个专业Agent并行工作
    3. 汇总各Agent的分析结果
    4. 进行多轮推理优化
    5. 生成最终的行程规划方案
    """
    
    def __init__(self):
        super().__init__(
            name="CoordinatorAgent",
            description="协调各Agent工作，生成最终行程方案"
        )
        self.max_iterations = 3  # 最大优化轮次
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理行程规划任务（协调流程）
        
        协作流程：
        1. 接收用户请求（起点、终点、偏好）
        2. 并行调用各专业Agent
        3. 汇总分析结果
        4. 多轮优化（可选）
        5. 生成最终方案
        
        Args:
            context: 包含以下键的上下文:
                - origin: 出发城市
                - destination: 目的城市
                - preferences: 用户偏好
                - vehicle_config: 车辆配置
        
        Returns:
            Dict: 最终行程规划结果
        """
        origin = context.get("origin")
        destination = context.get("destination")
        preferences = context.get("preferences", {})
        vehicle_config = context.get("vehicle_config", settings.get_vehicle_config())
        
        self.logger.info(f"="*60)
        self.logger.info(f"🚀 开始行程规划: {origin} → {destination}")
        self.logger.info(f"="*60)
        
        # ========== 第一阶段：并行规划 ==========
        self.logger.info("\n📋 阶段1: 并行规划")
        
        # 导入各Agent
        from agents.route_agent import RouteAgent
        from agents.charging_agent import ChargingAgent
        from agents.budget_agent import BudgetAgent
        from agents.weather_agent import WeatherAgent
        
        # 创建Agent实例
        route_agent = RouteAgent()
        charging_agent = ChargingAgent()
        budget_agent = BudgetAgent()
        weather_agent = WeatherAgent()
        
        # 1. Route Agent: 生成路线方案
        self.logger.info("   [1/4] RouteAgent: 生成备选路线...")
        route_result = route_agent.process({
            "origin": origin,
            "destination": destination,
            "preferences": preferences
        })
        
        if not route_result.get("success"):
            return {
                "success": False,
                "error": f"路线规划失败: {route_result.get('error')}"
            }
        
        # 选择推荐路线
        selected_route = route_result.get("recommended_route", route_result["routes"][0])
        self.logger.info(f"   ✅ 路线规划完成: {selected_route.get('route_name')}")
        
        # ========== 第二阶段：专项分析（可并行） ==========
        self.logger.info("\n📋 阶段2: 专项分析")
        
        # 2. Charging Agent: 规划充电站点
        self.logger.info("   [2/4] ChargingAgent: 规划充电站点...")
        charging_result = charging_agent.process({
            "route": selected_route,
            "vehicle_config": vehicle_config,
            "start_soc": preferences.get("start_soc", 100)
        })
        self.logger.info(f"   ✅ 充电规划完成: {charging_result.get('total_charging_time', 0)}分钟")
        
        # 3. Budget Agent: 计算费用预算
        self.logger.info("   [3/4] BudgetAgent: 计算行程预算...")
        budget_result = budget_agent.process({
            "origin": origin,
            "destination": destination,
            "route": selected_route,
            "charging_plans": charging_result.get("charging_plans", []),
            "preferences": preferences
        })
        self.logger.info(f"   ✅ 预算计算完成: ¥{budget_result.get('total_cost', 0):.0f}")
        
        # 4. Weather Agent: 查询天气预报
        self.logger.info("   [4/4] WeatherAgent: 查询沿途天气...")
        weather_result = weather_agent.process({
            "route": selected_route,
            "start_date": preferences.get("start_date"),
            "trip_days": preferences.get("trip_days", 3)
        })
        risk_level = weather_result.get("risk_analysis", {}).get("overall_level", "未知")
        self.logger.info(f"   ✅ 天气查询完成: 风险等级 {risk_level}")
        
        # ========== 第三阶段：协调优化 ==========
        self.logger.info("\n📋 阶段3: 协调优化")
        
        # 检查是否有冲突需要解决
        conflicts = self._detect_conflicts(
            charging_result, weather_result, preferences
        )
        
        if conflicts:
            self.logger.warning(f"   ⚠️ 检测到{len(conflicts)}个潜在冲突")
            optimization = self._resolve_conflicts(
                conflicts, selected_route, charging_result, budget_result
            )
        else:
            self.logger.info("   ✅ 未检测到明显冲突")
            optimization = None
        
        # ========== 第四阶段：生成最终方案 ==========
        self.logger.info("\n📋 阶段4: 生成最终方案")
        
        final_plan = self._generate_final_plan(
            origin=origin,
            destination=destination,
            route=selected_route,
            route_options=route_result["routes"],
            charging=charging_result,
            budget=budget_result,
            weather=weather_result,
            optimization=optimization,
            preferences=preferences,
            vehicle_config=vehicle_config
        )
        
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"✅ 行程规划完成!")
        self.logger.info(f"{'='*60}")
        
        return final_plan
    
    def _detect_conflicts(
        self,
        charging_result: Dict,
        weather_result: Dict,
        preferences: Dict
    ) -> List[Dict[str, Any]]:
        """检测各Agent结果之间的冲突"""
        conflicts = []
        
        # 1. 检查天气对充电的影响
        weather_forecasts = weather_result.get("weather_forecasts", [])
        charging_plans = charging_result.get("charging_plans", [])
        
        for forecast in weather_forecasts:
            # 大雨/大雪天气
            if forecast.get("weather", "") in ["暴雨", "大雪", "中雪", "雷阵雨"]:
                conflicts.append({
                    "type": "weather_charging",
                    "severity": "high",
                    "description": f"{forecast['city']}预计{forecast['weather']}，充电可能不便",
                    "affected_station": forecast["city"]
                })
            
            # 极端低温
            if forecast.get("temp_low", 20) < 0:
                conflicts.append({
                    "type": "cold_weather",
                    "severity": "medium",
                    "description": f"{forecast['city']}低温{forecast['temp_low']}°C，影响电池性能",
                    "suggestion": "预留更多电量"
                })
        
        # 2. 检查预算超限
        budget = preferences.get("max_budget")
        total_cost = charging_result.get("total_charging_cost", 0)
        if budget and total_cost > budget * 0.5:  # 充电费用超过预算50%
            conflicts.append({
                "type": "budget_warning",
                "severity": "medium",
                "description": "充电费用较高",
                "suggestion": "可考虑优化充电站点选择"
            })
        
        # 3. 检查续航焦虑点
        anxiety_points = charging_result.get("anxiety_points", [])
        high_anxiety = [p for p in anxiety_points if p.get("anxiety_level") == "high"]
        if high_anxiety:
            conflicts.append({
                "type": "range_anxiety",
                "severity": "high",
                "description": f"存在{len(high_anxiety)}个高风险续航焦虑点",
                "affected_points": high_anxiety
            })
        
        return conflicts
    
    def _resolve_conflicts(
        self,
        conflicts: List[Dict[str, Any]],
        route: Dict,
        charging_result: Dict,
        budget_result: Dict
    ) -> Dict[str, Any]:
        """解决检测到的冲突"""
        resolutions = []
        
        for conflict in conflicts:
            resolution = {
                "conflict": conflict,
                "resolved": True,
                "actions": []
            }
            
            if conflict["type"] == "weather_charging":
                # 建议避开恶劣天气地区的充电站，或增加备选
                resolution["actions"].append("建议选择室内充电站或延迟充电")
                resolution["actions"].append("准备充电防雨装备")
            
            elif conflict["type"] == "cold_weather":
                # 低温天气建议
                resolution["actions"].append("出发前将电池预热")
                resolution["actions"].append("预留20%额外电量")
            
            elif conflict["type"] == "range_anxiety":
                # 续航焦虑解决
                resolution["actions"].append("建议增加充电次数")
                resolution["actions"].append("选择更高功率的快充站")
            
            elif conflict["type"] == "budget_warning":
                # 预算优化
                resolution["actions"].append("可考虑谷时充电以节省费用")
            
            resolutions.append(resolution)
        
        return {
            "total_conflicts": len(conflicts),
            "resolutions": resolutions,
            "summary": self._format_resolutions(resolutions)
        }
    
    def _format_resolutions(self, resolutions: List[Dict]) -> str:
        """格式化冲突解决方案"""
        lines = ["\n🔧 冲突解决:"]
        for i, res in enumerate(resolutions, 1):
            lines.append(f"\n   [{i}] {res['conflict']['description']}")
            for action in res['actions']:
                lines.append(f"       → {action}")
        return "\n".join(lines)
    
    def _generate_final_plan(
        self,
        origin: str,
        destination: str,
        route: Dict,
        route_options: List[Dict],
        charging: Dict,
        budget: Dict,
        weather: Dict,
        optimization: Optional[Dict],
        preferences: Dict,
        vehicle_config: Dict
    ) -> Dict[str, Any]:
        """生成最终行程规划方案"""
        
        # 构建最终方案
        final_plan = {
            "success": True,
            "plan_id": f"plan_{origin[:2]}_{destination[:2]}",
            "created_at": self._get_timestamp(),
            
            # 基础信息
            "origin": origin,
            "destination": destination,
            
            # 路线信息
            "route": {
                "selected": route,
                "alternatives": [r for r in route_options if r != route][:2]
            },
            
            # 充电规划
            "charging": {
                "plans": charging.get("charging_plans", []),
                "total_time": charging.get("total_charging_time", 0),
                "total_cost": charging.get("total_charging_cost", 0),
                "anxiety_points": charging.get("anxiety_points", [])
            },
            
            # 预算信息
            "budget": {
                "total_cost": budget.get("total_cost", 0),
                "breakdown": budget.get("cost_breakdown", {}),
                "per_km_cost": budget.get("cost_per_km", 0)
            },
            
            # 天气信息
            "weather": {
                "forecasts": weather.get("weather_forecasts", []),
                "risk_level": weather.get("risk_analysis", {}).get("overall_level", "未知"),
                "should_adjust": weather.get("should_adjust_trip", False)
            },
            
            # 优化信息
            "optimization": optimization,
            
            # 车辆配置
            "vehicle": vehicle_config,
            
            # 建议
            "recommendations": self._compile_recommendations(
                route, charging, budget, weather
            )
        }
        
        # 生成格式化报告
        final_plan["report"] = self._generate_full_report(final_plan)
        
        return final_plan
    
    def _compile_recommendations(
        self,
        route: Dict,
        charging: Dict,
        budget: Dict,
        weather: Dict
    ) -> List[str]:
        """汇总各项建议"""
        recommendations = []
        
        # 路线建议
        if route.get("features"):
            recommendations.append(f"🛣️ 路线: {route.get('route_name')}")
            for feature in route.get("features", [])[:2]:
                recommendations.append(f"   {feature}")
        
        # 充电建议
        charging_plans = charging.get("charging_plans", [])
        if charging_plans:
            recommendations.append(f"🔌 充电: 共{len(charging_plans)}次充电")
            for plan in charging_plans[:2]:
                recommendations.append(
                    f"   {plan.get('station_city')}: {plan.get('station_name')}"
                )
        else:
            recommendations.append("🔌 充电: 电量充足，无需途中充电")
        
        # 天气建议
        weather_recs = weather.get("recommendations", [])
        if weather_recs:
            for rec in weather_recs[:2]:
                recommendations.append(rec)
        
        # 预算建议
        cost = budget.get("total_cost", 0)
        recommendations.append(f"💰 预算: 约¥{cost:.0f}")
        
        return recommendations
    
    def _generate_full_report(self, plan: Dict) -> str:
        """生成完整的行程规划报告"""
        lines = [
            "\n" + "="*60,
            "🚗 EV-Trip-Planner 智能电车行程规划报告",
            "="*60,
            "",
            f"📅 规划时间: {plan['created_at']}",
            "",
            "-"*60,
            "📍 行程信息",
            "-"*60,
            f"起点: {plan['origin']}",
            f"终点: {plan['destination']}",
            "",
        ]
        
        # 路线信息
        route = plan["route"]["selected"]
        lines.extend([
            "-"*60,
            "🛣️ 推荐路线",
            "-"*60,
            f"路线名称: {route.get('route_name', '默认路线')}",
            f"总距离: {route.get('distance', 0)}km",
            f"预计时长: {route.get('duration_formatted', '未知')}",
            f"途经城市: {' → '.join(route.get('waypoints', []))}",
        ])
        
        if route.get("highlights"):
            lines.append(f"途经景点: {', '.join(route['highlights'][:3])}")
        
        # 充电规划
        lines.extend([
            "",
            "-"*60,
            "🔌 充电规划",
            "-"*60,
        ])
        
        charging_plans = plan["charging"]["plans"]
        if charging_plans:
            for i, cp in enumerate(charging_plans, 1):
                lines.extend([
                    f"\n  充电点{i}: {cp.get('station_city')}",
                    f"    站点: {cp.get('station_name')}",
                    f"    电量: {cp.get('arrival_soc', 0):.0f}% → {cp.get('target_soc', 0):.0f}%",
                    f"    时长: 约{cp.get('charge_duration', 0)}分钟",
                    f"    费用: ¥{cp.get('total_cost', 0):.0f}",
                ])
        else:
            lines.append("  无需途中充电")
        
        lines.extend([
            f"\n  充电总时长: {plan['charging']['total_time']}分钟",
            f"  充电总费用: ¥{plan['charging']['total_cost']:.0f}",
        ])
        
        # 预算信息
        lines.extend([
            "",
            "-"*60,
            "💰 费用预算",
            "-"*60,
        ])
        
        breakdown = plan["budget"]["breakdown"]
        for category, amount in breakdown.items():
            if category != "总计" and amount > 0:
                lines.append(f"  {category}: ¥{amount:.0f}")
        
        lines.extend([
            f"\n  💵 总计: ¥{plan['budget']['total_cost']:.0f}",
            f"  📊 每公里成本: ¥{plan['budget']['per_km_cost']:.2f}",
        ])
        
        # 天气信息
        lines.extend([
            "",
            "-"*60,
            "🌤️ 天气预报",
            "-"*60,
            f"  总体风险等级: {plan['weather']['risk_level']}",
        ])
        
        forecasts = plan["weather"]["forecasts"]
        if forecasts:
            for fc in forecasts[:3]:
                lines.append(
                    f"  {fc.get('city')}: {fc.get('weather')} "
                    f"{fc.get('temp_low', 0):.0f}~{fc.get('temp_high', 0):.0f}°C"
                )
        
        # 优化建议
        if plan.get("optimization"):
            lines.append("")
            lines.append("-"*60)
            lines.append("🔧 优化建议")
            lines.append("-"*60)
            lines.append(plan["optimization"].get("summary", ""))
        
        # 总体建议
        lines.extend([
            "",
            "="*60,
            "💡 出行建议",
            "="*60,
        ])
        
        for rec in plan["recommendations"]:
            lines.append(f"  {rec}")
        
        lines.extend([
            "",
            "="*60,
            "祝您旅途愉快！🚗",
            "="*60,
        ])
        
        return "\n".join(lines)
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

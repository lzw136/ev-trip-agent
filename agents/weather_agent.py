"""
Weather Agent - 天气预警Agent
负责查询沿途天气并提供风险预警
"""
from typing import List, Dict, Any, Optional
from agents.base import Agent
from tools.weather_tool import weather_tool, WeatherData, WeatherForecast
from config.settings import settings
from datetime import datetime, timedelta


class WeatherAgent(Agent):
    """
    天气预警Agent
    
    职责：
    1. 查询沿途城市的天气预报
    2. 识别恶劣天气风险
    3. 提供行程调整建议
    4. 评估天气对电车续航的影响
    """
    
    def __init__(self):
        super().__init__(
            name="WeatherAgent",
            description="负责天气查询和恶劣天气预警"
        )
        self.weather_tool = weather_tool
    
    def process(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理天气查询任务
        
        Args:
            context: 包含以下键的上下文:
                - route: 路线数据
                - start_date: 出发日期（可选，默认今天）
                - trip_days: 行程天数（可选，默认3天）
        
        Returns:
            Dict: 天气预警结果
        """
        route = context.get("route", {})
        start_date = context.get("start_date", datetime.now().strftime("%Y-%m-%d"))
        trip_days = context.get("trip_days", 3)
        
        # 提取沿途城市
        waypoints = route.get("waypoints", [])
        
        self.logger.info(f"查询天气: 途经{len(waypoints)}个城市")
        
        # 1. 查询沿途天气预报
        weather_forecasts = []
        for city in waypoints:
            forecast = self.weather_tool.get_weather(city, start_date)
            if forecast:
                weather_forecasts.append(forecast)
        
        # 2. 分析风险
        risk_analysis = self._analyze_weather_risks(weather_forecasts)
        
        # 3. 评估对电车的影响
        ev_impact = self._assess_ev_impact(weather_forecasts)
        
        # 4. 生成建议
        recommendations = self._generate_recommendations(
            weather_forecasts, risk_analysis, ev_impact
        )
        
        # 5. 汇总天气信息
        summary = self._generate_weather_summary(
            weather_forecasts, risk_analysis, recommendations
        )
        
        # 6. 判断是否需要调整行程
        should_adjust = risk_analysis["has_high_risk"] or ev_impact["has_range_impact"]
        
        self.logger.info(f"天气分析完成: 风险等级{risk_analysis['overall_level']}")
        
        return {
            "success": True,
            "weather_forecasts": [self._weather_to_dict(w) for w in weather_forecasts],
            "risk_analysis": risk_analysis,
            "ev_impact": ev_impact,
            "recommendations": recommendations,
            "summary": summary,
            "should_adjust_trip": should_adjust,
            "adjustment_suggestions": self._get_adjustment_suggestions(
                weather_forecasts, risk_analysis
            ) if should_adjust else []
        }
    
    def _analyze_weather_risks(self, forecasts: List[WeatherData]) -> Dict[str, Any]:
        """分析天气风险"""
        if not forecasts:
            return {
                "overall_level": "未知",
                "has_high_risk": False,
                "risks": [],
                "affected_cities": []
            }
        
        risks = []
        affected_cities = []
        high_risk_count = 0
        
        for forecast in forecasts:
            risk_level = forecast.get_risk_level()
            
            if risk_level == "高":
                high_risk_count += 1
                affected_cities.append(forecast.city)
                
                # 收集具体风险
                if forecast.has_heavy_rain:
                    risks.append({
                        "city": forecast.city,
                        "type": "暴雨",
                        "level": "高",
                        "description": f"{forecast.date}有暴雨，能见度低，路面湿滑"
                    })
                if forecast.has_snow:
                    risks.append({
                        "city": forecast.city,
                        "type": "降雪",
                        "level": "高",
                        "description": f"{forecast.date}有降雪，路面可能结冰"
                    })
                if forecast.has_strong_wind:
                    risks.append({
                        "city": forecast.city,
                        "type": "大风",
                        "level": "中",
                        "description": f"{forecast.date}风速{forecast.wind_speed}m/s，高速行驶需注意"
                    })
                if forecast.has_fog:
                    risks.append({
                        "city": forecast.city,
                        "type": "大雾",
                        "level": "中",
                        "description": f"{forecast.date}有雾，能见度{forecast.visibility}km"
                    })
        
        # 确定总体风险等级
        if high_risk_count > len(forecasts) / 2:
            overall_level = "高"
        elif high_risk_count > 0:
            overall_level = "中"
        else:
            overall_level = "低"
        
        return {
            "overall_level": overall_level,
            "has_high_risk": overall_level == "高",
            "risks": risks,
            "affected_cities": affected_cities,
            "risk_summary": f"{len(risks)}项风险，{len(affected_cities)}个城市受影响"
        }
    
    def _assess_ev_impact(self, forecasts: List[WeatherData]) -> Dict[str, Any]:
        """评估天气对电车的影响"""
        impact_factors = []
        range_reductions = []
        
        for forecast in forecasts:
            # 低温影响
            if forecast.temp_low < 10:
                impact_factors.append({
                    "city": forecast.city,
                    "factor": "低温",
                    "impact": f"气温{forecast.temp_low}°C，续航可能降低10-20%",
                    "severity": "medium" if forecast.temp_low > 0 else "high"
                })
                range_reductions.append(15)  # 预计降低15%
            
            # 高温影响
            if forecast.temp_high > 35:
                impact_factors.append({
                    "city": forecast.city,
                    "factor": "高温",
                    "impact": f"气温{forecast.temp_high}°C，电池散热压力大",
                    "severity": "medium"
                })
            
            # 大雨影响
            if forecast.has_rain:
                impact_factors.append({
                    "city": forecast.city,
                    "factor": "降雨",
                    "impact": "雨天行驶阻力增加，续航降低5-10%",
                    "severity": "low"
                })
                range_reductions.append(8)
        
        # 计算总体续航影响
        if range_reductions:
            avg_reduction = sum(range_reductions) / len(range_reductions)
            max_reduction = max(range_reductions)
        else:
            avg_reduction = 0
            max_reduction = 0
        
        return {
            "has_range_impact": max_reduction > 10,
            "impact_factors": impact_factors,
            "estimated_range_reduction": {
                "average": avg_reduction,
                "maximum": max_reduction,
                "description": f"预计续航降低{max_reduction:.0f}%"
            }
        }
    
    def _generate_recommendations(
        self,
        forecasts: List[WeatherData],
        risk_analysis: Dict,
        ev_impact: Dict
    ) -> List[str]:
        """生成出行建议"""
        recommendations = []
        
        # 天气风险建议
        if risk_analysis["has_high_risk"]:
            recommendations.append("⚠️ 沿途有恶劣天气，建议密切关注实时路况")
            recommendations.append("如遇暴雨/大雪，建议推迟出发或选择其他路线")
        
        # 电量建议
        if ev_impact.get("has_range_impact"):
            recommendations.append("🔋 天气会影响续航，建议多预留20%电量")
            recommendations.append("充电时优先选择室内或遮蔽充电站")
        
        # 低温建议
        if any(f.temp_low < 5 for f in forecasts if f):
            recommendations.append("🥶 低温天气会影响电池性能，请注意保暖和充电")
        
        # 雨天建议
        if any(f.has_rain for f in forecasts if f):
            recommendations.append("🌧️ 雨天路滑，请减速慢行，保持安全车距")
            recommendations.append("建议开启雾灯，确保视线清晰")
        
        # 如果没有特殊天气
        if not recommendations:
            recommendations.append("✅ 天气条件良好，适合出行")
        
        return recommendations
    
    def _generate_weather_summary(
        self,
        forecasts: List[WeatherData],
        risk_analysis: Dict,
        recommendations: List[str]
    ) -> str:
        """生成天气摘要"""
        lines = [
            f"\n{'='*50}",
            f"🌤️ 天气预警报告",
            f"{'='*50}",
            f"\n风险等级: {risk_analysis['overall_level']}"
        ]
        
        if forecasts:
            lines.append("\n📅 各地天气预报:")
            for forecast in forecasts:
                lines.append(f"\n   📍 {forecast.city} ({forecast.date})")
                lines.append(f"      天气: {forecast.weather}")
                lines.append(f"      温度: {forecast.temp_low}°C ~ {forecast.temp_high}°C")
                lines.append(f"      风力: {forecast.wind_speed}m/s {forecast.wind_direction}")
                
                warning = forecast.get_warning_message()
                if "良好" not in warning:
                    lines.append(f"      ⚠️ {warning}")
        
        # 风险总结
        if risk_analysis["risks"]:
            lines.append("\n🚨 风险提醒:")
            for risk in risk_analysis["risks"]:
                lines.append(f"   • [{risk['level']}] {risk['city']}: {risk['description']}")
        
        # 建议
        if recommendations:
            lines.append("\n💡 出行建议:")
            for rec in recommendations:
                lines.append(f"   {rec}")
        
        # 电车影响
        ev_impact = {}
        if forecasts:
            # 获取上一级传来的ev_impact
            pass
        
        lines.append(f"\n{'='*50}")
        
        return "\n".join(lines)
    
    def _weather_to_dict(self, weather: WeatherData) -> Dict[str, Any]:
        """将天气数据转换为字典"""
        return {
            "city": weather.city,
            "date": weather.date,
            "weather": weather.weather,
            "temp_high": weather.temp_high,
            "temp_low": weather.temp_low,
            "wind_speed": weather.wind_speed,
            "wind_direction": weather.wind_direction,
            "precipitation": weather.precipitation,
            "risk_level": weather.get_risk_level(),
            "warnings": weather.get_warning_message()
        }
    
    def _get_adjustment_suggestions(
        self,
        forecasts: List[WeatherData],
        risk_analysis: Dict
    ) -> List[Dict[str, str]]:
        """获取行程调整建议"""
        suggestions = []
        
        for risk in risk_analysis.get("risks", []):
            if risk["level"] == "高":
                suggestions.append({
                    "type": "delay",
                    "city": risk["city"],
                    "suggestion": f"建议延迟进入{risk['city']}，等待天气好转",
                    "alternative": "可考虑绕行或暂时休息"
                })
        
        # 高温/低温调整
        for forecast in forecasts:
            if forecast.temp_high > 38:
                suggestions.append({
                    "type": "time_change",
                    "city": forecast.city,
                    "suggestion": f"{forecast.city}高温{forecast.temp_high}°C",
                    "alternative": "建议清晨或傍晚行驶，避免中午高温时段"
                })
            if forecast.temp_low < 0:
                suggestions.append({
                    "type": "battery_prep",
                    "city": forecast.city,
                    "suggestion": f"{forecast.city}低温{forecast.temp_low}°C",
                    "alternative": "出发前充满电，预留更多充电余量"
                })
        
        return suggestions
    
    def get_weather_report(self, weather_result: Dict) -> str:
        """获取天气报告文本"""
        return weather_result.get("summary", "暂无天气数据")

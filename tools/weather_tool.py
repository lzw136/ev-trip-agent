"""
Weather Query Tool
天气查询工具 - 提供天气预报、恶劣天气预警等功能
"""
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import random

from config.settings import settings
from utils.logger import default_logger


@dataclass
class WeatherData:
    """天气数据类"""
    city: str
    date: str
    temp_high: float    # 最高温度 (°C)
    temp_low: float     # 最低温度 (°C)
    weather: str        # 天气状况
    weather_code: int   # 天气代码
    wind_speed: float   # 风速 (m/s)
    wind_direction: str # 风向
    precipitation: float  # 降水量 (mm)
    humidity: int       # 湿度 (%)
    uv_index: int       # 紫外线指数
    visibility: float  # 能见度 (km)
    
    # 风险评估
    has_rain: bool = False
    has_heavy_rain: bool = False
    has_snow: bool = False
    has_fog: bool = False
    has_strong_wind: bool = False
    has_extreme_temp: bool = False
    
    def __str__(self) -> str:
        return (
            f"{self.city} {self.date}: {self.weather}, "
            f"{self.temp_low}°C~{self.temp_high}°C, "
            f"风速{self.wind_speed}m/s"
        )
    
    def get_risk_level(self) -> str:
        """获取风险等级"""
        if self.has_heavy_rain or self.has_snow:
            return "高"
        elif self.has_rain or self.has_strong_wind or self.has_fog:
            return "中"
        elif self.has_extreme_temp:
            return "中"
        else:
            return "低"
    
    def get_warning_message(self) -> str:
        """获取天气预警信息"""
        warnings = []
        if self.has_heavy_rain:
            warnings.append("⚠️ 暴雨天气，行车需特别注意，请考虑延迟出发或更换路线")
        if self.has_rain:
            warnings.append("🌧️ 有雨，路面湿滑，请减速慢行")
        if self.has_snow:
            warnings.append("❄️ 有雪，路面可能结冰，建议装备防滑链")
        if self.has_fog:
            warnings.append("🌫️ 有雾，能见度低，请开启雾灯")
        if self.has_strong_wind:
            warnings.append("💨 大风天气，高速行驶需注意横风影响")
        if self.has_extreme_temp:
            if self.temp_high > 38:
                warnings.append("🔥 高温天气，注意防止爆胎和电池过热")
            if self.temp_low < 0:
                warnings.append("🥶 低温天气，注意电池性能和路面结冰")
        
        return "\n".join(warnings) if warnings else "天气良好，适合出行"


@dataclass
class WeatherForecast:
    """天气预报汇总"""
    forecasts: List[WeatherData]
    overall_risk: str  # 总体风险等级
    recommendations: List[str]  # 建议
    
    def get_summary(self) -> str:
        """获取天气摘要"""
        if not self.forecasts:
            return "暂无天气预报数据"
        
        summary_lines = [
            f"天气预报概览 (出行期间)",
            f"总体风险等级: {self.overall_risk}",
            "=" * 40
        ]
        
        for forecast in self.forecasts:
            risk = forecast.get_risk_level()
            summary_lines.append(f"{forecast.city} - {forecast.date}")
            summary_lines.append(f"  天气: {forecast.weather} ({forecast.temp_low}°C~{forecast.temp_high}°C)")
            summary_lines.append(f"  风力: {forecast.wind_speed}m/s {forecast.wind_direction}")
            summary_lines.append(f"  风险等级: {risk}")
            
            warning = forecast.get_warning_message()
            if "良好" not in warning:
                summary_lines.append(f"  {warning}")
            summary_lines.append("")
        
        if self.recommendations:
            summary_lines.append("📋 出行建议:")
            for rec in self.recommendations:
                summary_lines.append(f"  • {rec}")
        
        return "\n".join(summary_lines)


class WeatherTool:
    """
    天气工具类
    
    提供天气预报查询和恶劣天气预警功能。
    支持模拟数据模式和真实API模式（和风天气API）。
    """
    
    # 天气代码映射
    WEATHER_CODES = {
        0: "晴",
        1: "多云",
        2: "阴",
        3: "阵雨",
        4: "雷阵雨",
        5: "冰雹",
        6: "雨夹雪",
        7: "小雨",
        8: "中雨",
        9: "大雨",
        10: "暴雨",
        11: "大暴雨",
        12: "特大暴雨",
        13: "阵雪",
        14: "小雪",
        15: "中雪",
        16: "大雪",
        17: "暴雪",
        18: "雾",
        19: "冻雨",
        20: "沙尘暴",
        21: "扬沙",
        22: "浮尘",
        23: "霾"
    }
    
    def __init__(self):
        self.logger = default_logger
        self.use_mock = settings.USE_MOCK_DATA or not settings.QWEATHER_API_KEY
        self._init_mock_weather()
    
    def _init_mock_weather(self):
        """初始化模拟天气数据生成器"""
        # 基于季节生成合理的温度范围
        now = datetime.now()
        month = now.month
        
        # 简单判断季节
        if month in [3, 4, 5]:
            self._season = "spring"
            self._temp_range = (10, 25)
        elif month in [6, 7, 8]:
            self._season = "summer"
            self._temp_range = (25, 38)
        elif month in [9, 10, 11]:
            self._season = "autumn"
            self._temp_range = (10, 25)
        else:
            self._season = "winter"
            self._temp_range = (-5, 15)
    
    def get_weather(self, city: str, date: str = None) -> Optional[WeatherData]:
        """
        获取特定城市和日期的天气
        
        Args:
            city: 城市名称
            date: 日期 (YYYY-MM-DD)，默认为今天
        
        Returns:
            WeatherData: 天气数据
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        self.logger.info(f"查询天气: {city} {date}")
        
        if self.use_mock:
            return self._generate_mock_weather(city, date)
        
        # 真实API调用（预留接口）
        return self._fetch_real_weather(city, date)
    
    def _generate_mock_weather(self, city: str, date: str) -> WeatherData:
        """生成模拟天气数据"""
        temp_low, temp_high = self._temp_range
        
        # 大部分时间天气良好
        if random.random() < 0.7:
            weather_code = random.choice([0, 1, 2])
        else:
            weather_code = random.choice([3, 7, 8, 9, 14, 15])
        
        weather = self.WEATHER_CODES.get(weather_code, "晴")
        
        temp_high_val = temp_high + random.randint(-3, 5)
        temp_low_val = temp_low + random.randint(-3, 3)
        
        wind_speed = random.uniform(0, 15)
        wind_directions = ["北风", "东北风", "东风", "东南风", "南风", "西南风", "西风", "西北风"]
        wind_direction = random.choice(wind_directions)
        
        precipitation = 0
        if weather_code in [3, 4, 7, 8, 9, 10, 14, 15]:
            precipitation = random.uniform(0.1, 50)
        
        humidity = random.randint(30, 90)
        uv_index = random.randint(1, 11)
        visibility = 10 if weather_code >= 18 else random.uniform(8, 20)
        
        weather_data = WeatherData(
            city=city,
            date=date,
            temp_high=temp_high_val,
            temp_low=temp_low_val,
            weather=weather,
            weather_code=weather_code,
            wind_speed=wind_speed,
            wind_direction=wind_direction,
            precipitation=precipitation,
            humidity=humidity,
            uv_index=uv_index,
            visibility=visibility
        )
        
        # 设置风险标志
        weather_data.has_rain = weather_code >= 3 and weather_code <= 12
        weather_data.has_heavy_rain = weather_code >= 10
        weather_data.has_snow = weather_code >= 13 and weather_code <= 17
        weather_data.has_fog = weather_code == 18
        weather_data.has_strong_wind = wind_speed >= settings.HIGH_WIND_THRESHOLD
        weather_data.has_extreme_temp = temp_low_val <= settings.LOW_TEMP_THRESHOLD or temp_high_val >= settings.HIGH_TEMP_THRESHOLD
        
        return weather_data
    
    def _fetch_real_weather(self, city: str, date: str) -> Optional[WeatherData]:
        """
        调用真实天气API
        
        预留接口，需要配置和风天气API密钥
        """
        self.logger.warning("未配置天气API，使用模拟数据")
        return self._generate_mock_weather(city, date)
    
    def get_forecast(self, cities: List[str], days: int = 3) -> WeatherForecast:
        """
        获取多城市多天天气预报
        
        Args:
            cities: 城市列表
            days: 预报天数
        
        Returns:
            WeatherForecast: 天气预报汇总
        """
        all_forecasts = []
        recommendations = []
        high_risk_count = 0
        
        start_date = datetime.now()
        
        for city in cities:
            for day_offset in range(days):
                date = (start_date + timedelta(days=day_offset)).strftime("%Y-%m-%d")
                weather = self.get_weather(city, date)
                
                if weather:
                    all_forecasts.append(weather)
                    
                    risk = weather.get_risk_level()
                    if risk == "高":
                        high_risk_count += 1
        
        # 评估总体风险
        if high_risk_count > 0:
            overall_risk = "高"
            recommendations.append("行程期间有恶劣天气风险，建议关注实时路况")
        else:
            overall_risk = "低"
            recommendations.append("天气条件总体良好，适合出行")
        
        # 生成具体建议
        for forecast in all_forecasts:
            if forecast.has_heavy_rain:
                recommendations.append(f"{forecast.date} {forecast.city}可能有暴雨，考虑调整行程时间")
            if forecast.has_strong_wind:
                recommendations.append(f"{forecast.date} {forecast.city}风速较大，高速行驶需注意")
            if forecast.has_fog:
                recommendations.append(f"{forecast.date} {forecast.city}可能有雾，建议安装防雾灯")
        
        # 去重
        recommendations = list(dict.fromkeys(recommendations))[:5]
        
        return WeatherForecast(
            forecasts=all_forecasts,
            overall_risk=overall_risk,
            recommendations=recommendations
        )
    
    def check_route_weather(self, cities: List[str], start_date: str = None) -> List[WeatherData]:
        """
        检查沿途天气
        
        Args:
            cities: 沿途城市列表
            start_date: 出发日期
        
        Returns:
            List[WeatherData]: 沿途天气数据列表
        """
        if start_date is None:
            start_date = datetime.now().strftime("%Y-%m-%d")
        
        weather_list = []
        for city in cities:
            weather = self.get_weather(city, start_date)
            if weather:
                weather_list.append(weather)
        
        return weather_list
    
    def get_risk_assessment(self, weather_data: WeatherData) -> Dict[str, Any]:
        """
        获取天气风险评估
        
        Args:
            weather_data: 天气数据
        
        Returns:
            Dict: 风险评估结果
        """
        risks = []
        suggestions = []
        
        # 降雨风险
        if weather_data.has_heavy_rain:
            risks.append({
                "type": "暴雨",
                "level": "高",
                "impact": "路面湿滑，能见度降低，可能积水"
            })
            suggestions.append("建议延迟出发或选择其他路线")
        elif weather_data.has_rain:
            risks.append({
                "type": "降雨",
                "level": "中",
                "impact": "路面湿滑，需减速慢行"
            })
            suggestions.append("注意保持安全车距")
        
        # 大风风险
        if weather_data.has_strong_wind:
            risks.append({
                "type": "大风",
                "level": "中",
                "impact": "高速行驶受横风影响大"
            })
            suggestions.append("降低车速，双手握紧方向盘")
        
        # 雾天风险
        if weather_data.has_fog:
            risks.append({
                "type": "雾",
                "level": "中",
                "impact": "能见度低"
            })
            suggestions.append("开启雾灯，保持低速行驶")
        
        # 极端温度
        if weather_data.temp_high >= 38:
            risks.append({
                "type": "高温",
                "level": "中",
                "impact": "电池散热压力增大，可能影响续航"
            })
            suggestions.append("避免长时间高速行驶，注意胎压")
        if weather_data.temp_low <= 0:
            risks.append({
                "type": "低温",
                "level": "中",
                "impact": "电池性能下降，续航里程减少"
            })
            suggestions.append("预留更多充电余量，预计续航降低15-20%")
        
        return {
            "weather": weather_data,
            "risks": risks,
            "suggestions": suggestions,
            "overall_level": weather_data.get_risk_level()
        }


# 创建全局工具实例
weather_tool = WeatherTool()

"""
Configuration settings for EV-Trip-Planner
多Agent智能电车自驾行程规划系统配置模块
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """应用配置类"""
    
    # Project paths
    PROJECT_ROOT = Path(__file__).parent.parent
    DATA_DIR = PROJECT_ROOT / "data"
    
    # API Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    # Map API (高德地图)
    AMAP_API_KEY = os.getenv("AMAP_API_KEY", "")
    
    # Weather API (和风天气)
    QWEATHER_API_KEY = os.getenv("QWEATHER_API_KEY", "")
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = PROJECT_ROOT / "logs" / "app.log"
    
    # EV Settings (小米SU7默认配置)
    DEFAULT_BATTERY_CAPACITY = float(os.getenv("DEFAULT_BATTERY_CAPACITY", "100"))  # kWh
    DEFAULT_CONSUMPTION_RATE = float(os.getenv("DEFAULT_CONSUMPTION_RATE", "15"))  # kWh/100km
    DEFAULT_MAX_SOC = float(os.getenv("DEFAULT_MAX_SOC", "80"))  # 开始充电阈值 %
    DEFAULT_MIN_SOC = float(os.getenv("DEFAULT_MIN_SOC", "20"))  # 最低电量阈值 %
    DEFAULT_CHARGING_POWER = float(os.getenv("DEFAULT_CHARGING_POWER", "120"))  # kW 快充功率
    DEFAULT_CHARGING_SPEED = float(os.getenv("DEFAULT_CHARGING_SPEED", "10"))  # km/h 充电速度
    
    # Route Planning
    MAX_ROUTE_OPTIONS = 3  # 最多生成3条备选路线
    TOLL_RATE = 0.5  # 元/公里 高速公路费率
    PARKING_RATE = 10  # 元/小时 停车费率
    
    # Weather Risk Thresholds
    HEAVY_RAIN_THRESHOLD = 50  # mm/h
    HIGH_WIND_THRESHOLD = 17  # m/s (7级风)
    LOW_TEMP_THRESHOLD = 0  # 摄氏度
    HIGH_TEMP_THRESHOLD = 38  # 摄氏度
    
    # Use mock data mode (no real API calls)
    USE_MOCK_DATA = True
    
    @classmethod
    def get_vehicle_config(cls, battery_capacity=None, consumption_rate=None):
        """
        获取车辆配置
        
        Args:
            battery_capacity: 电池容量(kWh)，默认使用配置值
            consumption_rate: 电耗(kWh/100km)，默认使用配置值
        
        Returns:
            dict: 车辆配置信息
        """
        return {
            "battery_capacity": battery_capacity or cls.DEFAULT_BATTERY_CAPACITY,
            "consumption_rate": consumption_rate or cls.DEFAULT_CONSUMPTION_RATE,
            "max_soc": cls.DEFAULT_MAX_SOC,
            "min_soc": cls.DEFAULT_MIN_SOC,
            "charging_power": cls.DEFAULT_CHARGING_POWER,
            "charging_speed": cls.DEFAULT_CHARGING_SPEED,
        }
    
    @classmethod
    def ensure_directories(cls):
        """确保必要的目录存在"""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


# Create a global settings instance
settings = Settings()

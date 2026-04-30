"""
EV Charging Station Tool
电动车充电站工具 - 提供充电桩查询、充电规划等功能
"""
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

from config.settings import settings
from utils.logger import default_logger


@dataclass
class ChargingStation:
    """充电站数据类"""
    station_id: str
    name: str
    lat: float
    lng: float
    city: str
    address: str
    total_chargers: int
    fast_chargers: int  # 快充桩数量
    slow_chargers: int  # 慢充桩数量
    power_range: str    # 功率范围，如 "60-120kW"
    price: float        # 元/kWh
    parking_fee: float  # 停车费 元/小时
    is_available: bool  # 是否可用
    wait_time: int      # 预计等待时间(分钟)，0表示即到即充
    operator: str       # 运营商
    facilities: List[str]  # 周边设施
    
    def __str__(self) -> str:
        available = "可用" if self.is_available else "暂停服务"
        wait = f"预计等待{self.wait_time}分钟" if self.wait_time > 0 else "即到即充"
        return f"{self.name}({self.city}) - {self.fast_chargers}个快充桩, {available}, {wait}"


@dataclass
class ChargingPlan:
    """充电计划数据类"""
    station: ChargingStation
    arrival_soc: float       # 到达时电量 %
    target_soc: float        # 目标电量 %
    charge_amount: float      # 充电量 kWh
    charge_duration: int      # 充电时长 分钟
    charge_cost: float        # 充电费用 元
    parking_cost: float       # 停车费用 元
    total_cost: float         # 总费用 元
    recommended: bool = False  # 是否推荐
    
    def get_summary(self) -> str:
        """获取充电计划摘要"""
        return (
            f"{self.station.name}: 充{self.charge_amount:.1f}kWh "
            f"(SOC {self.arrival_soc:.0f}%→{self.target_soc:.0f}%), "
            f"时长约{self.charge_duration}分钟, 费用约{self.total_cost:.0f}元"
        )


class ChargingTool:
    """
    充电工具类
    
    提供充电站查询和充电规划功能。
    支持模拟数据模式和真实API模式。
    """
    
    def __init__(self):
        self.logger = default_logger
        self.use_mock = settings.USE_MOCK_DATA
        self._load_mock_stations()
    
    def _load_mock_stations(self):
        """加载模拟充电站数据"""
        # 预定义的主要高速服务区充电站
        self.mock_stations = {
            # 京沪高速沿线
            "天津": [
                {
                    "station_id": "TJ_GS_001",
                    "name": "京沪高速天津段服务区充电站",
                    "lat": 39.15,
                    "lng": 117.25,
                    "city": "天津",
                    "address": "京沪高速天津段徐官屯服务区",
                    "total_chargers": 8,
                    "fast_chargers": 4,
                    "slow_chargers": 4,
                    "power_range": "60-120kW",
                    "price": 1.2,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 5,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅"]
                }
            ],
            "济南": [
                {
                    "station_id": "JN_GS_001",
                    "name": "京沪高速济南段服务区充电站",
                    "lat": 36.65,
                    "lng": 117.0,
                    "city": "济南",
                    "address": "京沪高速济南段济阳服务区",
                    "total_chargers": 10,
                    "fast_chargers": 6,
                    "slow_chargers": 4,
                    "power_range": "60-120kW",
                    "price": 1.15,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 10,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅", "咖啡厅"]
                },
                {
                    "station_id": "JN_PRIVATE_001",
                    "name": "济南西站充电站",
                    "lat": 36.65,
                    "lng": 116.9,
                    "city": "济南",
                    "address": "济南西站地下停车场",
                    "total_chargers": 20,
                    "fast_chargers": 12,
                    "slow_chargers": 8,
                    "power_range": "60-180kW",
                    "price": 1.3,
                    "parking_fee": 5,
                    "is_available": True,
                    "wait_time": 0,
                    "operator": "特来电",
                    "facilities": ["停车场", "商场"]
                }
            ],
            "潍坊": [
                {
                    "station_id": "WF_GS_001",
                    "name": "济青高速潍坊服务区充电站",
                    "lat": 36.7,
                    "lng": 119.1,
                    "city": "潍坊",
                    "address": "济青高速潍坊服务区",
                    "total_chargers": 8,
                    "fast_chargers": 4,
                    "slow_chargers": 4,
                    "power_range": "60-120kW",
                    "price": 1.18,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 15,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅"]
                }
            ],
            "青岛": [
                {
                    "station_id": "QD_GS_001",
                    "name": "青岛服务区充电站",
                    "lat": 36.1,
                    "lng": 120.4,
                    "city": "青岛",
                    "address": "青银高速青岛服务区",
                    "total_chargers": 12,
                    "fast_chargers": 8,
                    "slow_chargers": 4,
                    "power_range": "60-150kW",
                    "price": 1.25,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 5,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅", "咖啡厅"]
                },
                {
                    "station_id": "QD_PRIVATE_001",
                    "name": "青岛栈桥充电中心",
                    "lat": 36.06,
                    "lng": 120.38,
                    "city": "青岛",
                    "address": "青岛市南区栈桥停车场",
                    "total_chargers": 16,
                    "fast_chargers": 10,
                    "slow_chargers": 6,
                    "power_range": "60-200kW",
                    "price": 1.4,
                    "parking_fee": 8,
                    "is_available": True,
                    "wait_time": 0,
                    "operator": "星星充电",
                    "facilities": ["停车场", "海边景点"]
                }
            ],
            # 沈海高速沿线（上海-厦门）
            "杭州": [
                {
                    "station_id": "HZ_GS_001",
                    "name": "沪杭高速长安服务区充电站",
                    "lat": 30.3,
                    "lng": 120.3,
                    "city": "杭州",
                    "address": "沪杭高速长安服务区",
                    "total_chargers": 8,
                    "fast_chargers": 4,
                    "slow_chargers": 4,
                    "power_range": "60-120kW",
                    "price": 1.2,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 10,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅"]
                }
            ],
            "宁波": [
                {
                    "station_id": "NB_GS_001",
                    "name": "杭州湾跨海大桥服务区充电站",
                    "lat": 30.2,
                    "lng": 121.2,
                    "city": "宁波",
                    "address": "杭州湾跨海大桥南岸服务区",
                    "total_chargers": 10,
                    "fast_chargers": 6,
                    "slow_chargers": 4,
                    "power_range": "60-150kW",
                    "price": 1.22,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 8,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅", "观景台"]
                }
            ],
            "福州": [
                {
                    "station_id": "FZ_GS_001",
                    "name": "沈海高速福州服务区充电站",
                    "lat": 26.0,
                    "lng": 119.3,
                    "city": "福州",
                    "address": "沈海高速福州服务区",
                    "total_chargers": 12,
                    "fast_chargers": 8,
                    "slow_chargers": 4,
                    "power_range": "60-180kW",
                    "price": 1.25,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 12,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅", "咖啡厅"]
                }
            ],
            "厦门": [
                {
                    "station_id": "XM_GS_001",
                    "name": "沈海高速厦门服务区充电站",
                    "lat": 24.6,
                    "lng": 118.1,
                    "city": "厦门",
                    "address": "沈海高速厦门服务区",
                    "total_chargers": 14,
                    "fast_chargers": 10,
                    "slow_chargers": 4,
                    "power_range": "60-200kW",
                    "price": 1.3,
                    "parking_fee": 0,
                    "is_available": True,
                    "wait_time": 5,
                    "operator": "国家电网",
                    "facilities": ["洗手间", "便利店", "餐厅"]
                }
            ]
        }
        
        # 为其他城市生成通用充电站
        default_cities = ["北京", "上海", "广州", "深圳", "成都", "重庆", "武汉", "西安", "长沙", "南京", "苏州", "郑州", "大连", "沈阳", "天津", "昆明"]
        for city in default_cities:
            if city not in self.mock_stations:
                self.mock_stations[city] = [
                    {
                        "station_id": f"{city[:2]}_GS_001",
                        "name": f"{city}市区快充站",
                        "lat": 39.0 + (hash(city) % 100) / 100,
                        "lng": 116.0 + (hash(city) % 100) / 100,
                        "city": city,
                        "address": f"{city}市中心充电站",
                        "total_chargers": 10,
                        "fast_chargers": 6,
                        "slow_chargers": 4,
                        "power_range": "60-120kW",
                        "price": 1.2 + (hash(city) % 10) / 100,
                        "parking_fee": 5,
                        "is_available": True,
                        "wait_time": (hash(city) % 20),
                        "operator": "特来电",
                        "facilities": ["便利店", "停车场"]
                    }
                ]
    
    def search_stations(self, city: str, along_route: bool = True) -> List[ChargingStation]:
        """
        搜索城市的充电站
        
        Args:
            city: 城市名称
            along_route: 是否只返回沿途站点
        
        Returns:
            List[ChargingStation]: 充电站列表
        """
        self.logger.info(f"搜索{city}的充电站")
        
        stations_data = self.mock_stations.get(city, [])
        stations = [self._parse_station(s) for s in stations_data]
        
        # 如果没有找到，生成一个默认充电站
        if not stations:
            stations = [self._create_default_station(city)]
        
        return stations
    
    def _parse_station(self, data: Dict) -> ChargingStation:
        """解析充电站数据"""
        return ChargingStation(
            station_id=data["station_id"],
            name=data["name"],
            lat=data["lat"],
            lng=data["lng"],
            city=data["city"],
            address=data["address"],
            total_chargers=data["total_chargers"],
            fast_chargers=data["fast_chargers"],
            slow_chargers=data["slow_chargers"],
            power_range=data["power_range"],
            price=data["price"],
            parking_fee=data["parking_fee"],
            is_available=data["is_available"],
            wait_time=data["wait_time"],
            operator=data["operator"],
            facilities=data.get("facilities", [])
        )
    
    def _create_default_station(self, city: str) -> ChargingStation:
        """为未知城市创建默认充电站"""
        import hashlib
        h = int(hashlib.md5(city.encode()).hexdigest()[:8], 16)
        return ChargingStation(
            station_id=f"{city[:2]}_DEFAULT",
            name=f"{city}市区充电站",
            lat=30 + (h % 1000) / 1000,
            lng=120 + (h % 1000) / 1000,
            city=city,
            address=f"{city}市区",
            total_chargers=8,
            fast_chargers=4,
            slow_chargers=4,
            power_range="60-120kW",
            price=1.2,
            parking_fee=5,
            is_available=True,
            wait_time=10,
            operator="国家电网",
            facilities=["便利店"]
        )
    
    def calculate_charging_plan(
        self,
        station: ChargingStation,
        arrival_soc: float,
        target_soc: float,
        vehicle_config: Dict
    ) -> ChargingPlan:
        """
        计算充电计划
        
        Args:
            station: 充电站
            arrival_soc: 到达时电量百分比
            target_soc: 目标电量百分比
            vehicle_config: 车辆配置
        
        Returns:
            ChargingPlan: 充电计划
        """
        battery_capacity = vehicle_config["battery_capacity"]
        charging_power = vehicle_config["charging_power"]
        min_soc = vehicle_config["min_soc"]
        
        # 边界检查：确保电量在有效范围内
        arrival_soc = max(min_soc, min(100, arrival_soc))
        target_soc = max(arrival_soc, min(100, target_soc))
        
        # 计算需要充入的电量
        usable_capacity = max(0, battery_capacity * (target_soc - arrival_soc) / 100)
        
        # 估算充电时间（小时），考虑充电曲线（非线性）
        # 80%以后充电速度会下降
        if target_soc > 80 and arrival_soc < 80:
            # 前80%快充，之后变慢
            time_to_80 = (80 - arrival_soc) / 100 * battery_capacity / charging_power
            time_80_to_target = (target_soc - 80) / 100 * battery_capacity / (charging_power * 0.5)
            charge_duration = max(1, int((time_to_80 + time_80_to_target) * 60))
        else:
            charge_duration = max(1, int(usable_capacity / charging_power * 60))
        
        # 计算费用
        charge_cost = usable_capacity * station.price
        parking_cost = station.parking_fee * (charge_duration / 60)
        total_cost = charge_cost + parking_cost
        
        return ChargingPlan(
            station=station,
            arrival_soc=arrival_soc,
            target_soc=target_soc,
            charge_amount=usable_capacity,
            charge_duration=charge_duration,
            charge_cost=charge_cost,
            parking_cost=parking_cost,
            total_cost=total_cost
        )
    
    def plan_charging_stops(
        self,
        route_distance: float,
        route_segments: List[Dict],
        vehicle_config: Dict,
        start_soc: float = 100,
        prefer_fast: bool = True
    ) -> List[ChargingPlan]:
        """
        规划整条路线的充电站点
        
        Args:
            route_distance: 总路程（公里）
            route_segments: 路线分段信息
            vehicle_config: 车辆配置
            start_soc: 出发时电量
            prefer_fast: 是否优先选择快充站
        
        Returns:
            List[ChargingPlan]: 充电计划列表
        """
        battery_capacity = vehicle_config["battery_capacity"]
        consumption_rate = vehicle_config["consumption_rate"]
        max_soc = vehicle_config["max_soc"]
        min_soc = vehicle_config["min_soc"]
        
        # 计算总续航里程
        max_range = battery_capacity / consumption_rate * 100
        
        self.logger.info(f"路线总长{route_distance}km, 车辆续航{max_range:.0f}km, 出发电量{start_soc}%")
        
        charging_plans = []
        current_soc = start_soc
        current_distance = 0
        
        for segment in route_segments:
            segment_distance = segment["distance"]
            current_distance += segment_distance
            
            # 计算到达下一个城市时的电量
            energy_used = segment_distance / 100 * consumption_rate
            soc_used = energy_used / battery_capacity * 100
            arrival_soc = current_soc - soc_used
            
            # 如果电量低于最低阈值，需要在途中找充电站
            if arrival_soc <= min_soc + 10:  # 留10%余量
                city = segment.get("to", segment.get("city", "服务区"))
                stations = self.search_stations(city)
                
                if stations:
                    # 选择最佳站点
                    if prefer_fast:
                        stations = [s for s in stations if s.fast_chargers > 0]
                    
                    if stations:
                        best_station = min(stations, key=lambda x: (not x.is_available, x.wait_time))
                        
                        # 规划充电
                        target_soc = min(max_soc, arrival_soc + 40)  # 充到舒适电量
                        plan = self.calculate_charging_plan(
                            best_station,
                            max(arrival_soc, min_soc),
                            target_soc,
                            vehicle_config
                        )
                        plan.recommended = True
                        charging_plans.append(plan)
                        
                        # 更新电量
                        current_soc = target_soc
        
        return charging_plans
    
    def get_available_stations_along_route(self, cities: List[str]) -> List[ChargingStation]:
        """
        获取沿途可用充电站
        
        Args:
            cities: 沿途城市列表
        
        Returns:
            List[ChargingStation]: 可用充电站列表
        """
        all_stations = []
        for city in cities:
            stations = self.search_stations(city)
            available = [s for s in stations if s.is_available and s.fast_chargers > 0]
            all_stations.extend(available)
        
        return all_stations


# 创建全局工具实例
charging_tool = ChargingTool()
